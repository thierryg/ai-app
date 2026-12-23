// Client de discussion portable : flux, reprise prudente, sortie validée, deux formats d'API.
package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math/rand/v2"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"
)

const consigne = "Extrais l'incident décrit par le message. Champs : service, gravite (basse, moyenne ou haute), " +
	"hote et port. Mets null si le message ne donne pas l'information."

type objet = map[string]any

// Reponse : ce que le programme connaît d'une réponse, quel que soit le fournisseur.
type Reponse struct {
	texte          strings.Builder
	fin            string
	entree, sortie int
	terminee       bool
}

// Format cache les différences entre deux API derrière quatre opérations.
type Format interface {
	chemin() string
	entetes(cle string, h http.Header)
	corps(modele string, maximum int, question string, schema json.RawMessage) objet
	lire(donnees []byte, r *Reponse) (string, error)
}

// echec : « definitif » interdit de réessayer, « minimum » est l'attente demandée par le serveur.
type echec struct {
	message   string
	definitif bool
	minimum   time.Duration
}

func (e *echec) Error() string { return e.message }

type formatOpenai struct{}

func (formatOpenai) chemin() string { return "/chat/completions" }

func (formatOpenai) entetes(cle string, h http.Header) {
	if cle != "" {
		h.Set("Authorization", "Bearer "+cle)
	}
}

func (formatOpenai) corps(modele string, maximum int, question string, schema json.RawMessage) objet {
	messages := []objet{{"role": "user", "content": question}}
	corps := objet{"model": modele, "max_completion_tokens": maximum,
		"stream": true, "stream_options": objet{"include_usage": true}}
	if schema != nil {
		messages = append([]objet{{"role": "system", "content": consigne}}, messages...)
		corps["response_format"] = objet{"type": "json_schema",
			"json_schema": objet{"name": "sortie", "strict": true, "schema": schema}}
	}
	if effort := os.Getenv("LLM_REASONING_EFFORT"); effort != "" {
		corps["reasoning_effort"] = effort
	}
	corps["messages"] = messages
	return corps
}

func (formatOpenai) lire(donnees []byte, r *Reponse) (string, error) {
	if string(donnees) == "[DONE]" {
		r.terminee = true
		return "", nil
	}
	var bloc struct {
		Error   json.RawMessage
		Usage   *struct{ Prompt_tokens, Completion_tokens int }
		Choices []struct {
			Delta         struct{ Content, Refusal string } // null laisse la chaîne vide.
			Finish_reason string
		}
	}
	if err := json.Unmarshal(donnees, &bloc); err != nil {
		return "", err
	}
	if len(bloc.Error) > 0 && string(bloc.Error) != "null" {
		return "", errors.New("erreur signalée dans le flux")
	}
	if bloc.Usage != nil {
		r.entree, r.sortie = bloc.Usage.Prompt_tokens, bloc.Usage.Completion_tokens
	}
	if len(bloc.Choices) == 0 { // Bloc de consommation.
		return "", nil
	}
	choix := bloc.Choices[0]
	if choix.Finish_reason != "" && r.fin != "refus" {
		r.fin = traduire(choix.Finish_reason, map[string]string{
			"stop": "complet", "length": "longueur", "content_filter": "refus"})
	}
	if choix.Delta.Refusal != "" {
		r.fin = "refus"
	}
	return choix.Delta.Content, nil
}

type formatAnthropic struct{}

func (formatAnthropic) chemin() string { return "/messages" }

func (formatAnthropic) entetes(cle string, h http.Header) {
	h.Set("anthropic-version", "2026-10-21")
	if cle != "" {
		h.Set("x-api-key", cle)
	}
}

func (formatAnthropic) corps(modele string, maximum int, question string, schema json.RawMessage) objet {
	corps := objet{"model": modele, "max_tokens": maximum, "stream": true,
		"messages": []objet{{"role": "user", "content": question}}}
	if schema != nil {
		corps["system"] = consigne
		corps["output_config"] = objet{"format": objet{"type": "json_schema", "schema": schema}}
	}
	return corps
}

