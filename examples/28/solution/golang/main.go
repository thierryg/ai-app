// Le relais d'un assistant documentaire : des versions scellées, un canari, des gardes, un journal que l'on peut rejouer.
// Une ligne JSON entre, une ligne JSON sort : question, retour, rejouer, canari, promouvoir, revenir, etat.
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"hash/fnv"
	"io"
	"math"
	"net/http"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"time"
)

var pieces = []string{"prompt", "modele", "parametres", "index", "gardes", "jeu"}

type objet = map[string]any

type passage struct {
	ID    string `json:"id"`
	Texte string `json:"texte"`
	mots  map[string]bool
}

type version struct {
	id, prompt, modele string
	parametres         struct {
		Temperature float64 `json:"temperature"`
		MaxTokens   int     `json:"max_tokens"`
		Passages    int     `json:"passages"`
	}
	gardes struct {
		LongueurMax int      `json:"longueur_max"`
		Entree      []string `json:"entree"`
		Sortie      []string `json:"sortie"`
		Source      bool     `json:"source"`
		Repli       string   `json:"repli"`
	}
	index []passage
}

type etatServi struct {
	Stable     string  `json:"stable"`
	Precedente *string `json:"precedente,omitempty"`
	Canari     *string `json:"canari"`
	Part       int     `json:"part"`
}

type entree struct {
	Trace    string   `json:"trace"`
	Version  string   `json:"version"`
	Personne string   `json:"personne"`
	Question string   `json:"question"`
	Passages []string `json:"passages"`
	Demande  *string  `json:"demande"`
	Brut     *string  `json:"brut"`
	Modele   *string  `json:"modele"`
	Jetons   int      `json:"jetons"`
	Garde    *string  `json:"garde"`
	avis     string
}

type compteur struct {
	Demandes        int `json:"demandes"`
	Gardes          int `json:"gardes"`
	Mauvais         int `json:"mauvais"`
	Pannes          int `json:"pannes"`
	ModeleInattendu int `json:"modele_inattendu"`
	Jetons          int `json:"jetons"`
}

type mesure struct{ n, rates int }

type relais struct {
	versions          map[string]*version
	chemin, journal   string
	url               string
	minimum           int
	marge             float64
	etat              etatServi
	traces            map[string]*entree
	compteurs         map[string]*compteur
	essai             map[string]mesure
}

type refus string

func (r refus) Error() string { return string(r) }

func empreinte(texte string) string { return fmt.Sprintf("%x", sha256.Sum256([]byte(texte))) }

// Une version est la somme de ses pièces : changer un octet de l'une change le nom de l'ensemble.
func identifiant(p map[string]string) string {
	var b strings.Builder
	for _, nom := range pieces {
		fmt.Fprintf(&b, "%s\n%s\n", nom, empreinte(p[nom]))
	}
	return empreinte(b.String())[:12]
}

func hacher(texte string) uint32 {
	h := fnv.New32a()
	io.WriteString(h, texte)
	return h.Sum32()
}

// A à Z seulement : strings.ToLower toucherait aussi les accents.
func minuscules(texte string) string {
	return strings.Map(func(r rune) rune {
		if r >= 'A' && r <= 'Z' {
			return r + 32
		}
		return r
	}, texte)
}

// Lettres et chiffres ASCII, ou caractères non ASCII, sur au moins quatre octets.
func mots(texte string) map[string]bool {
	m := map[string]bool{}
	for _, mot := range strings.FieldsFunc(minuscules(texte), func(r rune) bool {
		return r < 128 && (r < 'a' || r > 'z') && (r < '0' || r > '9')
	}) {
		if len(mot) >= 4 {
			m[mot] = true
		}
	}
	return m
}

func ouvrir(chemin string) (*version, error) {
	brut, err := os.ReadFile(chemin)
	if err != nil {
		return nil, err
	}
	var s struct {
		ID     string            `json:"id"`
		Pieces map[string]string `json:"pieces"`
	}
	if err := json.Unmarshal(brut, &s); err != nil {
		return nil, err
	}
	if nom := filepath.Base(chemin); s.ID+".json" != nom || identifiant(s.Pieces) != s.ID {
		return nil, fmt.Errorf("%s : la version a été modifiée après avoir été scellée", nom)
	}
	v := &version{id: s.ID, prompt: s.Pieces["prompt"], modele: s.Pieces["modele"]}
	err = errors.Join(json.Unmarshal([]byte(s.Pieces["parametres"]), &v.parametres), json.Unmarshal([]byte(s.Pieces["gardes"]), &v.gardes))
	for ligne := range strings.Lines(s.Pieces["index"]) {
		if strings.TrimSpace(ligne) == "" {
			continue
		}
		var p passage
		err = errors.Join(err, json.Unmarshal([]byte(ligne), &p))
		p.mots = mots(p.Texte)
		v.index = append(v.index, p)
	}
	return v, err
}

