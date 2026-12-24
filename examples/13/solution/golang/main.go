// Un agent borné, sans framework : une machine à états, un journal, et une fin que le programme vérifie.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"slices"
	"strings"
	"time"
)

const (
	repetitions = 3
	erreursMax  = 3
	refusMax    = 2
)

type objet = map[string]any

// regles : consignes et schémas, communs aux sept langages.
var regles struct {
	Consigne, Plan, Critique string
	Terminer                 json.RawMessage
	SchemaPlan               json.RawMessage `json:"schema_plan"`
	SchemaCritique           json.RawMessage `json:"schema_critique"`
}

var client = http.Client{Timeout: 2 * time.Minute}

// arret dit pourquoi la mission s'arrête : budget, boucle, echec ou erreur.
type arret struct{ etat, raison string }

func (a arret) Error() string { return a.raison }

type contrat struct {
	Type     string `json:"type"`
	Effet    bool   `json:"effet,omitempty"`
	Function struct {
		Name        string          `json:"name"`
		Description string          `json:"description"`
		Parameters  json.RawMessage `json:"parameters"`
	} `json:"function"`
}

type appel struct {
	ID       string                           `json:"id"`
	Function struct{ Name, Arguments string } `json:"function"`
}

type etape struct {
	Tour      int             `json:"tour"`
	Etat      string          `json:"etat"`
	Outil     string          `json:"outil,omitempty"`
	Arguments json.RawMessage `json:"arguments,omitempty"`
	Statut    string          `json:"statut,omitempty"`
	Raison    string          `json:"raison,omitempty"`
	Etapes    int             `json:"etapes,omitempty"`
}

type fin struct {
	Issue       string `json:"issue"`
	CompteRendu string `json:"compte_rendu"`
}

type mission struct {
	Tache       string
	Mode        string
	Budget      struct{ Tours, Jetons, Secondes int }
	debut       time.Time
	tours       int
	jetons      int
	plan        []string
	journal     []etape
	messages    []any
	contrats    []contrat
	effets      map[string]bool
	vus         map[string]int
	changements int             // Réparations réussies depuis le début.
	aVerifier   map[string]bool // Services touchés, pas encore relus en marche.
}

// encoder écrit du JSON sans remplacer < > et & par des codes, comme le font les autres langages.
func encoder(v any) []byte {
	var b bytes.Buffer
	e := json.NewEncoder(&b)
	e.SetEscapeHTML(false)
	_ = e.Encode(v)
	return bytes.TrimSpace(b.Bytes())
}

func envoyer(adresse string, corps []byte, recu any) error {
	methode := http.MethodPost
	if corps == nil {
		methode = http.MethodGet
	}
	requete, err := http.NewRequest(methode, adresse, bytes.NewReader(corps))
	if err != nil {
		return err
	}
	requete.Header.Set("Content-Type", "application/json")
	if cle := os.Getenv("LLM_API_KEY"); cle != "" && strings.HasPrefix(adresse, os.Getenv("LLM_BASE_URL")) {
		requete.Header.Set("Authorization", "Bearer "+cle)
	}
	reponse, err := client.Do(requete)
	if err != nil {
		return err
	}
	defer reponse.Body.Close()
	if reponse.StatusCode != http.StatusOK {
		return fmt.Errorf("HTTP %d", reponse.StatusCode)
	}
	return json.NewDecoder(reponse.Body).Decode(recu)
}

// ---- Le modèle, et le budget contrôlé avant chaque appel ----

func (m *mission) appeler(messages []any, options objet) (json.RawMessage, error) {
	switch {
	case m.tours >= m.Budget.Tours:
		return nil, arret{"budget", fmt.Sprintf("%d tours", m.tours)}
	case m.jetons >= m.Budget.Jetons:
		return nil, arret{"budget", fmt.Sprintf("%d jetons", m.jetons)}
	case time.Since(m.debut) >= time.Duration(m.Budget.Secondes)*time.Second:
		return nil, arret{"budget", "durée dépassée"}
	}
	m.tours++
	modele := os.Getenv("LLM_MODEL")
	if modele == "" {
		modele = "faux-llm-1"
	}
	corps := objet{"model": modele, "messages": messages, "temperature": 0, "max_tokens": 700}
	for nom, valeur := range options {
		corps[nom] = valeur
	}
	var recu struct {
		Usage struct {
			Total int `json:"total_tokens"`
		}
		Choices []struct {
			Raison  string `json:"finish_reason"`
			Message json.RawMessage
		}
	}
	if err := envoyer(os.Getenv("LLM_BASE_URL")+"/chat/completions", encoder(corps), &recu); err != nil {
		return nil, err
	}
	m.jetons += recu.Usage.Total
	if len(recu.Choices) == 0 {
		return nil, errors.New("réponse vide")
	}
	if r := recu.Choices[0].Raison; r != "stop" && r != "tool_calls" {
		return nil, arret{"erreur", "réponse incomplète (" + r + ")"}
	}
	return recu.Choices[0].Message, nil
}

