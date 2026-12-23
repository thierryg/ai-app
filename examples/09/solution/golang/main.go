// Une petite gateway LLM : clés par équipe, quota, budget, repli, coûts. Usage : PORT=8100 gateway config.json
package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"net/http"
	"os"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode/utf8"
)

const tailleMax = 1 << 20

type Cible struct {
	Nom, URL, Modele      string
	CleEnv                string `json:"cle_env"`
	Entree, Cache, Sortie float64
	DelaiMs               int `json:"delai_ms"`
}

type Regle struct {
	Simple, Difficile string
	Longueur          int
	Mots              []string
}

type Config struct {
	Equipes map[string]struct {
		Cle     string   `json:"cle_sha256"`
		Budget  float64  `json:"budget_jour"`
		Minute  int      `json:"requetes_minute"`
		Modeles []string `json:"modeles"`
	}
	Modeles   map[string][]Cible
	Routage   map[string]Regle
	SortieMax int64 `json:"sortie_max"`
	EchecsMax int   `json:"echecs_max"`
	ReposMs   int   `json:"repos_ms"`
}

// Compte : tout est en nanodollars, donc en entiers. Protégé par Gateway.verrou.
type Compte struct {
	nom                                                      string
	budget, depense, reserve, requetes, entree, cache, sortie int64
	parMinute, jour                                          int
	modeles                                                  []string
	arrivees                                                 []time.Time
}

type Facture struct{ entree, cache, sortie, cout int64 }

type etat struct {
	echecs int
	fin    time.Time
}

type Gateway struct {
	config  Config
	equipes map[string]*Compte
	verrou  sync.Mutex
	etats   map[string]*etat
	client  *http.Client
}

type Refus struct {
	code           int
	genre, message string
	attente        int
}

func (r *Refus) Error() string { return r.message }

type Trace struct {
	Equipe     *string `json:"equipe"`
	Cible      *string `json:"cible"`
	Statut     int     `json:"statut"`
	Tentatives int     `json:"tentatives"`
	Entree     int64   `json:"entree"`
	Cache      int64   `json:"cache"`
	Sortie     int64   `json:"sortie"`
	Cout       int64   `json:"cout"`
	Ms         int64   `json:"ms"`
}

// 1 $ par million de jetons = 1 000 nanodollars par jeton.
func nano(prix float64) int64 { return int64(math.Round(prix * 1000)) }

type Usage struct {
	Entree  *int64 `json:"prompt_tokens"`
	Sortie  *int64 `json:"completion_tokens"`
	Details *struct {
		Cache int64 `json:"cached_tokens"`
	} `json:"prompt_tokens_details"`
}

// Le second résultat vaut false si les compteurs manquent ou sont absurdes.
func (c Cible) facturer(contenu []byte) (Facture, bool) {
	var recu struct{ Usage *Usage }
	if json.Unmarshal(contenu, &recu) != nil || recu.Usage == nil {
		return Facture{}, false
	}
	u, cache := recu.Usage, int64(0)
	if u.Details != nil {
		cache = u.Details.Cache
	}
	if u.Entree == nil || u.Sortie == nil || *u.Entree < 0 || *u.Sortie < 0 || cache < 0 {
		return Facture{}, false
	}
	cache = min(cache, *u.Entree)
	return Facture{*u.Entree, cache, *u.Sortie, (*u.Entree-cache)*nano(c.Entree) + cache*nano(c.Cache) + *u.Sortie*nano(c.Sortie)}, true
}

func (c *Compte) nouveauJour() {
	if jour := time.Now().UTC().YearDay(); jour != c.jour { // Les réservations en cours survivent à minuit.
		c.jour, c.depense, c.requetes, c.entree, c.cache, c.sortie = jour, 0, 0, 0, 0, 0
	}
}

func (c *Compte) admettre(montant int64) *Refus {
	maintenant := time.Now()
	for len(c.arrivees) > 0 && maintenant.Sub(c.arrivees[0]) >= time.Minute {
		c.arrivees = c.arrivees[1:]
	}
	if len(c.arrivees) >= c.parMinute {
		attente := 60
		if len(c.arrivees) > 0 {
			attente = max(1, 60-int(maintenant.Sub(c.arrivees[0]).Seconds()))
		}
		return &Refus{429, "quota", "trop de requêtes pour cette équipe", attente}
	}
	c.arrivees = append(c.arrivees, maintenant)
	c.nouveauJour()
	if c.depense+c.reserve+montant > c.budget {
		return &Refus{402, "budget", "budget du jour insuffisant pour cette requête", 0}
	}
	c.reserve += montant
	return nil
}

