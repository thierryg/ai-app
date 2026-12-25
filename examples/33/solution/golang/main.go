// La recette d'un projet : chaque exigence a-t-elle une preuve, récente, mesurée sur la version que l'on livre ?
// Lit le dossier en JSON sur l'entrée standard. Rend une ligne par exigence, menace et décision, puis le verdict.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"
	"strconv"
	"time"
	"unicode/utf8"
)

const grave = 15 // Vraisemblance x gravité : au-delà, personne ne peut accepter seul.

type objet = map[string]any
type regle struct {
	nom   string
	juste func(any) bool
}

func texte(v any) bool { s, ok := v.(string); return ok && s != "" }
func texteOuRien(v any) bool {
	_, ok := v.(string)
	return ok || v == nil
}
func booleen(v any) bool { _, ok := v.(bool); return ok }
func jour(v any) bool    { _, ok := date(v); return ok }

func date(v any) (time.Time, bool) {
	s, _ := v.(string)
	t, err := time.Parse(time.DateOnly, s)
	return t, err == nil && t.Year() > 0
}

// Un nombre reste un texte jusqu'ici (UseNumber) : « 1.5 » ne passe pas pour un entier.
func valeur(v any) (int64, bool) {
	n, ok := v.(json.Number)
	if !ok {
		return 0, false
	}
	x, err := strconv.ParseInt(n.String(), 10, 64)
	return x, err == nil
}

func entier(bas, haut int64) func(any) bool {
	return func(v any) bool { x, ok := valeur(v); return ok && x >= bas && x <= haut }
}

func parmi(choix ...string) func(any) bool {
	return func(v any) bool { s, ok := v.(string); return ok && slices.Contains(choix, s) }
}

func liste(juste func(any) bool, vide bool) func(any) bool {
	return func(v any) bool {
		l, ok := v.([]any)
		return ok && (vide || len(l) > 0) && !slices.ContainsFunc(l, func(x any) bool { return !juste(x) })
	}
}

var globales = []regle{{"commit", texte}, {"jour", jour}, {"validite_jours", entier(0, 3650)}}
var genres = []struct {
	nom    string
	regles []regle
	cite   string // Le champ qui désigne autre chose, et la liste où le chercher.
	dans   string
}{
	{"preuves", []regle{{"id", texte}, {"commit", texte}, {"jour", jour}, {"calcul", parmi("p50", "p95", "max", "min", "somme", "part")}, {"valeurs", liste(entier(0, 1e12), false)}}, "", ""},
	{"exigences", []regle{{"id", texte}, {"bloquante", booleen}, {"sens", parmi("max", "min")}, {"seuil", entier(0, 1e15)}, {"preuve", texteOuRien}}, "preuve", "preuves"},
	{"menaces", []regle{{"id", texte}, {"vraisemblance", entier(1, 5)}, {"gravite", entier(1, 5)}, {"exigence", texteOuRien}, {"acceptee_par", texteOuRien}}, "exigence", "exigences"},
	{"decisions", []regle{{"id", texte}, {"ecartes", liste(texte, true)}, {"exigences", liste(texte, true)}}, "exigences", "exigences"},
}

func champs(v any, regles []regle, ou string) (objet, error) {
	o, ok := v.(objet)
	if !ok {
		return nil, fmt.Errorf("champ invalide : %s", ou[:len(ou)-1])
	}
	for _, r := range regles {
		if x, present := o[r.nom]; !present || !r.juste(x) {
			return nil, fmt.Errorf("champ invalide : %s%s", ou, r.nom)
		}
	}
	return o, nil
}

// Le premier défaut arrête tout : un dossier mal rempli ne reçoit pas de note.
func controler(v any) (objet, map[string]map[string]objet, error) {
	dossier, ok := v.(objet)
	if !ok {
		return nil, nil, errors.New("illisible")
	}
	if _, err := champs(v, globales, ""); err != nil {
		return nil, nil, err
	}
	connus := map[string]map[string]objet{}
	for _, g := range genres {
		l, ok := dossier[g.nom].([]any)
		if !ok {
			return nil, nil, fmt.Errorf("champ invalide : %s", g.nom)
		}
		connus[g.nom] = map[string]objet{}
		for i, x := range l {
			o, err := champs(x, g.regles, fmt.Sprintf("%s[%d].", g.nom, i))
			if err != nil {
				return nil, nil, err
			}
			id := o["id"].(string)
			if _, deja := connus[g.nom][id]; deja {
				return nil, nil, fmt.Errorf("double : %s", id)
			}
			cibles, plusieurs := o[g.cite].([]any)
			if !plusieurs && o[g.cite] != nil {
				cibles = []any{o[g.cite]}
			}
			for _, c := range cibles {
				if _, connu := connus[g.dans][c.(string)]; !connu {
					return nil, nil, fmt.Errorf("inconnu : %s", c)
				}
			}
			connus[g.nom][id] = o
		}
	}
	if len(connus["exigences"]) == 0 {
		return nil, nil, errors.New("aucune exigence")
	}
	return dossier, connus, nil
}

func nombre(o objet, nom string) int64 { x, _ := valeur(o[nom]); return x }

func mesurer(calcul string, valeurs []any) int64 {
	v := make([]int64, len(valeurs))
	var somme, positives int64
	for i, x := range valeurs {
		v[i], _ = valeur(x)
		somme += v[i]
		if v[i] > 0 {
			positives++
		}
	}
	slices.Sort(v)
	n := len(v)
	switch calcul {
	case "somme":
		return somme
	case "part": // Pour mille : combien de valeurs ne sont pas nulles.
		return 1000 * positives / int64(n)
	}
	return v[map[string]int{"min": 1, "max": n, "p50": (n + 1) / 2, "p95": (95*n + 99) / 100}[calcul]-1]
}