func (formatAnthropic) lire(donnees []byte, r *Reponse) (string, error) {
	type usage struct {
		Input_tokens, Cache_read_input_tokens, Cache_creation_input_tokens, Output_tokens int
	}
	var bloc struct {
		Type    string
		Message struct{ Usage usage }
		Delta   struct{ Text, Stop_reason string }
		Usage   usage
	}
	if err := json.Unmarshal(donnees, &bloc); err != nil {
		return "", err
	}
	switch bloc.Type {
	case "error":
		return "", errors.New("erreur signalée dans le flux")
	case "message_start": // Les jetons relus dans le cache sont comptés à part.
		u := bloc.Message.Usage
		r.entree = u.Input_tokens + u.Cache_read_input_tokens + u.Cache_creation_input_tokens
	case "content_block_delta":
		return bloc.Delta.Text, nil
	case "message_delta":
		r.sortie = bloc.Usage.Output_tokens
		r.fin = traduire(bloc.Delta.Stop_reason, map[string]string{"end_turn": "complet",
			"stop_sequence": "complet", "max_tokens": "longueur", "refusal": "refus"})
	case "message_stop":
		r.terminee = true
	}
	return "", nil // « ping » et les types inconnus sont ignorés.
}

func traduire(raison string, fins map[string]string) string {
	if fin, connue := fins[raison]; connue {
		return fin
	}
	return "inconnue"
}

// evenements appelle « traiter » pour chaque événement SSE complet, jusqu'à la fin du flux ou une erreur.
func evenements(flux io.Reader, traiter func([]byte) error) error {
	lecteur := bufio.NewReader(flux) // Pas de Scanner : il refuse les lignes de plus de 64 Kio.
	var donnees [][]byte
	for {
		ligne, err := lecteur.ReadBytes('\n')
		if err != nil {
			return err // Un événement sans ligne vide finale est jeté.
		}
		ligne = bytes.TrimRight(ligne, "\r\n")
		if reste, oui := bytes.CutPrefix(ligne, []byte("data:")); oui {
			donnees = append(donnees, bytes.TrimPrefix(reste, []byte(" ")))
		} else if len(ligne) == 0 && donnees != nil {
			if err := traiter(bytes.Join(donnees, []byte("\n"))); err != nil {
				return err
			}
			donnees = nil
		}
	}
}

var errFini = errors.New("fini")

// essayer lance un seul appel et remplit « r » au fil du flux.
func essayer(f Format, base, cle string, corps []byte, delai time.Duration, afficher bool, r *Reponse) error {
	contexte, annuler := context.WithTimeout(context.Background(), delai)
	defer annuler() // Ferme aussi la connexion : le serveur cesse de générer.
	requete, err := http.NewRequestWithContext(contexte, "POST", base+f.chemin(), bytes.NewReader(corps))
	if err != nil {
		return &echec{message: "adresse invalide", definitif: true}
	}
	requete.Header.Set("Content-Type", "application/json")
	f.entetes(cle, requete.Header)
	recue, err := http.DefaultClient.Do(requete)
	if err != nil {
		return &echec{message: "serveur injoignable ou trop lent"}
	}
	defer recue.Body.Close()
	if code := recue.StatusCode; code != 200 {
		secondes, _ := strconv.ParseUint(recue.Header.Get("Retry-After"), 10, 16)
		return &echec{message: fmt.Sprint("HTTP ", code), minimum: time.Duration(secondes) * time.Second,
			definitif: recue.Header.Get("x-should-retry") == "false" || code != 429 && code < 500}
	}
	err = evenements(recue.Body, func(donnees []byte) error {
		morceau, err := f.lire(donnees, r)
		r.texte.WriteString(morceau)
		if afficher {
			fmt.Print(morceau) // os.Stdout n'a pas de tampon : l'affichage est immédiat.
		}
		if err == nil && r.terminee {
			return errFini
		}
		return err
	})
	if err != errFini {
		return &echec{message: fmt.Sprintf("flux interrompu (%v)", err)}
	}
	return nil
}

type incident struct {
	Service string  `json:"service"`
	Gravite string  `json:"gravite"`
	Hote    *string `json:"hote"` // Un pointeur nul représente null.
	Port    *int    `json:"port"`
}