func (g *Gateway) identifier(r *http.Request) (*Compte, *Refus) {
	cle := strings.TrimSpace(strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer "))
	empreinte := sha256.Sum256([]byte(cle))
	if compte := g.equipes[hex.EncodeToString(empreinte[:])]; compte != nil {
		return compte, nil
	}
	return nil, &Refus{401, "cle", "clé absente ou inconnue", 0}
}

// L'alias « auto » devient un alias réel, par une règle lisible.
func (g *Gateway) choisir(demande string, message map[string]json.RawMessage) string {
	regle, connue := g.config.Routage[demande]
	if !connue {
		return demande
	}
	var texte string
	if json.Unmarshal(message["content"], &texte) != nil {
		texte = string(message["content"])
	}
	bas := strings.ToLower(texte)
	if utf8.RuneCountInString(texte) > regle.Longueur || slices.ContainsFunc(regle.Mots, func(m string) bool { return strings.Contains(bas, m) }) {
		return regle.Difficile
	}
	return regle.Simple
}

// RawMessage garde intacts tous les champs que la gateway ne connaît pas.
func (g *Gateway) preparer(compte *Compte, brut []byte) (map[string]json.RawMessage, int64, bool, []Cible, *Refus) {
	mauvais := func(texte string) (map[string]json.RawMessage, int64, bool, []Cible, *Refus) {
		return nil, 0, false, nil, &Refus{400, "requete", texte, 0}
	}
	var corps map[string]json.RawMessage
	var messages []json.RawMessage
	var dernier map[string]json.RawMessage
	if json.Unmarshal(brut, &corps) != nil || json.Unmarshal(corps["messages"], &messages) != nil || len(messages) == 0 ||
		json.Unmarshal(messages[len(messages)-1], &dernier) != nil || dernier == nil {
		return mauvais("JSON avec « model » et « messages » attendu")
	}
	var demande string
	if json.Unmarshal(corps["model"], &demande) != nil || !slices.Contains(compte.modeles, demande) {
		return nil, 0, false, nil, &Refus{403, "modele", "modèle non autorisé pour cette équipe", 0}
	}
	if n, present := corps["n"]; present && string(n) != "1" { // n = 50 multiplierait la dépense par 50.
		return mauvais("« n » doit valoir 1")
	}
	sortie := g.config.SortieMax
	for _, champ := range []string{"max_tokens", "max_completion_tokens"} {
		if valeur, present := corps[champ]; present && string(valeur) != "null" {
			if json.Unmarshal(valeur, &sortie) != nil || sortie < 1 {
				return mauvais("« max_tokens » doit être un entier positif")
			}
		}
	}
	sortie = min(sortie, g.config.SortieMax)
	delete(corps, "max_completion_tokens")
	corps["max_tokens"] = json.RawMessage(strconv.FormatInt(sortie, 10))
	flux := string(corps["stream"]) == "true"
	if flux {
		corps["stream_options"] = json.RawMessage(`{"include_usage": true}`) // Sans lui, un flux n'a pas de prix.
	}
	return corps, sortie, flux, g.config.Modeles[g.choisir(demande, dernier)], nil
}

func (g *Gateway) noter(cible Cible, reussi bool) {
	g.verrou.Lock()
	defer g.verrou.Unlock()
	e := g.etats[cible.Nom]
	if reussi {
		e.echecs = 0
	} else if e.echecs++; e.echecs >= g.config.EchecsMax {
		e.fin = time.Now().Add(time.Duration(g.config.ReposMs) * time.Millisecond)
	}
}

func (g *Gateway) auRepos(cible Cible) bool {
	g.verrou.Lock()
	defer g.verrou.Unlock()
	return time.Now().Before(g.etats[cible.Nom].fin)
}

// Relais : une réponse acceptée. « contenu » est nil quand « flux » reste ouvert.
type Relais struct {
	cible   Cible
	code    int
	contenu []byte
	flux    io.ReadCloser
	garde   func()
}

func (g *Gateway) appeler(contexte context.Context, cible Cible, corps map[string]json.RawMessage, flux bool) (*Relais, bool) {
	corps["model"], _ = json.Marshal(cible.Modele)
	donnees, _ := json.Marshal(corps)
	delai := time.Duration(cible.DelaiMs) * time.Millisecond
	contexte, annuler := context.WithCancel(contexte)
	minuteur := time.AfterFunc(delai, annuler) // Relancé à chaque ligne d'un flux : seul le silence est limité.
	requete, err := http.NewRequestWithContext(contexte, "POST", cible.URL+"/chat/completions", bytes.NewReader(donnees))
	if err != nil {
		annuler()
		return nil, false
	}
	requete.Header.Set("Content-Type", "application/json")
	if cible.CleEnv != "" {
		requete.Header.Set("Authorization", "Bearer "+os.Getenv(cible.CleEnv))
	}
	reponse, err := g.client.Do(requete)
	if err != nil {
		annuler()
		return nil, false
	}
	if reponse.StatusCode == 200 && flux {
		return &Relais{cible: cible, code: 200, flux: reponse.Body, garde: func() { minuteur.Reset(delai) }}, true
	}
	defer annuler()
	defer reponse.Body.Close()
	contenu, err := io.ReadAll(reponse.Body)
	fautive := slices.Contains([]int{400, 404, 413, 422}, reponse.StatusCode) // La requête est fautive : ailleurs aussi.
	if err != nil || !fautive && (reponse.StatusCode != 200 || !json.Valid(contenu)) {
		return nil, false // 401 et 403 compris : c'est notre clé, pas celle du client.
	}
	return &Relais{cible: cible, code: reponse.StatusCode, contenu: contenu}, true
}

func (g *Gateway) essayer(contexte context.Context, cibles []Cible, corps map[string]json.RawMessage, flux bool, trace *Trace) (*Relais, *Refus) {
	for _, cible := range cibles {
		if g.auRepos(cible) {
			continue
		}
		trace.Tentatives++
		relais, reussi := g.appeler(contexte, cible, corps, flux)
		if contexte.Err() != nil {
			break // Le client est parti : ce n'est pas la faute du fournisseur.
		}
		g.noter(cible, reussi)
		if reussi {
			return relais, nil
		}
	}
	code := 502
	if trace.Tentatives == 0 {
		code = 503
	}
	return nil, &Refus{code, "fournisseurs", "aucun modèle disponible", 1}
}

func envoyer(w http.ResponseWriter, code int, contenu []byte) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	w.Write(contenu)
}

