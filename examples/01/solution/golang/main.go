// Pose une question à un modèle par l'API « Chat Completions » et affiche la réponse.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"time"
)

// Un code de sortie par famille d'erreur.
const (
	codeUsage   = 2
	codeReseau  = 3
	codeHTTP    = 4
	codeReponse = 5
)

type echec struct {
	code    int
	message string
}

func (e *echec) Error() string { return e.message }

type message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
}

type requete struct {
	Model    string    `json:"model"`
	Messages []message `json:"messages"`
	Effort   string    `json:"reasoning_effort,omitempty"`
}

// Les pointeurs distinguent un champ absent d'une valeur vide.
type reponse struct {
	Choices []struct {
		Message struct {
			Content *string `json:"content"`
		} `json:"message"`
	} `json:"choices"`
	Usage *struct {
		PromptTokens     int `json:"prompt_tokens"`
		CompletionTokens int `json:"completion_tokens"`
	} `json:"usage"`
}

func demander(ctx context.Context, base, modele, cle, question string) (*reponse, error) {
	corps, err := json.Marshal(requete{modele, []message{{"user", question}}, os.Getenv("LLM_REASONING_EFFORT")})
	if err != nil {
		return nil, err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, base+"/chat/completions", bytes.NewReader(corps))
	if err != nil {
		return nil, &echec{codeReseau, "adresse invalide : " + err.Error()}
	}
	req.Header.Set("Content-Type", "application/json")
	if cle != "" {
		req.Header.Set("Authorization", "Bearer "+cle)
	}
	rep, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, &echec{codeReseau, "serveur injoignable : " + err.Error()}
	}
	defer rep.Body.Close()
	if rep.StatusCode != http.StatusOK {
		return nil, &echec{codeHTTP, fmt.Sprintf("le serveur a répondu HTTP %d", rep.StatusCode)}
	}
	contenu, err := io.ReadAll(rep.Body)
	if err != nil {
		return nil, &echec{codeReseau, "lecture interrompue : " + err.Error()}
	}
	var r reponse
	if json.Unmarshal(contenu, &r) != nil || len(r.Choices) == 0 || r.Choices[0].Message.Content == nil || r.Usage == nil {
		return nil, &echec{codeReponse, "réponse inattendue du serveur"}
	}
	return &r, nil
}

func principal() error {
	base := os.Getenv("LLM_BASE_URL")
	if len(os.Args) != 2 || base == "" {
		return &echec{codeUsage, `usage : LLM_BASE_URL=http://hôte/v1 client "question"`}
	}
	modele := os.Getenv("LLM_MODEL")
	if modele == "" {
		modele = "faux-llm-1"
	}
	// Le contexte borne toute l'opération, lecture du corps comprise.
	ctx, annuler := context.WithTimeout(context.Background(), 30*time.Second)
	defer annuler()
	r, err := demander(ctx, base, modele, os.Getenv("LLM_API_KEY"), os.Args[1])
	if err != nil {
		return err
	}
	fmt.Println(*r.Choices[0].Message.Content)
	fmt.Fprintf(os.Stderr, "jetons : %d en entrée, %d en sortie\n", r.Usage.PromptTokens, r.Usage.CompletionTokens)
	return nil
}

func main() {
	if err := principal(); err != nil {
		fmt.Fprintln(os.Stderr, "erreur :", err)
		var e *echec
		if errors.As(err, &e) {
			os.Exit(e.code)
		}
		os.Exit(1)
	}
}