func (m *mission) structurer(consigne, texte string, schema json.RawMessage, recu any) error {
	brut, err := m.appeler([]any{objet{"role": "system", "content": consigne}, objet{"role": "user", "content": texte}},
		objet{"response_format": objet{"type": "json_schema", "json_schema": objet{"name": "reponse", "strict": true, "schema": schema}}})
	if err != nil {
		return err
	}
	var message struct{ Content string }
	if err := json.Unmarshal(brut, &message); err != nil {
		return err
	}
	return json.Unmarshal([]byte(message.Content), recu)
}

// ---- Les états ----

func (m *mission) noter(e etape) {
	e.Tour = m.tours
	m.journal = append(m.journal, e)
}

func (m *mission) planifier() error {
	var outils, etapes strings.Builder
	for _, c := range m.contrats {
		fmt.Fprintf(&outils, "- %s : %s\n", c.Function.Name, c.Function.Description)
	}
	var recu struct{ Etapes []string }
	if err := m.structurer(regles.Plan, "Outils :\n"+outils.String()+"\nMission : "+m.Tache, regles.SchemaPlan, &recu); err != nil {
		return err
	}
	m.plan = recu.Etapes
	m.noter(etape{Etat: "planifier", Etapes: len(m.plan)})
	for i, e := range m.plan {
		fmt.Fprintf(&etapes, "\n%d. %s", i+1, e)
	}
	m.messages[1] = objet{"role": "user", "content": m.Tache + "\n\nPlan proposé, à adapter selon ce que tu constates :" + etapes.String()}
	return nil
}

func (m *mission) agir(a appel) (string, bool, error) {
	nom, texte := a.Function.Name, a.Function.Arguments
	arguments, contenu := json.RawMessage("{}"), json.RawMessage(`{"erreur": "les arguments ne sont pas du JSON", "conseil": "Envoyez un objet.", "invalide": true}`)
	connu := slices.ContainsFunc(m.contrats, func(c contrat) bool { return c.Function.Name == nom })
	if json.Valid([]byte(texte)) {
		arguments = json.RawMessage(texte)
	}
	if !connu {
		contenu = json.RawMessage(`{"erreur": "outil inconnu", "conseil": "Utilisez un outil de la liste."}`)
	} else if json.Valid([]byte(texte)) {
		if err := envoyer(os.Getenv("OUTILS_URL")+"/outils/"+nom, []byte(texte), &contenu); err != nil {
			return "", false, err
		}
	}
	var resultat struct {
		Erreur   string
		Resultat json.RawMessage
		Invalide bool
	}
	if err := json.Unmarshal(contenu, &resultat); err != nil {
		return "", false, err
	}
	statut, reussi := "erreur", resultat.Erreur == ""
	if reussi {
		statut = "ok"
	}
	m.noter(etape{Etat: "agir", Outil: nom, Arguments: arguments, Statut: statut})
	var cible struct{ Service string }
	var lu struct{ Etat string }
	_ = json.Unmarshal(arguments, &cible)      // Pas de service : la chaîne reste vide.
	_ = json.Unmarshal(resultat.Resultat, &lu) // Un résultat d'une autre forme n'a pas d'état.
	if m.effets[nom] {
		if !resultat.Invalide { // Un appel refusé n'a rien touché.
			m.aVerifier[cible.Service] = true
		}
		if reussi {
			m.changements++
		}
	} else if nom == "lire_etat" && lu.Etat == "en marche" {
		delete(m.aVerifier, cible.Service)
	}
	cle := nom + "\n" + texte + "\n" + string(contenu)
	if !m.effets[nom] { // Une lecture refaite après une réparation n'est pas une répétition : le monde a changé.
		cle += fmt.Sprint("\n", m.changements)
	}
	m.vus[cle]++
	if m.vus[cle] == repetitions {
		return "", false, arret{"boucle", fmt.Sprintf("%s répété %d fois, avec le même résultat", nom, repetitions)}
	}
	return string(contenu), reussi, nil
}

// verifier ne demande pas son avis au modèle, qui dit avoir fini : il relit le journal.
func (m *mission) verifier(f fin) string {
	if !slices.Contains([]string{"resolu", "impossible", "information"}, f.Issue) || f.CompteRendu == "" {
		return "issue ou compte_rendu manquant"
	}
	if f.Issue == "resolu" && len(m.aVerifier) > 0 {
		var noms []string
		for nom := range m.aVerifier {
			noms = append(noms, nom)
		}
		slices.Sort(noms)
		return "rien ne prouve que " + strings.Join(noms, ", ") + " fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »"
	}
	return ""
}

func (m *mission) critiquer(f fin) (string, error) {
	var texte strings.Builder
	fmt.Fprintf(&texte, "Demande : %s\n\nJournal :\n", m.Tache)
	for _, e := range m.journal {
		fmt.Fprintf(&texte, "%s\n", encoder(e))
	}
	fmt.Fprintf(&texte, "\nCompte rendu : %s", encoder(f))
	var avis struct {
		Accepte bool
		Manque  string
	}
	if err := m.structurer(regles.Critique, texte.String(), regles.SchemaCritique, &avis); err != nil {
		return "", err
	}
	if avis.Accepte {
		m.noter(etape{Etat: "critiquer", Statut: "accepte"})
		return "", nil
	}
	m.noter(etape{Etat: "critiquer", Statut: "refuse"})
	if avis.Manque == "" {
		avis.Manque = "travail refusé par la relecture"
	}
	return avis.Manque, nil
}

