// Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"math/rand/v2"
	"net/http"
	"os"
	"strconv"
	"sync"
	"sync/atomic"
	"time"
)

const attenteMaximale = 5 * time.Second

// Disjoncteur fermé : tout passe. Ouvert : rien ne passe. Après le repos, un seul essai décide.
type Disjoncteur struct {
	mu            sync.Mutex
	seuil, echecs int
	repos         time.Duration
	ouvert, essai bool
	depuis        time.Time
}

func (d *Disjoncteur) Autoriser() bool {
	d.mu.Lock()
	defer d.mu.Unlock()
	if !d.ouvert {
		return true
	}
	if d.essai || time.Since(d.depuis) < d.repos {
		return false
	}
	d.essai = true
	return true
}

func (d *Disjoncteur) Signaler(succes bool) {
	d.mu.Lock()
	defer d.mu.Unlock()
	if succes {
		d.echecs, d.ouvert = 0, false
	} else {
		d.echecs++
		if d.essai || (!d.ouvert && d.echecs >= d.seuil) {
			d.ouvert, d.depuis = true, time.Now()
		}
	}
	d.essai = false
}

type Client struct {
	base, cle, modele string
	delai, attente    time.Duration
	essais            int
	disjoncteur       *Disjoncteur
	tentatives        atomic.Int64
}

// appeler fait un seul essai. Le code 0 signifie que le serveur n'a pas répondu.
func (c *Client) appeler(question string) (int, time.Duration) {
	corps, _ := json.Marshal(map[string]any{
		"model":    c.modele,
		"messages": []map[string]string{{"role": "user", "content": question}},
	})
	ctx, annuler := context.WithTimeout(context.Background(), c.delai)
	defer annuler()
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.base+"/chat/completions", bytes.NewReader(corps))
	if err != nil {
		return 0, 0
	}
	req.Header.Set("Content-Type", "application/json")
	if c.cle != "" {
		req.Header.Set("Authorization", "Bearer "+c.cle)
	}
	rep, err := http.DefaultClient.Do(req)
	if err != nil {
		return 0, 0
	}
	defer rep.Body.Close()
	// Lire le corps jusqu'au bout permet de réutiliser la connexion.
	if _, err := io.Copy(io.Discard, rep.Body); err != nil {
		return 0, 0
	}
	secondes, _ := strconv.Atoi(rep.Header.Get("Retry-After"))
	return rep.StatusCode, time.Duration(max(secondes, 0)) * time.Second
}

func passagere(code int) bool { return code == 0 || code == http.StatusTooManyRequests || code >= 500 }

type resultat int

const (
	reussie resultat = iota
	echouee
	refusee
)

func (c *Client) Demander(question string) resultat {
	for essai := 1; ; essai++ {
		if !c.disjoncteur.Autoriser() {
			return refusee
		}
		c.tentatives.Add(1)
		code, minimum := c.appeler(question)
		c.disjoncteur.Signaler(!passagere(code))
		if code == http.StatusOK {
			return reussie
		}
		if !passagere(code) || essai >= c.essais {
			return echouee
		}
		plein := min(c.attente<<(essai-1), attenteMaximale)
		time.Sleep(max(minimum, time.Duration(float64(plein)*(0.5+rand.Float64()/2))))
	}
}

func reglage(nom string, defaut int) int {
	if n, err := strconv.Atoi(os.Getenv(nom)); err == nil {
		return n
	}
	return defaut
}

func ms(nom string, defaut int) time.Duration { return time.Duration(reglage(nom, defaut)) * time.Millisecond }

func main() {
	base, nombre := os.Getenv("LLM_BASE_URL"), 0
	if len(os.Args) == 2 {
		nombre, _ = strconv.Atoi(os.Args[1])
	}
	if base == "" || nombre < 1 {
		fmt.Fprintln(os.Stderr, "erreur : usage : LLM_BASE_URL=http://hôte/v1 client nombre")
		os.Exit(2)
	}
	modele := os.Getenv("LLM_MODEL")
	if modele == "" {
		modele = "faux-llm-1"
	}
	client := &Client{base: base, cle: os.Getenv("LLM_API_KEY"), modele: modele,
		delai: ms("DELAI_MS", 10000), attente: ms("ATTENTE_MS", 100), essais: reglage("ESSAIS", 3),
		disjoncteur: &Disjoncteur{seuil: reglage("SEUIL", 5), repos: ms("REPOS_MS", 1000)}}

	// Un canal distribue les rangs : le nombre de goroutines fixe la concurrence.
	rangs := make(chan int)
	var bilan [3]atomic.Int64
	var groupe sync.WaitGroup
	debut, intervalle := time.Now(), ms("INTERVALLE_MS", 0)
	for range reglage("CONCURRENCE", 4) {
		groupe.Go(func() {
			for rang := range rangs {
				time.Sleep(time.Until(debut.Add(time.Duration(rang) * intervalle)))
				bilan[client.Demander(fmt.Sprintf("requête %d", rang+1))].Add(1)
			}
		})
	}
	for rang := range nombre {
		rangs <- rang
	}
	close(rangs)
	groupe.Wait()
	fmt.Printf("reussies=%d echouees=%d refusees=%d tentatives=%d\n", bilan[reussie].Load(), bilan[echouee].Load(),
		bilan[refusee].Load(), client.tentatives.Load())
	if int(bilan[reussie].Load()) != nombre {
		os.Exit(1)
	}
}
