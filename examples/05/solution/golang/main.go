// Banc de mesure d'un serveur de modèles : temps du premier jeton et débit.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/http"
	"os"
	"slices"
	"strings"
	"sync"
	"time"
)

type Demande struct {
	Modele      *string `json:"modele"`
	Prompt      *string `json:"prompt"`
	MaxJetons   int     `json:"max_jetons"`
	Passages    int     `json:"passages"`
	Chauffe     *int    `json:"chauffe"`
	Simultanees int     `json:"simultanees"`
	DelaiS      float64 `json:"delai_s"`
}

type Mesure struct {
	ttft, debit float64
	jetons      int
	echec       string
}

type Resume struct {
	Mediane float64 `json:"mediane"`
	Min     float64 `json:"min"`
	Max     float64 `json:"max"`
}

type bloc struct {
	Usage   *struct{ Completion_tokens int }
	Choices []struct {
		Delta struct{ Content, Reasoning_content, Reasoning string }
	}
}

func raison(err error) string {
	var reseau net.Error
	if errors.As(err, &reseau) && reseau.Timeout() {
		return "delai"
	}
	return "coupure"
}

func mesurer(client *http.Client, base string, d Demande) Mesure {
	corps, _ := json.Marshal(map[string]any{
		"model": *d.Modele, "max_tokens": d.MaxJetons, "temperature": 0, "stream": true,
		"stream_options": map[string]bool{"include_usage": true},
		"messages":       []map[string]string{{"role": "user", "content": *d.Prompt}},
	})
	debut := time.Now() // Contient une horloge monotone, utilisée par Sub.
	reponse, err := client.Post(base+"/chat/completions", "application/json", bytes.NewReader(corps))
	if err != nil {
		return Mesure{echec: raison(err)}
	}
	defer reponse.Body.Close()
	if reponse.StatusCode != http.StatusOK {
		return Mesure{echec: fmt.Sprintf("http_%d", reponse.StatusCode)}
	}
	var premier, dernier time.Time
	jetons, fini := 0, false
	lignes := bufio.NewScanner(reponse.Body)
	lignes.Buffer(nil, 4<<20) // La limite par défaut, 64 Kio, couperait un long bloc.
	for !fini && lignes.Scan() {
		donnee, ok := strings.CutPrefix(lignes.Text(), "data:")
		if !ok {
			continue
		}
		if donnee = strings.TrimSpace(donnee); donnee == "[DONE]" {
			fini = true
			continue
		}
		var b bloc
		if json.Unmarshal([]byte(donnee), &b) != nil {
			return Mesure{echec: "coupure"}
		}
		if b.Usage != nil {
			jetons = b.Usage.Completion_tokens
		}
		for _, choix := range b.Choices {
			if choix.Delta.Content+choix.Delta.Reasoning_content+choix.Delta.Reasoning != "" {
				dernier = time.Now()
				if premier.IsZero() {
					premier = dernier
				}
			}
		}
	}
	if !fini {
		return Mesure{echec: raison(lignes.Err())}
	}
	if premier.IsZero() || jetons == 0 {
		return Mesure{echec: "vide"}
	}
	m := Mesure{ttft: premier.Sub(debut).Seconds() * 1000, jetons: jetons}
	if ecriture := dernier.Sub(premier).Seconds(); jetons > 1 && ecriture > 0 {
		m.debit = float64(jetons-1) / ecriture
	}
	return m
}

func resumer(valeurs []float64) *Resume {
	if len(valeurs) == 0 {
		return nil
	}
	slices.Sort(valeurs)
	n := len(valeurs)
	return &Resume{(valeurs[(n-1)/2] + valeurs[n/2]) / 2, valeurs[0], valeurs[n-1]}
}

func main() {
	var d Demande
	err := json.NewDecoder(os.Stdin).Decode(&d)
	base := strings.TrimRight(os.Getenv("LLM_BASE_URL"), "/")
	if err != nil || base == "" || d.Modele == nil || d.Prompt == nil || d.Chauffe == nil || *d.Chauffe < 0 ||
		min(d.Passages, d.Simultanees, d.MaxJetons) < 1 {
		fmt.Fprintln(os.Stderr, "demande invalide :", err)
		os.Exit(2)
	}
	if d.DelaiS == 0 {
		d.DelaiS = 120
	}
	client := &http.Client{Timeout: time.Duration(d.DelaiS * float64(time.Second)),
		Transport: &http.Transport{DisableKeepAlives: true}} // Une connexion neuve par mesure, comme les autres langages.
	for range *d.Chauffe {
		mesurer(client, base, d)
	}
	mesures := make([]Mesure, d.Passages)
	places := make(chan struct{}, d.Simultanees) // Un canal borné sert de compteur de places.
	var attente sync.WaitGroup
	debut := time.Now()
	for i := range mesures {
		places <- struct{}{}
		attente.Go(func() {
			mesures[i] = mesurer(client, base, d)
			<-places
		})
	}
	attente.Wait()
	duree := time.Since(debut).Seconds()

	echecs, total := map[string]int{}, 0
	var ttft, debits []float64
	for _, m := range mesures {
		if m.echec != "" {
			echecs[m.echec]++
			continue
		}
		total += m.jetons
		ttft = append(ttft, m.ttft)
		if m.debit > 0 {
			debits = append(debits, m.debit)
		}
	}
	json.NewEncoder(os.Stdout).Encode(map[string]any{"reussies": len(ttft), "echecs": echecs,
		"ttft_ms": resumer(ttft), "debit": resumer(debits), "debit_total": float64(total) / duree})
	if len(ttft) == 0 {
		os.Exit(1)
	}
}