func demarrer() (*relais, error) {
	r := &relais{versions: map[string]*version{}, chemin: os.Getenv("ETAT"), journal: os.Getenv("JOURNAL"), url: strings.TrimSuffix(os.Getenv("LLM_BASE_URL"), "/"),
		traces: map[string]*entree{}, compteurs: map[string]*compteur{}, essai: map[string]mesure{}}
	var e1, e2 error
	r.minimum, e1 = strconv.Atoi(cmp.Or(os.Getenv("MINIMUM"), "20"))
	r.marge, e2 = strconv.ParseFloat(cmp.Or(os.Getenv("MARGE"), "0.1"), 64)
	if err := errors.Join(e1, e2); err != nil {
		return nil, err
	}
	fichiers, _ := filepath.Glob(filepath.Join(os.Getenv("VERSIONS"), "*.json"))
	for _, f := range fichiers {
		v, err := ouvrir(f)
		if err != nil {
			return nil, err
		}
		r.versions[v.id] = v
	}
	brut, err := os.ReadFile(r.chemin)
	if err == nil {
		err = json.Unmarshal(brut, &r.etat)
	}
	if err != nil {
		return nil, err
	}
	for _, v := range []*string{&r.etat.Stable, r.etat.Canari} {
		if v != nil && r.versions[*v] == nil {
			return nil, fmt.Errorf("version %s introuvable", *v)
		}
	}
	journal, err := os.ReadFile(r.journal)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	for ligne := range bytes.Lines(journal) {
		e := &entree{}
		if err := json.Unmarshal(ligne, e); err != nil {
			return nil, err
		}
		r.traces[e.Trace] = e
	}
	return r, nil
}

// --- Les versions en service ---

func (r *relais) enregistrer(e etatServi) (any, error) {
	r.etat = e
	r.essai = map[string]mesure{} // Une nouvelle comparaison commence.
	brut, _ := json.Marshal(e)
	if err := os.WriteFile(r.chemin+".tmp", append(brut, '\n'), 0o644); err != nil {
		return nil, err
	}
	return e, os.Rename(r.chemin+".tmp", r.chemin)
}

// La même personne reste du même côté. Augmenter la part ne fait qu'ajouter des personnes.
func (r *relais) choisir(utilisateur string) *version {
	if r.etat.Canari != nil && int(hacher(utilisateur)%100) < r.etat.Part {
		return r.versions[*r.etat.Canari]
	}
	return r.versions[r.etat.Stable]
}

func (r *relais) compteur(v string) *compteur {
	if r.compteurs[v] == nil {
		r.compteurs[v] = &compteur{}
	}
	return r.compteurs[v]
}

func (r *relais) mesurer(v string, demande int, echec bool) {
	m := r.essai[v]
	m.n += demande
	if echec {
		m.rates++
	}
	r.essai[v] = m
}

// Le canari échoue-t-il nettement plus que la version stable, pendant la même période ?
func (r *relais) signaler(o objet) (any, error) {
	if r.etat.Canari == nil {
		return o, nil
	}
	canari := *r.etat.Canari
	c, s := r.essai[canari], r.essai[r.etat.Stable]
	if c.n < r.minimum || s.n == 0 || float64(c.rates)/float64(c.n) <= float64(s.rates)/float64(s.n)+r.marge {
		return o, nil
	}
	o["evenement"] = fmt.Sprintf("retour arrière : %s échoue %d fois sur %d, %s %d fois sur %d", canari, c.rates, c.n, r.etat.Stable, s.rates, s.n)
	_, err := r.enregistrer(etatServi{Stable: r.etat.Stable, Precedente: r.etat.Precedente})
	return o, err
}

// --- Une question ---

