// Prépare un jeu d'entraînement : une ligne annotée en entrée, une conversation ou un refus en sortie, puis un bilan.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"hash/fnv"
	"io"
	"os"
	"regexp"
	"slices"
	"strconv"
	"strings"
)

const (
	consigne     = "Sort one server log line. Reply with one JSON object only."
	tournuresMin = 3
)

var (
	codes   = []string{"S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0"}
	secrets = []string{"password=", "passwd=", "token=", "secret=", "api_key=", "authorization: bearer "}
	nombres = regexp.MustCompile(`[0-9]+`)
)

type refus string

func (r refus) Error() string { return string(r) }

type exemple struct{ ligne, code, cible, urgence string }

type message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type garde struct {
	Ligne    int       `json:"ligne"`
	Part     string    `json:"part"`
	Tournure string    `json:"tournure"`
	Messages []message `json:"messages"`
}

func simple(s string) bool {
	return s != "" && !strings.ContainsFunc(s, func(r rune) bool { return r < ' ' || r == 0x7f })
}

// strings.ToLower toucherait aussi aux accents : tous les langages ne le font pas de la même façon.
func minuscules(s string) string {
	return strings.Map(func(r rune) rune {
		if 'A' <= r && r <= 'Z' {
			return r + 'a' - 'A'
		}
		return r
	}, s)
}

func urgence(code, ligne string) string {
	switch {
	case code == "N0":
		return "none"
	case strings.HasPrefix(ligne, "prod-"):
		return "high"
	}
	return "low"
}

// tournure rend ce qui reste quand on retire ce qui varie : la machine, la cible et les nombres.
func tournure(e exemple) string {
	_, reste, _ := strings.Cut(e.ligne, " ")
	if e.cible != "" {
		reste = strings.ReplaceAll(reste, e.cible, "{c}")
	}
	return nombres.ReplaceAllString(minuscules(reste), "0")
}

// texte lit une chaîne, et seulement une chaîne : null et 3 sont refusés.
func texte(brut json.RawMessage, s *string) bool {
	return len(brut) > 0 && brut[0] == '"' && json.Unmarshal(brut, s) == nil
}

func lire(octets []byte) (e exemple, err error) {
	var objet, fiche map[string]json.RawMessage
	if json.Unmarshal(octets, &objet) != nil || objet == nil {
		return e, refus("json")
	}
	_, reste, machine := "", "", false
	if texte(objet["ligne"], &e.ligne) {
		_, reste, machine = strings.Cut(e.ligne, " ")
	}
	if !machine || json.Unmarshal(objet["fiche"], &fiche) != nil || len(fiche) != 3 ||
		!texte(fiche["code"], &e.code) || !texte(fiche["target"], &e.cible) || !texte(fiche["urgency"], &e.urgence) ||
		!simple(e.ligne) || !simple(e.code) || !simple(e.cible) || !simple(e.urgence) {
		return e, refus("champ")
	}
	bas := minuscules(e.ligne)
	switch {
	case !slices.Contains(codes, e.code):
		return e, refus("code")
	case e.urgence != urgence(e.code, e.ligne):
		return e, refus("urgence")
	case !strings.Contains(reste, e.cible): // Apprendre à recopier, jamais à inventer.
		return e, refus("cible")
	case slices.ContainsFunc(secrets, func(s string) bool { return strings.Contains(bas, s) }):
		return e, refus("secret")
	}
	return e, nil
}

