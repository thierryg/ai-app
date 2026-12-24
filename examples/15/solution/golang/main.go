// La mémoire d'un agent, dans un seul fichier SQLite : conversations, missions reprenables, faits datés, effacement.
//
//	./memoire base.sqlite      une opération JSON par ligne en entrée, une réponse JSON par ligne en sortie
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"slices"
	"strings"
	"time"
)

const schema = `
PRAGMA journal_mode = WAL;
PRAGMA synchronous = FULL;   -- Une ligne validée survit à une coupure de courant.
PRAGMA secure_delete = ON;   -- Effacer remplit de zéros, au lieu de marquer « libre ».
CREATE TABLE IF NOT EXISTS messages (utilisateur TEXT, fil TEXT, numero INTEGER, role TEXT, texte TEXT, jour INTEGER, PRIMARY KEY (utilisateur, fil, numero));
CREATE TABLE IF NOT EXISTS resumes  (utilisateur TEXT, fil TEXT, jusqua INTEGER, texte TEXT, PRIMARY KEY (utilisateur, fil));
CREATE TABLE IF NOT EXISTS faits    (utilisateur TEXT, sujet TEXT, valeur TEXT, source TEXT, debut INTEGER, fin INTEGER, PRIMARY KEY (utilisateur, sujet, debut));
CREATE TABLE IF NOT EXISTS etapes   (utilisateur TEXT, mission TEXT, numero INTEGER, appel TEXT, resultat TEXT, PRIMARY KEY (utilisateur, mission, numero));`

type (
	refus string // Une réponse du métier, montrée à l'appelant.
	objet = map[string]any
)

func (r refus) Error() string { return string(r) }

const (
	invalide    = refus("demande invalide")
	injoignable = refus("outil injoignable")
)

// Des pointeurs : un champ absent reste nil, au lieu de valoir "" ou 0 sans rien dire.
type demande struct {
	Op                                                                          *string
	Utilisateur, Fil, Role, Texte, Sujet, Valeur, Source, Question, Mission     *string
	Jour, Jusqua, Octets, Limite, Duree                                         *int64
	Etapes                                                                      []etape
}

type etape struct {
	Arguments map[string]any `json:"arguments"`
	Outil     string         `json:"outil"`
}

func textes(champs ...*string) error {
	if slices.Contains(champs, nil) {
		return invalide
	}
	return nil
}

func entiers(champs ...*int64) error {
	if slices.Contains(champs, nil) {
		return invalide
	}
	return nil
}

// ---- Conversations ----

func ecrire(b *base, d demande) (objet, error) {
	if err := errors.Join(textes(d.Fil, d.Role, d.Texte), entiers(d.Jour)); err != nil {
		return nil, invalide
	}
	var numero int64
	err := b.transaction(func() error {
		// Les messages résumés ont pu être oubliés : on ne réutilise pas leur numéro.
		l, err := b.demander(`SELECT max(coalesce((SELECT max(numero) FROM messages WHERE utilisateur = ?1 AND fil = ?2), 0),
			coalesce((SELECT jusqua FROM resumes WHERE utilisateur = ?1 AND fil = ?2), 0)) + 1`, *d.Utilisateur, *d.Fil)
		if err != nil {
			return err
		}
		numero = l[0][0].(int64)
		_, err = b.changer("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)", *d.Utilisateur, *d.Fil, numero, *d.Role, *d.Texte, *d.Jour)
		return err
	})
	return objet{"numero": numero}, err
}

func resumer(b *base, d demande) (objet, error) {
	if err := errors.Join(textes(d.Fil, d.Texte), entiers(d.Jusqua)); err != nil {
		return nil, invalide
	}
	_, err := b.changer("INSERT INTO resumes VALUES (?, ?, ?, ?) ON CONFLICT DO UPDATE SET jusqua = excluded.jusqua, texte = excluded.texte",
		*d.Utilisateur, *d.Fil, *d.Jusqua, *d.Texte)
	return objet{"resume": true}, err
}