// Tout ce qui part vers le modèle, reconstruit à l'identique depuis la version et la question.
func preparer(v *version, question string) ([]string, string) {
	type note struct{ n, i int }
	q := mots(question)
	var notes []note
	for i, p := range v.index {
		n := 0
		for m := range q {
			if p.mots[m] {
				n++
			}
		}
		if n > 0 {
			notes = append(notes, note{n, i})
		}
	}
	slices.SortStableFunc(notes, func(a, b note) int { return b.n - a.n })
	ids, texte := []string{}, "Passages :\n"
	for _, n := range notes[:min(len(notes), v.parametres.Passages)] {
		ids = append(ids, v.index[n.i].ID)
		texte += fmt.Sprintf("[%s] %s\n", v.index[n.i].ID, v.index[n.i].Texte)
	}
	return ids, texte + "\nQuestion : " + question
}

var client = &http.Client{Timeout: time.Minute}

func (r *relais) appeler(v *version, utilisateur string) (texte, modele string, jetons int, ok bool) {
	corps, _ := json.Marshal(objet{"model": v.modele, "temperature": v.parametres.Temperature, "max_tokens": v.parametres.MaxTokens,
		"messages": []objet{{"role": "system", "content": v.prompt}, {"role": "user", "content": utilisateur}}})
	rep, err := client.Post(r.url+"/chat/completions", "application/json", bytes.NewReader(corps))
	if err != nil {
		return
	}
	defer rep.Body.Close()
	var d struct {
		Model   string
		Choices []struct{ Message struct{ Content *string } }
		Usage   struct {
			Prompt     int `json:"prompt_tokens"`
			Completion int `json:"completion_tokens"`
		}
	}
	if rep.StatusCode != 200 || json.NewDecoder(rep.Body).Decode(&d) != nil || len(d.Choices) == 0 || d.Choices[0].Message.Content == nil {
		return
	}
	return *d.Choices[0].Message.Content, d.Model, d.Usage.Prompt + d.Usage.Completion, true
}

func contient(texte string, interdits []string) bool {
	texte = minuscules(texte)
	return slices.ContainsFunc(interdits, func(x string) bool { return strings.Contains(texte, x) })
}

func (r *relais) repondre(question, utilisateur string) (any, error) {
	v := r.choisir(utilisateur)
	e := &entree{Trace: fmt.Sprintf("t%d", len(r.traces)+1), Version: v.id, Personne: fmt.Sprintf("%08x", hacher(utilisateur)), Question: question, Passages: []string{}}
	garder := func(motif string) { e.Garde = &motif }
	if lettres := []rune(question); len(lettres) > v.gardes.LongueurMax {
		garder("entree : trop longue")
		e.Question = string(lettres[:v.gardes.LongueurMax])
	} else if contient(question, v.gardes.Entree) {
		garder("entree : interdite")
	} else {
		var message string
		if e.Passages, message = preparer(v, question); len(e.Passages) == 0 {
			garder("entree : aucun passage")
		} else {
			demande := empreinte(v.prompt + "\n" + message)
			e.Demande = &demande
			if texte, modele, jetons, ok := r.appeler(v, message); ok {
				e.Brut, e.Modele, e.Jetons = &texte, &modele, jetons
			} else {
				garder("panne")
			}
		}
	}
	sources := []string{}
	if e.Brut != nil {
		for _, i := range e.Passages {
			if strings.Contains(*e.Brut, "["+i+"]") {
				sources = append(sources, i)
			}
		}
		if contient(*e.Brut, v.gardes.Sortie) {
			garder("sortie : interdite")
		} else if v.gardes.Source && len(sources) == 0 {
			garder("sortie : sans source")
		}
	}
	if err := r.consigner(e); err != nil {
		return nil, err
	}

	c := r.compteur(v.id)
	c.Demandes++
	c.Jetons += e.Jetons
	panne := e.Garde != nil && *e.Garde == "panne"
	if panne {
		c.Pannes++
	} else if e.Garde != nil {
		c.Gardes++
	}
	r.mesurer(v.id, 1, panne || e.Garde != nil && strings.HasPrefix(*e.Garde, "sortie"))
	o := objet{"trace": e.Trace, "version": v.id, "reponse": v.gardes.Repli, "sources": []string{}, "garde": e.Garde}
	if e.Garde == nil {
		o["reponse"], o["sources"] = *e.Brut, sources
	}
	if e.Modele != nil && *e.Modele != v.modele {
		c.ModeleInattendu++
		o["alerte"] = fmt.Sprintf("modèle inattendu : %s au lieu de %s", *e.Modele, v.modele)
	}
	return r.signaler(o)
}