// citer écrit une chaîne JSON. json.Marshal changerait <, & et U+2028 : le modèle apprendrait à les écrire ainsi.
func citer(s string) string {
	return `"` + strings.NewReplacer(`\`, `\\`, `"`, `\"`).Replace(s) + `"`
}

type vue struct {
	code   string
	nombre int
}

type tri struct {
	interdites, lignes map[string]bool
	tournures          map[string]vue
	maximum            int
}

func (t *tri) garder(octets []byte) (string, garde, error) {
	e, err := lire(octets)
	if err != nil {
		return "", garde{}, err
	}
	forme := tournure(e)
	v, connue := t.tournures[forme]
	switch {
	case t.interdites[forme]:
		return "", garde{}, refus("fuite")
	case t.lignes[e.ligne]:
		return "", garde{}, refus("doublon")
	case connue && v.code != e.code:
		return "", garde{}, refus("contradiction")
	case v.nombre == t.maximum:
		return "", garde{}, refus("trop")
	}
	t.lignes[e.ligne] = true
	t.tournures[forme] = vue{e.code, v.nombre + 1}
	part, h := "entrainement", fnv.New32a()
	h.Write([]byte(forme))
	if h.Sum32()%5 == 0 {
		part = "validation"
	}
	reponse := fmt.Sprintf(`{"code": %s, "target": %s, "urgency": %s}`, citer(e.code), citer(e.cible), citer(e.urgence))
	return e.code, garde{Part: part, Tournure: forme, Messages: []message{{"system", consigne}, {"user", e.ligne}, {"assistant", reponse}}}, nil
}

func duTest(chemin string) (map[string]bool, error) {
	formes := map[string]bool{}
	if chemin == "" {
		return formes, nil
	}
	octets, err := os.ReadFile(chemin)
	if err != nil {
		return nil, err
	}
	for l := range bytes.Lines(octets) {
		var x struct {
			Ligne string
			Fiche struct{ Target *string }
		}
		if err := json.Unmarshal(l, &x); err != nil {
			return nil, err
		}
		if x.Fiche.Target == nil || !strings.Contains(x.Ligne, " ") {
			return nil, errors.New("exemple de test sans ligne ou sans cible")
		}
		formes[tournure(exemple{ligne: x.Ligne, cible: *x.Fiche.Target})] = true
	}
	return formes, nil
}

func entier(nom string, defaut int) (int, error) {
	if v, existe := os.LookupEnv(nom); existe {
		return strconv.Atoi(v)
	}
	return defaut, nil
}

type compte struct {
	Exemples  int `json:"exemples"`
	Tournures int `json:"tournures"`
	formes    map[string]bool
}

// parCode écrit les codes dans l'ordre de la nomenclature : une table de Go n'a pas d'ordre.
type parCode map[string]*compte

func (p parCode) MarshalJSON() ([]byte, error) {
	var b bytes.Buffer
	for i, c := range codes {
		x, _ := json.Marshal(p[c])
		fmt.Fprintf(&b, "%c%q:%s", ",{"[btoi(i == 0)], c, x)
	}
	b.WriteByte('}')
	return b.Bytes(), nil
}

func btoi(b bool) int {
	if b {
		return 1
	}
	return 0
}

func faire(entree io.Reader, sortie io.Writer) error {
	interdites, err := duTest(os.Getenv("TEST"))
	maximum, err2 := entier("MAX", 20)
	minimum, err3 := entier("MIN", 10)
	if err := errors.Join(err, err2, err3); err != nil {
		return err
	}
	t := tri{interdites: interdites, lignes: map[string]bool{}, tournures: map[string]vue{}, maximum: maximum}
	parts, refuses, appris, lues := map[string]int{}, map[string]int{}, parCode{}, 0
	for _, c := range codes {
		appris[c] = &compte{formes: map[string]bool{}}
	}
	ecrire := json.NewEncoder(sortie)
	ecrire.SetEscapeHTML(false)
	lecteur := bufio.NewReader(entree)
	for {
		octets, err := lecteur.ReadBytes('\n')
		if len(octets) == 0 && err != nil {
			break
		}
		lues++
		code, g, err := t.garder(octets)
		if err != nil {
			refuses[err.Error()]++
			ecrire.Encode(map[string]any{"ligne": lues, "refus": err.Error()})
			continue
		}
		g.Ligne = lues
		parts[g.Part]++
		if g.Part == "entrainement" {
			appris[code].Exemples++
			appris[code].formes[g.Tournure] = true
		}
		ecrire.Encode(g)
	}
	etat, gardees := "pret", parts["entrainement"]+parts["validation"]
	for _, c := range appris {
		c.Tournures = len(c.formes)
		if c.Exemples < minimum {
			etat = "insuffisant"
		} else if c.Tournures < tournuresMin && etat == "pret" {
			etat = "monotone"
		}
	}
	if gardees == 0 {
		etat = "vide"
	}
	return ecrire.Encode(map[string]any{"bilan": map[string]any{"lues": lues, "gardees": gardees, "refus": refuses,
		"entrainement": parts["entrainement"], "validation": parts["validation"], "codes": appris, "etat": etat}})
}

func main() {
	sortie := bufio.NewWriter(os.Stdout)
	if err := faire(os.Stdin, sortie); err != nil {
		fmt.Fprintln(os.Stderr, "jeu de test ou réglage illisible :", err)
		os.Exit(2)
	}
	sortie.Flush()
}
