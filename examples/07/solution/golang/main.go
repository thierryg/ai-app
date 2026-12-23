// Banc d'essai de prompts : évaluer une version sur des cas, comparer deux versions, décider.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

type message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type exemple struct {
	ID      string `json:"id"`
	Entree  string `json:"entree"`
	Attendu string `json:"attendu"`
}

type ligne struct {
	ID      string  `json:"id"`
	Attendu string  `json:"attendu"`
	Obtenu  *string `json:"obtenu"` // Un pointeur : seul moyen d'écrire null en JSON.
	Juste   bool    `json:"juste"`
}

type rapport struct {
	Version    string  `json:"version"`
	Reussis    int     `json:"reussis"`
	Total      int     `json:"total"`
	HorsFormat int     `json:"hors_format"`
	Jetons     int     `json:"jetons"`
	Cas        []ligne `json:"cas"`
}

type comparaison struct {
	Gagnes   []string `json:"gagnes"`
	Perdus   []string `json:"perdus"`
	P        float64  `json:"p"`
	Decision string   `json:"decision"`
}

type prompt struct {
	consigne, empreinte string
	etiquettes          []string
	exemples            []exemple
}

// errUsage : la demande est incorrecte, rien ne doit partir vers le modèle.
var errUsage = errors.New("demande incorrecte")

var (
	variable    = regexp.MustCompile(`\{\{(\w+)\}\}`)
	balise      = regexp.MustCompile(`(?i)<(/?message>)`)
	sansAccents = strings.NewReplacer("é", "e", "è", "e", "ê", "e", "à", "a", "ù", "u", "û", "u", "ô", "o", "î", "i", "ç", "c")
)

func ou(nom, defaut string) string {
	if v := os.Getenv(nom); v != "" {
		return v
	}
	return defaut
}

func entier(nom string, defaut int) int {
	if v, err := strconv.Atoi(os.Getenv(nom)); err == nil {
		return v
	}
	return defaut
}

func lireJSONL(chemin string) ([]exemple, error) {
	octets, err := os.ReadFile(chemin)
	if err != nil {
		return nil, fmt.Errorf("%w : %v", errUsage, err)
	}
	var cas []exemple
	for l := range bytes.Lines(octets) {
		if len(bytes.TrimSpace(l)) == 0 {
			continue
		}
		var e exemple
		if err := json.Unmarshal(l, &e); err != nil {
			return nil, fmt.Errorf("%w : %s, %v", errUsage, chemin, err)
		}
		cas = append(cas, e)
	}
	return cas, nil
}

func charger(dossier string) (*prompt, error) {
	hache, contenus := sha256.New(), map[string]string{}
	for _, nom := range []string{"consigne.md", "exemples.jsonl", "etiquettes.txt"} {
		octets, err := os.ReadFile(filepath.Join(dossier, nom))
		if errors.Is(err, os.ErrNotExist) && nom == "exemples.jsonl" {
			continue
		} else if err != nil {
			return nil, fmt.Errorf("%w : %v", errUsage, err)
		}
		fmt.Fprintf(hache, "%s\n%d\n", nom, len(octets))
		hache.Write(octets)
		contenus[nom] = string(octets)
	}
	p := &prompt{etiquettes: strings.Fields(contenus["etiquettes.txt"]), empreinte: hex.EncodeToString(hache.Sum(nil))[:12]}
	if _, present := contenus["exemples.jsonl"]; present {
		var err error
		if p.exemples, err = lireJSONL(filepath.Join(dossier, "exemples.jsonl")); err != nil {
			return nil, err
		}
	}
	var inconnue string
	p.consigne = strings.TrimSpace(variable.ReplaceAllStringFunc(contenus["consigne.md"], func(trouve string) string {
		if trouve != "{{etiquettes}}" {
			inconnue = trouve
		}
		return strings.Join(p.etiquettes, ", ")
	}))
	if inconnue != "" {
		return nil, fmt.Errorf("%w : variable inconnue dans la consigne, %s", errUsage, inconnue)
	}
	return p, nil
}