func refuser(w http.ResponseWriter, refus *Refus) {
	if refus.attente > 0 {
		w.Header().Set("Retry-After", strconv.Itoa(refus.attente))
	}
	contenu, _ := json.Marshal(map[string]any{"error": map[string]string{"type": refus.genre, "message": refus.message}})
	envoyer(w, refus.code, contenu)
}

func (g *Gateway) couts(w http.ResponseWriter, r *http.Request) {
	compte, refus := g.identifier(r)
	if refus != nil {
		refuser(w, refus)
		return
	}
	g.verrou.Lock()
	compte.nouveauJour()
	contenu, _ := json.Marshal(map[string]any{"equipe": compte.nom, "budget": compte.budget, "depense": compte.depense,
		"reserve": compte.reserve, "requetes": compte.requetes, "entree": compte.entree, "cache": compte.cache, "sortie": compte.sortie})
	g.verrou.Unlock()
	envoyer(w, 200, contenu)
}

func (g *Gateway) discuter(w http.ResponseWriter, r *http.Request) {
	debut, trace, facture := time.Now(), Trace{}, Facture{}
	var compte *Compte
	var reserve int64
	defer func() {
		if compte != nil {
			g.verrou.Lock()
			compte.reserve -= reserve
			compte.depense += facture.cout
			compte.entree += facture.entree
			compte.cache += facture.cache
			compte.sortie += facture.sortie
			if trace.Statut == 200 {
				compte.requetes++
			}
			g.verrou.Unlock()
		}
		// Ni la clé, ni le texte : seulement de quoi expliquer la facture.
		trace.Entree, trace.Cache, trace.Sortie, trace.Cout = facture.entree, facture.cache, facture.sortie, facture.cout
		trace.Ms = time.Since(debut).Milliseconds()
		ligne, _ := json.Marshal(trace)
		fmt.Println(string(ligne))
	}()
	echouer := func(refus *Refus) { trace.Statut = refus.code; refuser(w, refus) }

	trouve, refus := g.identifier(r)
	if refus != nil {
		echouer(refus)
		return
	}
	compte, trace.Equipe = trouve, &trouve.nom
	brut, err := io.ReadAll(http.MaxBytesReader(w, r.Body, tailleMax))
	if err != nil {
		echouer(&Refus{413, "taille", "corps absent ou trop grand", 0})
		return
	}
	corps, sortie, flux, cibles, refus := g.preparer(compte, brut)
	if refus != nil {
		echouer(refus)
		return
	}
	var pire int64 // Un jeton par octet lu, la sortie maximale, et la cible la plus chère.
	for _, c := range cibles {
		pire = max(pire, int64(len(brut))*nano(c.Entree)+sortie*nano(c.Sortie))
	}
	g.verrou.Lock()
	if refus = compte.admettre(pire); refus == nil {
		reserve = pire
	}
	g.verrou.Unlock()
	if refus != nil {
		echouer(refus)
		return
	}
	relais, refus := g.essayer(r.Context(), cibles, corps, flux, &trace)
	if refus != nil {
		echouer(refus)
		return
	}
	trace.Cible, trace.Statut = &relais.cible.Nom, relais.code
	w.Header().Set("X-Fournisseur", relais.cible.Nom)
	if relais.code == 200 {
		facture = Facture{cout: reserve} // Si le compteur manque, la réservation est facturée.
	}
	if relais.flux != nil {
		if f, connue := relayer(w, relais); connue {
			facture = f
		}
		return
	}
	if relais.code == 200 {
		if f, connue := relais.cible.facturer(relais.contenu); connue {
			facture = f
		}
	}
	w.Header().Set("X-Tentatives", strconv.Itoa(trace.Tentatives))
	w.Header().Set("X-Cout", strconv.FormatInt(facture.cout, 10))
	envoyer(w, relais.code, relais.contenu)
}

