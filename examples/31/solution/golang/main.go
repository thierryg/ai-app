// Un relecteur : il lit une modification, interroge un modèle fichier par fichier, et ne garde que les remarques vérifiables.
package main

import (
	"bytes"
	"cmp"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

var (
	gravites = []string{"bloquant", "important", "mineur"}
	secrets  = []string{"secret", "token", "password", "motdepasse", "mot_de_passe", "api_key", "cle_api"}
	entete   = regexp.MustCompile(`^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@`)
	appels   = 0
)

type regles struct {
	Consigne   string          `json:"consigne"`
	Schema     json.RawMessage `json:"schema"`
	Ignorer    []string        `json:"ignorer"`
	GraviteMin string          `json:"gravite_min"`
	Maximum    int             `json:"maximum"`
	Jetons     int             `json:"jetons"`
}

type ligne struct {
	signe  byte
	numero int // dans la nouvelle version ; 0 pour une ligne disparue
	texte  string
}

type fichier struct {
	nom    string
	lignes []ligne
}

type remarque struct {
	Fichier  string `json:"fichier"`
	Ligne    int    `json:"ligne"`
	Gravite  string `json:"gravite"`
	Probleme string `json:"probleme"`
	Scenario string `json:"scenario"`
	Source   string `json:"source"`
}

type ecart struct {
	Fichier string `json:"fichier"`
	Ligne   int    `json:"ligne"`
	Raison  string `json:"raison"`
}

type nonRelu struct {
	Fichier string `json:"fichier"`
	Raison  string `json:"raison"`
}

type bilan struct {
	Verdict   string     `json:"verdict"`
	Remarques []remarque `json:"remarques"`
	Ecartees  []ecart    `json:"ecartees"`
	NonRelus  []nonRelu  `json:"non_relus"`
	Appels    int        `json:"appels"`
}

// ---- Lire la modification ----

func nombre(texte string) int {
	if texte == "" {
		return 1
	}
	n, _ := strconv.Atoi(texte)
	return n
}

// lire suit les compteurs de « @@ », pas l'apparence des lignes.
func lire(texte string) ([]fichier, error) {
	var fichiers []fichier
	ouvert, ancien, nouveau, numero := false, 0, 0, 0
	for i, l := range strings.Split(texte, "\n") {
		if ancien > 0 || nouveau > 0 {
			var signe byte
			if l != "" {
				signe = l[0]
			}
			if signe == '\\' { // « \ No newline at end of file »
				continue
			}
			if signe != '+' && signe != '-' && signe != ' ' || signe == '+' && nouveau == 0 || signe == '-' && ancien == 0 {
				return nil, fmt.Errorf("ligne %d : modification coupée", i+1)
			}
			lue := ligne{signe, numero, l[1:]}
			if signe != '+' {
				ancien--
			}
			if signe != '-' {
				nouveau--
				numero++
			} else {
				lue.numero = 0
			}
			if ouvert {
				f := &fichiers[len(fichiers)-1]
				f.lignes = append(f.lignes, lue)
			}
		} else if nom, ok := strings.CutPrefix(l, "+++ "); ok {
			nom, _, _ = strings.Cut(nom, "\t")
			ouvert = nom != "/dev/null" // Un fichier supprimé n'a plus rien à relire.
			if ouvert {
				fichiers = append(fichiers, fichier{nom: strings.TrimPrefix(nom, "b/")})
			}
		} else if m := entete.FindStringSubmatch(l); m != nil {
			if !ouvert && len(fichiers) == 0 && !strings.Contains(texte, "+++ ") {
				return nil, fmt.Errorf("ligne %d : aucun nom de fichier", i+1)
			}
			ancien, numero, nouveau = nombre(m[1]), nombre(m[2]), nombre(m[3])
		}
	}
	if ancien > 0 || nouveau > 0 {
		return nil, errors.New("modification coupée")
	}
	return fichiers, nil
}

func minuscules(texte string) string {
	return strings.Map(func(r rune) rune {
		if r >= 'A' && r <= 'Z' {
			return r + 32
		}
		return r
	}, texte)
}

// masquer dit aussi si un secret a été caché. Ce qui part chez un fournisseur ne revient pas.
func masquer(texte string) (string, bool) {
	bas, debut := minuscules(texte), -1
	for _, s := range secrets {
		if i := strings.Index(bas, s); i >= 0 && (debut < 0 || i+len(s) < debut) {
			debut = i + len(s)
		}
	}
	if debut < 0 {
		return texte, false
	}
	for debut < len(texte) && texte[debut] != '=' && texte[debut] != ':' {
		debut++
	}
	debut++
	for debut < len(texte) && texte[debut] == ' ' {
		debut++
	}
	if debut >= len(texte) || texte[debut] != '"' && texte[debut] != '\'' {
		return texte, false
	}
	taille := strings.IndexByte(texte[debut+1:], texte[debut])
	if taille < 0 || utf8.RuneCountInString(texte[debut+1:debut+1+taille]) < 8 {
		return texte, false
	}
	return texte[:debut+1] + "***" + texte[debut+1+taille:], true
}

func ignore(nom string, motifs []string) bool {
	return slices.ContainsFunc(motifs, func(m string) bool {
		if fin, ok := strings.CutPrefix(m, "*"); ok {
			return strings.HasSuffix(nom, fin)
		}
		if debut, ok := strings.CutSuffix(m, "*"); ok {
			return strings.HasPrefix(nom, debut)
		}
		return nom == m
	})
}

// ---- Interroger ----

type objet = map[string]any

// demander rend les remarques brutes, ou une raison. Un second essai si le serveur est occupé, jamais trois.
func demander(r regles, nom string, lignes []ligne) ([]any, string) {
	var montrees strings.Builder
	for _, l := range lignes {
		numero := ""
		if l.numero > 0 {
			numero = strconv.Itoa(l.numero)
		}
		fmt.Fprintf(&montrees, "\n%c %4s| %s", l.signe, numero, l.texte)
	}
	corps, _ := json.Marshal(objet{
		"model": cmp.Or(os.Getenv("LLM_MODEL"), "faux-llm-1"), "temperature": 0, "max_tokens": r.Jetons,
		"response_format": objet{"type": "json_schema", "json_schema": objet{"name": "revue", "strict": true, "schema": r.Schema}},
		"messages":        []objet{{"role": "system", "content": r.Consigne}, {"role": "user", "content": "Fichier : " + nom + montrees.String()}},
	})
	client, raison := http.Client{Timeout: 120 * time.Second}, ""
	for range 2 {
		appels++
		requete, err := http.NewRequest("POST", os.Getenv("LLM_BASE_URL")+"/chat/completions", bytes.NewReader(corps))
		if err != nil {
			return nil, "serveur injoignable"
		}
		requete.Header.Set("Content-Type", "application/json")
		if cle := os.Getenv("LLM_API_KEY"); cle != "" {
			requete.Header.Set("Authorization", "Bearer "+cle)
		}
		reponse, err := client.Do(requete)
		if err != nil {
			raison = "serveur injoignable"
			continue
		}
		recu, err := io.ReadAll(reponse.Body)
		reponse.Body.Close()
		if err != nil {
			raison = "serveur injoignable"
			continue
		}
		if code := reponse.StatusCode; code != 200 {
			raison = fmt.Sprintf("HTTP %d", code)
			if code != 429 && code < 500 {
				return nil, raison
			}
			continue
		}
		var lu struct {
			Choices []struct {
				FinishReason string `json:"finish_reason"`
				Message      struct {
					Content string `json:"content"`
				} `json:"message"`
			} `json:"choices"`
		}
		if json.Unmarshal(recu, &lu) != nil || len(lu.Choices) == 0 {
			return nil, "réponse illisible"
		}
		if lu.Choices[0].FinishReason != "stop" {
			return nil, "réponse coupée"
		}
		var revue struct {
			Remarques []any `json:"remarques"`
		}
		if json.Unmarshal([]byte(lu.Choices[0].Message.Content), &revue) != nil || revue.Remarques == nil {
			return nil, "réponse illisible"
		}
		return revue.Remarques, ""
	}
	return nil, raison
}

// ---- Vérifier : une remarque se mérite ----

// verifier rend le numéro de ligne corrigé, ou le numéro annoncé et la raison d'écarter la remarque.
func verifier(r regles, brute any, visibles []ligne) (remarque, string) {
	champs, _ := brute.(objet)
	reel, _ := champs["ligne"].(float64)
	lue := remarque{Ligne: int(reel), Source: "modele"}
	if float64(lue.Ligne) != reel {
		lue.Ligne = 0
	}
	complet, citation := lue.Ligne != 0, ""
	for nom, place := range map[string]*string{"citation": &citation, "probleme": &lue.Probleme, "scenario": &lue.Scenario, "gravite": &lue.Gravite} {
		texte, ok := champs[nom].(string)
		*place, complet = texte, complet && ok
	}
	if !complet || !slices.Contains(gravites, lue.Gravite) {
		return lue, "mal formée"
	}
	if strings.TrimSpace(lue.Scenario) == "" { // « Ce serait mieux autrement » n'est pas un défaut.
		return lue, "sans scénario"
	}
	citation = strings.TrimSpace(citation)
	var places []int
	for _, v := range visibles {
		if citation != "" && strings.Contains(v.texte, citation) {
			places = append(places, v.numero)
		}
	}
	if !slices.Contains(places, lue.Ligne) { // Les modèles comptent mal, mais recopient bien : la citation corrige le numéro.
		if len(places) == 0 {
			return lue, "citation introuvable"
		}
		if len(places) > 1 {
			return lue, "citation ambiguë"
		}
		lue.Ligne = places[0]
	}
	if slices.Index(gravites, lue.Gravite) > slices.Index(gravites, r.GraviteMin) {
		return lue, "sous le seuil"
	}
	return lue, ""
}

func relire(r regles, texte string) (bilan, error) {
	b := bilan{Verdict: "rien", Remarques: []remarque{}, Ecartees: []ecart{}, NonRelus: []nonRelu{}}
	fichiers, err := lire(texte)
	if err != nil {
		return b, err
	}
	var gardees []remarque
	for _, f := range fichiers {
		if ignore(f.nom, r.Ignorer) {
			continue
		}
		var visibles []ligne
		change := false
		for i := range f.lignes {
			l, secret := &f.lignes[i], false
			l.texte, secret = masquer(l.texte)
			if secret && l.signe == '+' { // Une règle suffit : on ne demande pas à un modèle ce qu'un programme sait.
				gardees = append(gardees, remarque{f.nom, l.numero, "bloquant", "secret écrit dans le code", "quiconque lit le dépôt peut s'en servir", "regle"})
			}
			if l.signe != '-' {
				visibles = append(visibles, *l)
			}
			change = change || l.signe != ' '
		}
		if !change {
			continue
		}
		brutes, raison := demander(r, f.nom, f.lignes)
		if raison != "" {
			b.NonRelus = append(b.NonRelus, nonRelu{f.nom, raison})
			continue
		}
		for _, brute := range brutes {
			lue, raison := verifier(r, brute, visibles)
			lue.Fichier = f.nom
			if raison != "" {
				b.Ecartees = append(b.Ecartees, ecart{f.nom, lue.Ligne, raison})
			} else {
				gardees = append(gardees, lue)
			}
		}
	}
	slices.SortStableFunc(gardees, func(x, y remarque) int {
		return cmp.Or(cmp.Compare(slices.Index(gravites, x.Gravite), slices.Index(gravites, y.Gravite)), cmp.Compare(x.Fichier, y.Fichier), cmp.Compare(x.Ligne, y.Ligne))
	})
	type place struct {
		fichier string
		ligne   int
	}
	vues := map[place]bool{}
	for _, g := range gardees {
		p, raison := place{g.Fichier, g.Ligne}, ""
		if vues[p] {
			raison = "doublon"
		} else if len(b.Remarques) >= r.Maximum && g.Gravite != "bloquant" {
			raison = "au-delà du maximum"
		}
		vues[p] = true
		if raison != "" {
			b.Ecartees = append(b.Ecartees, ecart{g.Fichier, g.Ligne, raison})
		} else {
			b.Remarques = append(b.Remarques, g)
		}
	}
	switch {
	case slices.ContainsFunc(b.Remarques, func(g remarque) bool { return g.Gravite == "bloquant" }):
		b.Verdict = "bloquer"
	case len(b.NonRelus) > 0:
		b.Verdict = "incomplet"
	case len(b.Remarques) > 0:
		b.Verdict = "commenter"
	}
	b.Appels = appels
	return b, nil
}

func main() {
	var r regles
	brut, err := os.ReadFile(os.Getenv("REGLES"))
	if err == nil {
		err = json.Unmarshal(brut, &r)
	}
	texte, _ := io.ReadAll(os.Stdin)
	var b bilan
	if err == nil {
		b, err = relire(r, string(texte))
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	sortie := json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	sortie.Encode(b)
	if b.Verdict == "bloquer" || b.Verdict == "incomplet" {
		os.Exit(1)
	}
}