// Le résumé d'abord, puis les derniers messages entiers qui tiennent dans la place restante.
func contexte(b *base, d demande) (objet, error) {
	if err := errors.Join(textes(d.Fil), entiers(d.Octets)); err != nil {
		return nil, invalide
	}
	jusqua, resume := int64(0), ""
	l, err := b.demander("SELECT jusqua, texte FROM resumes WHERE utilisateur = ? AND fil = ?", *d.Utilisateur, *d.Fil)
	if err != nil {
		return nil, err
	}
	if len(l) == 1 {
		jusqua, resume = l[0][0].(int64), l[0][1].(string)
	}
	l, err = b.demander("SELECT numero, role, texte FROM messages WHERE utilisateur = ? AND fil = ? AND numero > ? ORDER BY numero DESC", *d.Utilisateur, *d.Fil, jusqua)
	if err != nil {
		return nil, err
	}
	if len(l) == 0 && resume == "" {
		return nil, refus("fil inconnu") // Même réponse pour le fil d'un autre : ne rien révéler.
	}
	place, gardes := int(*d.Octets)-len(resume), []objet{} // len compte des octets : c'est ce que l'on veut.
	for _, m := range l {
		if place -= len(m[2].(string)); place < 0 {
			break
		}
		gardes = append(gardes, objet{"numero": m[0], "role": m[1], "texte": m[2]})
	}
	slices.Reverse(gardes)
	return objet{"resume": resume, "messages": gardes, "laisses": len(l) - len(gardes)}, nil
}

// ---- Faits datés ----

// Un fait n'est jamais écrasé : l'ancien reçoit une date de fin. Un fait arrivé en retard prend sa place dans le passé.
func retenir(b *base, d demande) (objet, error) {
	if err := errors.Join(textes(d.Sujet, d.Valeur, d.Source), entiers(d.Jour)); err != nil {
		return nil, invalide
	}
	qui, sujet, jour, effet := *d.Utilisateur, *d.Sujet, *d.Jour, "nouveau"
	err := b.transaction(func() error {
		avant, err := b.demander("SELECT debut, valeur, source FROM faits WHERE utilisateur = ? AND sujet = ? AND debut <= ? ORDER BY debut DESC LIMIT 1", qui, sujet, jour)
		if err != nil {
			return err
		}
		if len(avant) == 1 {
			effet = "remplace"
			if avant[0][1] == *d.Valeur {
				effet = "deja su"
				return nil
			}
			if avant[0][2] == "utilisateur" && *d.Source != "utilisateur" {
				effet = "refuse" // Une page web ne corrige pas ce que la personne a dit elle-même.
				return nil
			}
			if _, err := b.changer("UPDATE faits SET fin = ? WHERE utilisateur = ? AND sujet = ? AND debut = ?", jour, qui, sujet, avant[0][0]); err != nil {
				return err
			}
		}
		_, err = b.changer(`INSERT INTO faits VALUES (?1, ?2, ?3, ?4, ?5, (SELECT min(debut) FROM faits WHERE utilisateur = ?1 AND sujet = ?2 AND debut > ?5))
			ON CONFLICT DO UPDATE SET valeur = excluded.valeur, source = excluded.source, fin = excluded.fin`, qui, sujet, *d.Valeur, *d.Source, jour)
		return err
	})
	return objet{"effet": effet}, err
}

var unMot = regexp.MustCompile(`[a-z0-9\x{80}-\x{10FFFF}]+`)

// Les mots d'au moins quatre octets, sans doublon. Seules les majuscules sans accent sont réduites.
func mots(texte string) map[string]bool {
	sans := strings.Map(func(r rune) rune {
		if r >= 'A' && r <= 'Z' {
			return r + 32
		}
		return r
	}, texte)
	ensemble := map[string]bool{}
	for _, m := range unMot.FindAllString(sans, -1) {
		if len(m) >= 4 {
			ensemble[m] = true
		}
	}
	return ensemble
}

