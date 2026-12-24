package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"time"

	"go.temporal.io/sdk/temporal"
)

// Les activités : tout ce qui touche au monde extérieur. Elles peuvent échouer, attendre, et être relancées.

func reglage(nom, defaut string) string {
	if v := os.Getenv(nom); v != "" {
		return v
	}
	return defaut
}

var (
	agence    = reglage("AGENCE", "http://127.0.0.1:8131")
	urlModele = reglage("MODELE_URL", agence+"/v1")
	nomModele = reglage("MODELE", "factice")
	client60  = &http.Client{Timeout: 60 * time.Second}
)

const consigne = `Tu prépares un déplacement professionnel. Appelle chercher_trains, puis chercher_hotels, pour la ville demandée.
Réponds ensuite avec un seul objet JSON, sans autre texte : {"train": "référence", "hotel": "référence", "nuits": nombre}`

func outil(nom, aide string) map[string]any {
	return map[string]any{"type": "function", "function": map[string]any{"name": nom, "description": aide,
		"parameters": map[string]any{"type": "object", "required": []string{"ville"},
			"properties": map[string]any{"ville": map[string]any{"type": "string"}}}}}
}

func appeler(ctx context.Context, methode, adresse string, corps any, cle string, reponse any) error {
	donnees, err := json.Marshal(corps)
	if err != nil {
		return err
	}
	requete, err := http.NewRequestWithContext(ctx, methode, adresse, bytes.NewReader(donnees))
	if err != nil {
		return err
	}
	requete.Header.Set("Content-Type", "application/json")
	if cle != "" {
		requete.Header.Set("Idempotency-Key", cle)
	}
	retour, err := client60.Do(requete)
	if err != nil {
		return err // Connexion coupée ou délai : on ne sait pas si l'action a eu lieu. Temporal réessaiera, avec la même clé.
	}
	defer retour.Body.Close()
	if retour.StatusCode >= 400 {
		// 429 et 5xx passeront peut-être. Le reste donnera toujours la même réponse : inutile de réessayer.
		message := fmt.Sprintf("code %d", retour.StatusCode)
		if retour.StatusCode < 500 && retour.StatusCode != 429 {
			return temporal.NewNonRetryableApplicationError(message, "Refus", nil)
		}
		return temporal.NewApplicationError(message, "Passager")
	}
	lu, err := io.ReadAll(retour.Body)
	if err != nil {
		return err
	}
	return json.Unmarshal(lu, reponse)
}

type Message struct {
	Role       string  `json:"role"`
	Content    *string `json:"content"`
	ToolCallID string  `json:"tool_call_id,omitempty"`
	ToolCalls  []Appel `json:"tool_calls,omitempty"`
}

type Appel struct {
	ID       string `json:"id"`
	Type     string `json:"type"`
	Function struct {
		Name      string `json:"name"`
		Arguments string `json:"arguments"`
	} `json:"function"`
}

type Offre struct {
	Ref  string `json:"ref"`
	Prix int    `json:"prix"`
}

func DemanderModele(ctx context.Context, messages []Message) (Message, error) {
	c := consigne
	var r struct {
		Choices []struct {
			Message Message `json:"message"`
		} `json:"choices"`
	}
	err := appeler(ctx, "POST", urlModele+"/chat/completions", map[string]any{"model": nomModele, "temperature": 0,
		"messages": append([]Message{{Role: "system", Content: &c}}, messages...),
		"tools":    []any{outil("chercher_trains", "Trains vers une ville"), outil("chercher_hotels", "Hôtels d'une ville")}}, "", &r)
	if err != nil {
		return Message{}, err
	}
	if len(r.Choices) == 0 {
		return Message{}, temporal.NewApplicationError("réponse vide", "Passager")
	}
	return r.Choices[0].Message, nil
}

func Chercher(ctx context.Context, quoi, ville string) ([]Offre, error) {
	offres := []Offre{}
	return offres, appeler(ctx, "GET", agence+"/catalogue/"+quoi+"/"+url.PathEscape(ville), nil, "", &offres)
}

func Faire(ctx context.Context, action, cle string, corps map[string]any) (map[string]any, error) {
	r := map[string]any{}
	return r, appeler(ctx, "POST", agence+"/"+action, corps, cle, &r)
}

func Annuler(ctx context.Context, action, cle string) (map[string]any, error) {
	r := map[string]any{}
	return r, appeler(ctx, "DELETE", agence+"/"+action+"/"+cle, nil, "", &r)
}