// encadrer entoure les données de balises qu'elles ne peuvent pas refermer elles-mêmes.
func encadrer(donnees string) string {
	return "<message>\n" + balise.ReplaceAllString(donnees, "&lt;$1") + "\n</message>"
}

func (p *prompt) messages(entree string) []message {
	liste := []message{{"system", p.consigne}}
	for _, e := range p.exemples {
		liste = append(liste, message{"user", encadrer(e.Entree)}, message{"assistant", e.Attendu})
	}
	return append(liste, message{"user", encadrer(entree)})
}

// interpreter ramène la réponse à une étiquette connue, ou nil.
func (p *prompt) interpreter(texte string) *string {
	mot := sansAccents.Replace(strings.ToLower(strings.Trim(texte, ".*\"'`«» \t\r\n")))
	if slices.Contains(p.etiquettes, mot) {
		return &mot
	}
	return nil
}

var client = &http.Client{Timeout: 60 * time.Second}

// appeler renvoie le texte et les jetons. Il réessaie les pannes passagères.
func appeler(messages []message) (string, int, error) {
	corps, err := json.Marshal(map[string]any{"model": ou("LLM_MODEL", "faux-llm-1"), "messages": messages,
		"temperature": 0, "max_completion_tokens": 16})
	if err != nil {
		return "", 0, err
	}
	essais, attente := entier("ESSAIS", 3), time.Duration(entier("ATTENTE_MS", 500))*time.Millisecond
	for essai := 1; ; essai++ {
		texte, jetons, passagere, err := essayer(corps)
		if err == nil || !passagere || essai == essais {
			return texte, jetons, err
		}
		time.Sleep(attente << (essai - 1))
	}
}

func essayer(corps []byte) (texte string, jetons int, passagere bool, err error) {
	requete, err := http.NewRequest(http.MethodPost, os.Getenv("LLM_BASE_URL")+"/chat/completions", bytes.NewReader(corps))
	if err != nil {
		return "", 0, false, err
	}
	requete.Header.Set("Content-Type", "application/json")
	if cle := os.Getenv("LLM_API_KEY"); cle != "" {
		requete.Header.Set("Authorization", "Bearer "+cle)
	}
	reponse, err := client.Do(requete)
	if err != nil {
		return "", 0, true, err
	}
	defer reponse.Body.Close()
	octets, err := io.ReadAll(reponse.Body)
	if err != nil {
		return "", 0, true, err
	}
	if code := reponse.StatusCode; code != http.StatusOK {
		return "", 0, code == http.StatusTooManyRequests || code >= 500, fmt.Errorf("HTTP %d", code)
	}
	var recu struct {
		Choices []struct{ Message message }
		Usage   struct {
			Total int `json:"total_tokens"`
		}
	}
	if err := json.Unmarshal(octets, &recu); err != nil {
		return "", 0, false, err
	}
	if len(recu.Choices) == 0 {
		return "", 0, false, errors.New("réponse sans choix")
	}
	return recu.Choices[0].Message.Content, recu.Usage.Total, false, nil
}

func evaluer(p *prompt, cas []exemple) (*rapport, error) {
	r := &rapport{Version: p.empreinte, Total: len(cas), Cas: make([]ligne, len(cas))}
	jetons, erreurs := make([]int, len(cas)), make([]error, len(cas))
	places := make(chan struct{}, entier("PARALLELE", 4)) // Un canal borné limite les demandes simultanées.
	var groupe sync.WaitGroup
	for i, c := range cas {
		places <- struct{}{}
		groupe.Go(func() {
			defer func() { <-places }()
			var texte string
			texte, jetons[i], erreurs[i] = appeler(p.messages(c.Entree)) // Chaque goroutine a sa case : pas de verrou.
			obtenu := p.interpreter(texte)
			r.Cas[i] = ligne{c.ID, c.Attendu, obtenu, obtenu != nil && *obtenu == c.Attendu}
		})
	}
	groupe.Wait()
	if err := errors.Join(erreurs...); err != nil {
		return nil, fmt.Errorf("évaluation incomplète, %w", err)
	}
	for i, l := range r.Cas {
		r.Jetons += jetons[i]
		if l.Juste {
			r.Reussis++
		}
		if l.Obtenu == nil {
			r.HorsFormat++
		}
	}
	return r, nil
}