// valider transforme le texte en incident. Le schéma du serveur ne suffit pas.
func valider(texte string) (*incident, error) {
	var champs map[string]json.RawMessage // Go ne distingue pas un champ absent d'un null : on compte d'abord.
	if err := json.Unmarshal([]byte(texte), &champs); err != nil {
		return nil, err
	}
	for _, nom := range []string{"service", "gravite", "hote", "port"} {
		if _, present := champs[nom]; !present || len(champs) != 4 {
			return nil, errors.New("les quatre champs attendus, et eux seuls, doivent être présents")
		}
	}
	var i incident
	if err := json.Unmarshal([]byte(texte), &i); err != nil {
		return nil, err
	}
	switch {
	case strings.TrimSpace(i.Service) == "":
		return nil, errors.New("service : texte non vide attendu")
	case i.Gravite != "basse" && i.Gravite != "moyenne" && i.Gravite != "haute":
		return nil, errors.New("gravite : valeur inconnue")
	case i.Port != nil && (*i.Port < 1 || *i.Port > 65535):
		return nil, errors.New("port : entier de 1 à 65535 ou null attendu")
	}
	return &i, nil
}

func reglage(nom string, defaut int) int {
	if n, err := strconv.Atoi(os.Getenv(nom)); err == nil {
		return n
	}
	return defaut
}

func signaler(code int, message string, valeurs ...any) int {
	fmt.Fprintf(os.Stderr, message+"\n", valeurs...)
	return code
}

func principal() int {
	formats := map[string]Format{"": formatOpenai{}, "openai": formatOpenai{}, "anthropic": formatAnthropic{}}
	f, base := formats[os.Getenv("LLM_API")], os.Getenv("LLM_BASE_URL")
	extraire := len(os.Args) == 3 && os.Args[1] == "extraire"
	if !extraire && !(len(os.Args) == 2 && os.Args[1] == "discuter") || f == nil || base == "" {
		return signaler(2, "erreur : usage : LLM_BASE_URL=… client discuter | extraire schema.json")
	}
	var schema json.RawMessage
	if extraire {
		var err error
		if schema, err = os.ReadFile(os.Args[2]); err != nil || !json.Valid(schema) {
			return signaler(2, "erreur : schéma illisible")
		}
	}
	question, _ := io.ReadAll(os.Stdin)
	modele := os.Getenv("LLM_MODEL")
	if modele == "" {
		modele = "faux-llm-1"
	}
	corps, _ := json.Marshal(f.corps(modele, reglage("LLM_MAX_JETONS", 4096), strings.TrimSpace(string(question)), schema))
	essais, attente := reglage("ESSAIS", 3), time.Duration(reglage("ATTENTE_MS", 500))*time.Millisecond
	delai := time.Duration(reglage("DELAI_S", 120)) * time.Second
	var r *Reponse
	for essai := 1; ; essai++ {
		r = &Reponse{fin: "inconnue"}
		err := essayer(f, base, os.Getenv("LLM_API_KEY"), corps, delai, !extraire, r)
		if err == nil {
			break
		}
		if r.texte.Len() > 0 && !extraire { // Un texte déjà lu par quelqu'un ne se rejoue pas.
			return signaler(3, "\nerreur : réponse interrompue, %v", err)
		}
		e := err.(*echec)
		if e.definitif || essai >= essais {
			return signaler(1, "erreur : %v", err)
		}
		dispersee := time.Duration(float64(attente<<(essai-1)) * (0.5 + rand.Float64()/2))
		time.Sleep(max(e.minimum, dispersee))
	}
	signaler(0, "fin=%s entree=%d sortie=%d", r.fin, r.entree, r.sortie)
	if !extraire {
		fmt.Println()
		if r.fin == "refus" {
			return 4
		}
		return 0
	}
	if r.fin != "complet" {
		return signaler(4, "erreur : réponse incomplète ou refusée")
	}
	i, err := valider(r.texte.String())
	if err != nil {
		return signaler(4, "erreur : sortie invalide, %v", err)
	}
	ligne, _ := json.Marshal(i)
	fmt.Println(string(ligne))
	return 0
}

func main() { os.Exit(principal()) }