// ---- La boucle ----

func (m *mission) preparer() error {
	m.debut, m.vus, m.effets, m.aVerifier = time.Now(), map[string]int{}, map[string]bool{}, map[string]bool{}
	if err := envoyer(os.Getenv("OUTILS_URL")+"/outils", nil, &m.contrats); err != nil {
		return err
	}
	for i := range m.contrats {
		m.effets[m.contrats[i].Function.Name] = m.contrats[i].Effet
		m.contrats[i].Effet = false // omitempty : le champ disparaît de ce que lit le modèle.
	}
	m.messages = []any{objet{"role": "system", "content": regles.Consigne}, objet{"role": "user", "content": m.Tache}}
	return nil
}

func (m *mission) conduire() (fin, error) {
	var vide fin
	if err := m.preparer(); err != nil {
		return vide, err
	}
	if m.Mode == "plan" {
		if err := m.planifier(); err != nil {
			return vide, err
		}
	}
	refus, critiques, erreurs := 0, 0, 0
	refuser := func(raison string) error {
		m.noter(etape{Etat: "refuser", Raison: raison})
		if refus++; refus > refusMax {
			return arret{"echec", "fin refusée : " + raison}
		}
		return nil
	}
	outils := []any{}
	for _, c := range m.contrats {
		outils = append(outils, c)
	}
	outils = append(outils, regles.Terminer)
	for {
		brut, err := m.appeler(m.messages, objet{"tools": outils})
		if err != nil {
			return vide, err
		}
		var message struct {
			Appels []appel `json:"tool_calls"`
		}
		if err := json.Unmarshal(brut, &message); err != nil {
			return vide, err
		}
		m.messages = append(m.messages, brut) // Rendu tel quel, octet pour octet.
		if len(message.Appels) == 0 {         // Du texte sans outil : ce n'est pas une fin.
			if err := refuser("aucun outil appelé"); err != nil {
				return vide, err
			}
			m.messages = append(m.messages, objet{"role": "user", "content": "Continue avec un outil, ou appelle « terminer »."})
		}
		for _, a := range message.Appels {
			var contenu string
			if a.Function.Name != "terminer" {
				var reussi bool
				if contenu, reussi, err = m.agir(a); err != nil {
					return vide, err
				}
				if erreurs++; reussi {
					erreurs = 0
				}
				if erreurs == erreursMax {
					return vide, arret{"echec", fmt.Sprintf("%d erreurs d'outil de suite", erreursMax)}
				}
			} else {
				var f fin
				_ = json.Unmarshal([]byte(a.Function.Arguments), &f) // Illisible : f reste vide, donc refusée.
				manque := m.verifier(f)
				if manque == "" && m.Mode == "critique" && critiques == 0 {
					critiques++
					if manque, err = m.critiquer(f); err != nil {
						return vide, err
					}
				}
				if manque == "" {
					m.noter(etape{Etat: "terminer", Statut: f.Issue})
					return f, nil
				}
				if err := refuser(manque); err != nil {
					return vide, err
				}
				contenu = string(encoder(objet{"erreur": "mission non terminée", "conseil": manque}))
			}
			m.messages = append(m.messages, objet{"role": "tool", "tool_call_id": a.ID, "content": contenu})
		}
	}
}

func traiter(ligne []byte) objet {
	m := mission{Mode: "react", plan: []string{}, journal: []etape{}}
	m.Budget.Tours, m.Budget.Jetons, m.Budget.Secondes = 12, 40000, 120
	etat, texte := "erreur", ""
	if err := json.Unmarshal(ligne, &m); err != nil { // Les champs absents gardent leur valeur par défaut.
		return objet{"etat": etat, "reponse": err.Error(), "tours": 0, "jetons": 0, "plan": m.plan, "journal": m.journal}
	}
	f, err := m.conduire()
	var fini arret
	switch {
	case err == nil:
		etat, texte = f.Issue, f.CompteRendu
	case errors.As(err, &fini):
		etat, texte = fini.etat, fini.raison
	default:
		texte = err.Error()
	}
	return objet{"etat": etat, "reponse": texte, "tours": m.tours, "jetons": m.jetons, "plan": m.plan, "journal": m.journal}
}

func main() {
	contenu, err := os.ReadFile(os.Args[1])
	if err == nil {
		err = json.Unmarshal(contenu, &regles)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "erreur : règles illisibles")
		os.Exit(2)
	}
	entree := bufio.NewReader(os.Stdin)
	for {
		ligne, err := entree.ReadBytes('\n')
		if len(bytes.TrimSpace(ligne)) > 0 {
			fmt.Println(string(encoder(traiter(ligne))))
		}
		if errors.Is(err, io.EOF) {
			return
		}
	}
}