type souvenir struct {
	Sujet   string `json:"sujet"`
	Valeur  string `json:"valeur"`
	Source  string `json:"source"`
	Depuis  int64  `json:"depuis"`
	communs int
}

// Les faits vrais ce jour-là, qui partagent un mot avec la question. Jamais ceux d'un autre utilisateur.
func rappeler(b *base, d demande) (objet, error) {
	if err := errors.Join(textes(d.Question), entiers(d.Jour, d.Limite)); err != nil {
		return nil, invalide
	}
	l, err := b.demander("SELECT sujet, valeur, source, debut FROM faits WHERE utilisateur = ? AND debut <= ? AND (fin IS NULL OR fin > ?)", *d.Utilisateur, *d.Jour, *d.Jour)
	if err != nil {
		return nil, err
	}
	question, trouves := mots(*d.Question), []souvenir{}
	for _, f := range l {
		s := souvenir{Sujet: f[0].(string), Valeur: f[1].(string), Source: f[2].(string), Depuis: f[3].(int64)}
		for m := range mots(s.Sujet + " " + s.Valeur) {
			if question[m] {
				s.communs++
			}
		}
		if s.communs > 0 {
			trouves = append(trouves, s)
		}
	}
	slices.SortFunc(trouves, func(x, y souvenir) int {
		return cmp.Or(cmp.Compare(y.communs, x.communs), cmp.Compare(y.Depuis, x.Depuis), cmp.Compare(x.Sujet, y.Sujet))
	})
	return objet{"souvenirs": trouves[:max(0, min(int64(len(trouves)), *d.Limite))]}, nil
}

// ---- Missions reprenables ----

var client = &http.Client{Timeout: 30 * time.Second}

func appeler(e etape, cle string) (json.RawMessage, error) {
	corps, err := json.Marshal(e.Arguments)
	if err != nil {
		return nil, invalide
	}
	r, err := http.NewRequest("POST", os.Getenv("OUTILS_URL")+"/outils/"+url.PathEscape(e.Outil), bytes.NewReader(corps))
	if err != nil {
		return nil, injoignable
	}
	r.Header.Set("Content-Type", "application/json")
	r.Header.Set("Idempotency-Key", cle)
	reponse, err := client.Do(r)
	if err != nil {
		return nil, injoignable
	}
	defer reponse.Body.Close()
	lu, err := io.ReadAll(reponse.Body)
	if err != nil || reponse.StatusCode != http.StatusOK || !json.Valid(lu) {
		return nil, injoignable
	}
	return lu, nil
}

// L'intention est écrite AVANT l'action, le résultat APRÈS. Entre les deux, une coupure laisse une étape douteuse :
// on la redemande, avec la même clé.
func mission(b *base, d demande) (objet, error) {
	if err := textes(d.Mission); err != nil || d.Etapes == nil {
		return nil, invalide
	}
	qui, nom, executees, reprises, resultats := *d.Utilisateur, *d.Mission, 0, 0, []json.RawMessage{}
	for i, e := range d.Etapes {
		if e.Outil == "" || e.Arguments == nil {
			return nil, invalide
		}
		numero := int64(i + 1)
		texte, err := json.Marshal(e) // Marshal trie les clés d'une map : le même appel donne toujours le même texte.
		if err != nil {
			return nil, invalide
		}
		l, err := b.demander("SELECT appel, resultat FROM etapes WHERE utilisateur = ? AND mission = ? AND numero = ?", qui, nom, numero)
		if err != nil {
			return nil, err
		}
		if len(l) == 1 && l[0][0] != string(texte) {
			return nil, refus("cette mission existe déjà, avec d'autres étapes")
		}
		if len(l) == 1 && l[0][1] != nil {
			resultats = append(resultats, json.RawMessage(l[0][1].(string)))
			continue
		}
		if len(l) == 1 {
			reprises++
		} else if _, err := b.changer("INSERT INTO etapes VALUES (?, ?, ?, ?, NULL)", qui, nom, numero, string(texte)); err != nil {
			return nil, err
		}
		// Sans l'encodage, « a/b » et « c » vaudraient « a » et « b/c ».
		resultat, err := appeler(e, fmt.Sprintf("%s/%s/%d", url.QueryEscape(qui), url.QueryEscape(nom), numero))
		if err != nil {
			return nil, err
		}
		if _, err := b.changer("UPDATE etapes SET resultat = ? WHERE utilisateur = ? AND mission = ? AND numero = ?", string(resultat), qui, nom, numero); err != nil {
			return nil, err
		}
		executees++
		resultats = append(resultats, resultat)
	}
	return objet{"resultats": resultats, "executees": executees, "reprises": reprises}, nil
}