// probabilite : test des signes. Les logarithmes évitent le dépassement de C(n, k) quand n est grand.
func probabilite(gagnes, perdus int) float64 {
	n := float64(gagnes + perdus)
	terme, total := -n*math.Ln2, 0.0
	for k := 0.0; k <= float64(min(gagnes, perdus)); k++ {
		total += math.Exp(terme)
		terme += math.Log(n-k) - math.Log(k+1)
	}
	return min(1, 2*total)
}

func lireRapport(chemin string) (map[string]ligne, error) {
	octets, err := os.ReadFile(chemin)
	if err != nil {
		return nil, fmt.Errorf("%w : %v", errUsage, err)
	}
	var r rapport
	if err := json.Unmarshal(octets, &r); err != nil {
		return nil, fmt.Errorf("%w : %v", errUsage, err)
	}
	cas := make(map[string]ligne, len(r.Cas))
	for _, l := range r.Cas {
		cas[l.ID] = l
	}
	return cas, nil
}

func comparer(avant, apres map[string]ligne, seuil float64) (*comparaison, error) {
	c := &comparaison{Gagnes: []string{}, Perdus: []string{}, Decision: "indecis"}
	if len(avant) == 0 || len(avant) != len(apres) {
		return nil, fmt.Errorf("%w : les deux rapports ne portent pas sur les mêmes cas", errUsage)
	}
	for id, a := range avant {
		b, present := apres[id]
		if !present || a.Attendu != b.Attendu {
			return nil, fmt.Errorf("%w : les deux rapports ne portent pas sur les mêmes cas", errUsage)
		}
		if b.Juste && !a.Juste {
			c.Gagnes = append(c.Gagnes, id)
		} else if a.Juste && !b.Juste {
			c.Perdus = append(c.Perdus, id)
		}
	}
	slices.Sort(c.Gagnes) // L'ordre de parcours d'une map change à chaque exécution.
	slices.Sort(c.Perdus)
	p := probabilite(len(c.Gagnes), len(c.Perdus))
	c.P = math.RoundToEven(p*1e4) / 1e4
	if len(c.Perdus) > len(c.Gagnes) {
		c.Decision = "refuser"
	} else if len(c.Gagnes) > len(c.Perdus) && p <= seuil {
		c.Decision = "accepter"
	}
	return c, nil
}

func principal(arguments []string) (int, error) {
	if len(arguments) != 3 || arguments[0] == "evaluer" && os.Getenv("LLM_BASE_URL") == "" {
		return 2, fmt.Errorf("%w, usage : LLM_BASE_URL=… banc evaluer DOSSIER cas.jsonl | banc comparer a.json b.json", errUsage)
	}
	sortie := json.NewEncoder(os.Stdout)
	switch arguments[0] {
	case "evaluer":
		p, err := charger(arguments[1])
		if err != nil {
			return 2, err
		}
		cas, err := lireJSONL(arguments[2])
		if err != nil {
			return 2, err
		}
		r, err := evaluer(p, cas)
		if err != nil {
			return 1, err
		}
		return 0, sortie.Encode(r)
	case "comparer":
		avant, err := lireRapport(arguments[1])
		if err != nil {
			return 2, err
		}
		apres, err := lireRapport(arguments[2])
		if err != nil {
			return 2, err
		}
		seuil, err := strconv.ParseFloat(ou("SEUIL", "0.05"), 64)
		if err != nil {
			return 2, err
		}
		c, err := comparer(avant, apres, seuil)
		if err != nil {
			return 2, err
		}
		return map[string]int{"accepter": 0, "refuser": 3, "indecis": 4}[c.Decision], sortie.Encode(c)
	}
	return 2, errUsage
}

func main() {
	code, err := principal(os.Args[1:])
	if err != nil {
		fmt.Fprintln(os.Stderr, "erreur :", err)
		code = max(code, 1)
	}
	os.Exit(code)
}