type ligneExigence struct {
	Exigence string `json:"exigence"`
	Etat     string `json:"etat"`
	Mesure   *int64 `json:"mesure"` // L'adresse : « pas mesuré » n'est pas zéro.
	Raison   string `json:"raison"`
}

// L'état d'une exigence, la mesure, et la raison. L'ordre compte : une preuve périmée n'est pas lue.
func juger(e, dossier objet, preuves map[string]objet) ligneExigence {
	id := e["id"].(string)
	if e["preuve"] == nil {
		return ligneExigence{id, "sans preuve", nil, "aucune preuve"}
	}
	p := preuves[e["preuve"].(string)]
	if p["commit"] != dossier["commit"] {
		return ligneExigence{id, "périmée", nil, fmt.Sprintf("mesurée sur %s", p["commit"])}
	}
	livre, _ := date(dossier["jour"])
	mesure, _ := date(p["jour"])
	age, valeurs := int64(livre.Sub(mesure).Hours())/24, p["valeurs"].([]any)
	switch {
	case age < 0:
		return ligneExigence{id, "périmée", nil, "datée du futur"}
	case age > nombre(dossier, "validite_jours"):
		return ligneExigence{id, "périmée", nil, fmt.Sprintf("mesurée il y a %d jours", age)}
	case p["calcul"] == "p95" && len(valeurs) < 20: // Sur cinq mesures, « 95 % » est simplement la plus grande.
		return ligneExigence{id, "sans preuve", nil, fmt.Sprintf("20 mesures au moins, %d reçues", len(valeurs))}
	}
	m, seuil := mesurer(p["calcul"].(string), valeurs), nombre(e, "seuil")
	tenue, sens := m <= seuil, "plus"
	if e["sens"] == "min" {
		tenue, sens = m >= seuil, "moins"
	}
	etat := "manquée"
	if tenue {
		etat = "tenue"
	}
	return ligneExigence{id, etat, &m, fmt.Sprintf("attendu : %d au %s", seuil, sens)}
}

type bilan struct {
	Verdict   string   `json:"verdict"`
	Tenues    int      `json:"tenues"`
	Exigences int      `json:"exigences"`
	Ouvertes  int      `json:"ouvertes"`
	Reste     []string `json:"reste"`
}

func recevoir(v any) ([]any, bilan, error) {
	dossier, connus, err := controler(v)
	if err != nil {
		return nil, bilan{}, err
	}
	var lignes []any
	etats, refus := map[string]string{}, false
	b := bilan{Exigences: len(connus["exigences"]), Reste: []string{}}
	noter := func(id string, bon bool, ligne any) {
		lignes = append(lignes, ligne)
		if !bon {
			b.Reste = append(b.Reste, id)
		}
	}
	for _, x := range dossier["exigences"].([]any) {
		l := juger(x.(objet), dossier, connus["preuves"])
		etats[l.Exigence] = l.Etat
		if l.Etat == "tenue" {
			b.Tenues++
		}
		refus = refus || l.Etat == "manquée" && x.(objet)["bloquante"].(bool)
		noter(l.Exigence, l.Etat == "tenue", l)
	}
	for _, x := range dossier["menaces"].([]any) {
		m := x.(objet)
		risque, etat := nombre(m, "vraisemblance")*nombre(m, "gravite"), "ouverte"
		exigence, _ := m["exigence"].(string)
		par, _ := m["acceptee_par"].(string)
		if etats[exigence] == "tenue" {
			etat = "couverte"
		} else if par != "" && risque < grave {
			etat = "acceptée"
		} else {
			b.Ouvertes++
			refus = refus || risque >= grave
		}
		noter(m["id"].(string), etat != "ouverte", struct {
			Menace string `json:"menace"`
			Risque int64  `json:"risque"`
			Etat   string `json:"etat"`
		}{m["id"].(string), risque, etat})
	}
	for _, x := range dossier["decisions"].([]any) {
		d := x.(objet)
		exigences, etat := d["exigences"].([]any), "étayée"
		if len(d["ecartes"].([]any)) == 0 {
			etat = "sans alternative"
		} else if len(exigences) == 0 || slices.ContainsFunc(exigences, func(e any) bool { return etats[e.(string)] != "tenue" }) {
			etat = "à revoir"
		}
		noter(d["id"].(string), etat == "étayée", struct {
			Decision string `json:"decision"`
			Etat     string `json:"etat"`
		}{d["id"].(string), etat})
	}
	b.Verdict = "recevable"
	if refus {
		b.Verdict = "refusé"
	} else if len(b.Reste) > 0 {
		b.Verdict = "à compléter"
	}
	return append(lignes, b), b, nil
}

func main() {
	entree, _ := io.ReadAll(os.Stdin)
	lecteur := json.NewDecoder(bytes.NewReader(entree))
	lecteur.UseNumber()
	var v any
	err := lecteur.Decode(&v)
	if _, suite := lecteur.Token(); err != nil || suite != io.EOF || !utf8.Valid(entree) { // Decode s'arrête après le premier objet : le reste doit être vide.
		err = errors.New("illisible")
	}
	var lignes []any
	var b bilan
	if err == nil {
		lignes, b, err = recevoir(v)
	}
	code := 1
	if err != nil {
		lignes, code = []any{map[string]string{"erreur": err.Error()}}, 2
	} else if b.Verdict == "recevable" {
		code = 0
	}
	sortie := json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	for _, l := range lignes {
		_ = sortie.Encode(l)
	}
	os.Exit(code)
}