// Recopie le flux ligne à ligne et retient le compteur au passage.
func relayer(w http.ResponseWriter, relais *Relais) (facture Facture, connue bool) {
	defer relais.flux.Close()
	w.Header().Set("Content-Type", "text/event-stream")
	w.WriteHeader(200)
	lecteur := bufio.NewReader(relais.flux)
	for {
		ligne, err := lecteur.ReadBytes('\n')
		relais.garde()
		if donnees, trouve := bytes.CutPrefix(ligne, []byte("data: ")); trouve {
			if f, lisible := relais.cible.facturer(donnees); lisible {
				facture, connue = f, true
			}
		}
		if _, ecriture := w.Write(ligne); err != nil || ecriture != nil {
			return // Des mots sont déjà partis : plus de repli possible.
		}
		w.(http.Flusher).Flush()
	}
}

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "Usage : PORT=8100 gateway config.json")
		os.Exit(2)
	}
	g := &Gateway{equipes: map[string]*Compte{}, etats: map[string]*etat{}, client: &http.Client{}}
	contenu, err := os.ReadFile(os.Args[1])
	if err == nil {
		err = json.Unmarshal(contenu, &g.config)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "configuration illisible :", err)
		os.Exit(2)
	}
	for nom, e := range g.config.Equipes {
		g.equipes[e.Cle] = &Compte{nom: nom, budget: int64(math.Round(e.Budget * 1e9)), parMinute: e.Minute, modeles: e.Modeles}
	}
	for _, cibles := range g.config.Modeles {
		for _, cible := range cibles {
			g.etats[cible.Nom] = &etat{}
		}
	}
	routes := http.NewServeMux()
	routes.HandleFunc("GET /sante", func(w http.ResponseWriter, _ *http.Request) { envoyer(w, 200, []byte(`{"etat": "ok"}`)) })
	routes.HandleFunc("GET /couts", g.couts)
	routes.HandleFunc("POST /v1/chat/completions", g.discuter)
	port, hote := os.Getenv("PORT"), os.Getenv("HOTE")
	if port == "" {
		port = "8100"
	}
	if hote == "" {
		hote = "127.0.0.1"
	}
	fmt.Println("gateway prête sur le port", port)
	serveur := &http.Server{Addr: hote + ":" + port, Handler: routes, ReadHeaderTimeout: 5 * time.Second}
	fmt.Fprintln(os.Stderr, serveur.ListenAndServe())
	os.Exit(1)
}