func (r *relais) consigner(e *entree) error {
	r.traces[e.Trace] = e
	f, err := os.OpenFile(r.journal, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
	if err != nil {
		return err
	}
	brut, _ := json.Marshal(e)
	_, err = f.Write(append(brut, '\n'))
	return errors.Join(err, f.Close())
}

// --- Les autres ordres ---

func (r *relais) noter(t string, avis any) (any, error) {
	e := r.traces[t]
	switch {
	case e == nil:
		return nil, refus("trace inconnue")
	case avis != "bon" && avis != "mauvais":
		return nil, refus("avis : bon ou mauvais")
	case e.avis != "":
		return nil, refus("trace déjà notée")
	}
	e.avis = avis.(string) // En mémoire seulement : le journal ne se réécrit pas.
	if e.avis == "mauvais" {
		r.compteur(e.Version).Mauvais++
		r.mesurer(e.Version, 0, e.Garde == nil) // Une réponse déjà comptée en échec ne l'est pas deux fois.
	}
	return r.signaler(objet{"note": t, "avis": avis})
}

func (r *relais) rejouer(t string) (any, error) {
	e := r.traces[t]
	if e == nil {
		return nil, refus("trace inconnue")
	}
	if e.Demande == nil {
		return nil, refus("aucun appel au modèle à rejouer")
	}
	v := r.versions[e.Version]
	if v == nil {
		return nil, refus("version " + e.Version + " introuvable")
	}
	passages, message := preparer(v, e.Question)
	apres, modele, _, ok := r.appeler(v, message)
	if !ok {
		return nil, refus("panne")
	}
	return objet{"rejeu": t, "version": v.id, "meme_demande": slices.Equal(passages, e.Passages) && empreinte(v.prompt+"\n"+message) == *e.Demande,
		"meme_modele": e.Modele != nil && modele == *e.Modele, "meme_reponse": e.Brut != nil && apres == *e.Brut, "avant": e.Brut, "apres": apres}, nil
}

func (r *relais) ordre(ligne []byte) (any, error) {
	var x any
	if json.Unmarshal(ligne, &x) != nil {
		return nil, refus("json")
	}
	o, _ := x.(objet)
	question, ok1 := o["question"].(string)
	utilisateur, ok2 := o["utilisateur"].(string)
	if ok1 && ok2 && strings.TrimSpace(question) != "" {
		return r.repondre(question, utilisateur)
	}
	if t, ok := o["retour"].(string); ok {
		return r.noter(t, o["avis"])
	}
	if t, ok := o["rejouer"].(string); ok {
		return r.rejouer(t)
	}
	if c, ok := o["canari"].(string); ok {
		part, ok := o["part"].(float64)
		switch {
		case r.versions[c] == nil:
			return nil, refus("version inconnue")
		case c == r.etat.Stable:
			return nil, refus("cette version est déjà en service")
		case !ok || part != math.Trunc(part) || part < 1 || part > 99:
			return nil, refus("part : de 1 à 99")
		}
		return r.enregistrer(etatServi{Stable: r.etat.Stable, Precedente: r.etat.Precedente, Canari: &c, Part: int(part)})
	}
	ancienne := r.etat.Stable
	switch {
	case o["promouvoir"] == true && r.etat.Canari == nil:
		return nil, refus("aucun canari")
	case o["promouvoir"] == true:
		return r.enregistrer(etatServi{Stable: *r.etat.Canari, Precedente: &ancienne})
	case o["revenir"] == true && r.etat.Canari != nil:
		return r.enregistrer(etatServi{Stable: r.etat.Stable, Precedente: r.etat.Precedente})
	case o["revenir"] == true && r.etat.Precedente == nil:
		return nil, refus("aucune version précédente")
	case o["revenir"] == true:
		return r.enregistrer(etatServi{Stable: *r.etat.Precedente, Precedente: &ancienne})
	case o["etat"] == true:
		return objet{"stable": r.etat.Stable, "canari": r.etat.Canari, "part": r.etat.Part, "versions": r.compteurs}, nil
	}
	return nil, refus("ordre inconnu")
}

func main() {
	r, err := demarrer()
	if err != nil {
		fmt.Fprintln(os.Stderr, "démarrage refusé :", err)
		os.Exit(2)
	}
	lecteur, sortie := bufio.NewReader(os.Stdin), json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	for {
		ligne, fin := lecteur.ReadBytes('\n')
		if len(ligne) > 0 {
			rep, err := r.ordre(ligne)
			var non refus
			if errors.As(err, &non) {
				rep = objet{"erreur": string(non)}
			} else if err != nil {
				fmt.Fprintln(os.Stderr, err)
				os.Exit(1)
			}
			sortie.Encode(rep)
		}
		if fin != nil {
			return
		}
	}
}