// ---- Oublier et effacer ----

// La durée de conservation : les vieux messages partent, pour tout le monde. Les faits et les résumés restent.
func expirer(b *base, d demande) (objet, error) {
	if err := entiers(d.Jour, d.Duree); err != nil {
		return nil, invalide
	}
	n, err := b.changer("DELETE FROM messages WHERE jour < ?", *d.Jour-*d.Duree)
	return objet{"oublies": n}, err
}

// Toutes les tables, puis le journal de SQLite : après cela, le fichier ne contient plus un octet de cette personne.
func effacer(b *base, d demande) (objet, error) {
	comptes := objet{}
	err := b.transaction(func() error {
		for _, table := range []string{"messages", "resumes", "faits", "etapes"} {
			n, err := b.changer("DELETE FROM "+table+" WHERE utilisateur = ?", *d.Utilisateur)
			if err != nil {
				return err
			}
			comptes[table] = n
		}
		return nil
	})
	if err != nil {
		return nil, err
	}
	l, err := b.demander("PRAGMA wal_checkpoint(TRUNCATE)")
	if err != nil {
		return nil, err
	}
	return objet{"effaces": comptes, "complet": l[0][0] == int64(0)}, nil // Un autre programme lit encore ? Le journal garde alors des traces.
}

var operations = map[string]func(*base, demande) (objet, error){"ecrire": ecrire, "resumer": resumer, "contexte": contexte, "retenir": retenir,
	"rappeler": rappeler, "mission": mission, "expirer": expirer, "effacer": effacer}

func traiter(b *base, ligne []byte) (objet, error) {
	var d demande
	if json.Unmarshal(ligne, &d) != nil || d.Op == nil {
		return nil, invalide
	}
	operation, connue := operations[*d.Op]
	if !connue {
		return nil, refus("opération inconnue")
	}
	if *d.Op != "expirer" && d.Utilisateur == nil { // La seule opération qui concerne tout le monde.
		return nil, invalide
	}
	return operation(b, d)
}

func main() {
	if len(os.Args) != 2 {
		log.Fatal("usage : ./memoire base.sqlite")
	}
	b, err := ouvrir(os.Args[1])
	if err == nil {
		err = b.script(schema)
	}
	if err != nil {
		log.Fatal(err)
	}
	entree, sortie := bufio.NewReader(os.Stdin), json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	for {
		ligne, fin := entree.ReadBytes('\n') // Un Scanner s'arrêterait à 64 Kio.
		if len(ligne) > 0 {
			reponse, err := traiter(b, ligne)
			var r refus
			if errors.As(err, &r) {
				reponse = objet{"erreur": string(r)}
			} else if err != nil {
				log.Fatal(err) // Une base en erreur ne se devine pas : on s'arrête, le fichier reste cohérent.
			}
			if err := sortie.Encode(reponse); err != nil {
				log.Fatal(err)
			}
		}
		if fin != nil {
			return
		}
	}
}
