// Le meneur d'une conversation vocale : à qui le tour, quelle phrase dire, quand se taire, et combien de temps a passé.
// Il ne contient ni oreille, ni modèle, ni voix. Il lit ce qui arrive, une ligne JSON par événement, et donne des ordres.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"slices"
	"strings"
)

type Reglages struct {
	Trame        int      `json:"trame_ms"`
	Seuil        float64  `json:"seuil"`
	SeuilCoupure float64  `json:"seuil_coupure"`
	Debut        int      `json:"debut_ms"`
	Coupure      int      `json:"coupure_ms"`
	Silence      int      `json:"silence_ms"`
	ParoleMin    int      `json:"parole_min_ms"`
	SilenceMax   float64  `json:"silence_max"`
	Inventions   []string `json:"inventions"`
	MotsMin      int      `json:"mots_min"`
	PremiereMax  int      `json:"premiere_max"`
	PhraseMax    int      `json:"phrase_max"`
	Abreviations []string `json:"abreviations"`
	Memoire      int      `json:"memoire"`
	Secours      string   `json:"secours"`
}

type Objet = map[string]any
type Message struct {
	Role  string `json:"role"`
	Texte string `json:"texte"`
}
type Lecture struct{ phrase, t, duree int }

// Tour : une question, et sa réponse. Il n'y en a jamais deux à la fois.
type Tour struct {
	numero, finParole, tFin  int
	tTexte, tDire, tLecture  int // -1 : pas encore.
	reste                    string
	mots, phrases            []string // Ce qui n'est pas encore une phrase ; les phrases données à la voix.
	finies                   int
	joue                     *Lecture
	complet                  bool
}

type Meneur struct {
	r                          Reglages
	t                          int
	parole                     bool
	voix, silence, debut, fin  int
	tour                       *Tour
	numero                     int
	attendus                   map[int]bool
	messages                   []Message
	interrompus, ignores       int
}

func blanc(c rune) bool { return strings.ContainsRune(" \t\r\n", c) }

// ---- À qui le tour ? ----
func (m *Meneur) son(t int, voix float64) []any {
	seuil := m.r.Seuil
	if m.tour != nil && m.tour.joue != nil && !m.parole { // Il s'entend lui-même : on exige plus.
		seuil = m.r.SeuilCoupure
	}
	parle := voix >= seuil
	switch {
	case m.parole && parle:
		m.silence, m.fin = 0, t+m.r.Trame
		return nil
	case m.parole:
		if m.silence += m.r.Trame; m.silence < m.r.Silence {
			return nil
		}
		return m.finirParole(t)
	case !parle:
		m.voix = 0
		return nil
	}
	if m.voix == 0 {
		m.debut = t
	}
	m.voix += m.r.Trame
	minimum := m.r.Debut
	if m.tour != nil { // Une toux ne coupe pas une réponse.
		minimum = m.r.Coupure
	}
	if m.voix < minimum {
		return nil
	}
	m.parole, m.voix, m.silence, m.fin = true, 0, 0, t+m.r.Trame
	return append(m.interrompre(t), Objet{"ordre": "ecouter", "t": t, "debut": m.debut})
}

func (m *Meneur) finirParole(t int) []any {
	m.parole = false
	if m.fin-m.debut < m.r.ParoleMin {
		return m.ignorer(t, "trop court")
	}
	m.numero++
	m.tour = &Tour{numero: m.numero, finParole: m.fin, tFin: t, tTexte: -1, tDire: -1, tLecture: -1}
	m.attendus[m.numero] = true
	return []any{Objet{"ordre": "transcrire", "t": t, "tour": m.numero, "debut": m.debut, "fin": m.fin}}
}

func (m *Meneur) ignorer(t int, raison string) []any {
	m.ignores++
	return []any{Objet{"ordre": "ignorer", "t": t, "raison": raison}}
}

func (m *Meneur) interrompre(t int) []any {
	tour := m.tour
	if tour == nil {
		return nil
	}
	m.tour = nil
	m.interrompus++
	entendu := slices.Clone(tour.phrases[:tour.finies])
	if j := tour.joue; j != nil { // La phrase coupée : autant de mots que de temps écoulé.
		mots := strings.Split(tour.phrases[j.phrase-1], " ")
		entendu = append(entendu, mots[:min(len(mots), len(mots)*(t-j.t)/j.duree)]...)
	}
	texte := strings.Join(entendu, " ")
	m.retenir("assistant", texte)
	return []any{Objet{"ordre": "taire", "t": t, "tour": tour.numero, "entendu": texte}}
}

// ---- La mémoire : ce qui a été dit et entendu, pas ce qui a été écrit ----
func (m *Meneur) retenir(role, texte string) {
	if texte == "" {
		return
	}
	if n := len(m.messages); n > 0 && m.messages[n-1].Role == role {
		m.messages[n-1].Texte += " " + texte
	} else {
		m.messages = append(m.messages, Message{role, texte})
	}
	for len(m.messages) > m.r.Memoire || len(m.messages) > 0 && m.messages[0].Role != "user" {
		m.messages = m.messages[1:]
	}
}

func (m *Meneur) texte(t, n int, brut string, silence float64) []any {
	texte := strings.Join(strings.FieldsFunc(brut, blanc), " ")
	if !m.attendus[n] {
		return nil
	}
	delete(m.attendus, n)
	actuel := m.tour != nil && m.tour.numero == n
	bas := strings.Map(func(c rune) rune {
		if c >= 'A' && c <= 'Z' {
			return c + 'a' - 'A'
		}
		return c
	}, texte)
	raison := ""
	switch {
	case texte == "":
		raison = "vide"
	case silence > m.r.SilenceMax:
		raison = "silence"
	case slices.ContainsFunc(m.r.Inventions, func(i string) bool { return strings.Contains(bas, i) }):
		raison = "invention"
	}
	if raison != "" {
		if actuel {
			m.tour = nil
		}
		return m.ignorer(t, raison)
	}
	m.retenir("user", texte)
	if !actuel { // La personne a repris la parole : son début de phrase compte encore.
		return nil
	}
	m.tour.tTexte = t
	return []any{Objet{"ordre": "demander", "t": t, "tour": n, "messages": m.messages}} // Écrit tout de suite : aucune copie n'est nécessaire.
}

// ---- Du texte qui coule aux phrases à dire ----
func (m *Meneur) jeton(t int, texte string) (ordres []any) {
	m.tour.reste += texte
	for {
		i := strings.IndexFunc(m.tour.reste, blanc)
		if i < 0 {
			return ordres
		}
		mot := m.tour.reste[:i]
		m.tour.reste = m.tour.reste[i+1:]
		ordres = append(ordres, m.mot(t, mot)...)
	}
}

func finit(mot string, signes ...string) bool {
	return slices.ContainsFunc(signes, func(s string) bool { return strings.HasSuffix(mot, s) })
}

// « 1. » ouvre une liste.
func numeroDeListe(mot string) bool {
	chiffres := strings.TrimRight(mot, ".!?…")
	return chiffres != "" && strings.Trim(chiffres, "0123456789") == "" && len([]rune(mot)) == len(chiffres)+1
}

func (m *Meneur) mot(t int, mot string) []any {
	tour := m.tour
	mot = strings.Map(func(c rune) rune {
		if strings.ContainsRune("*#`", c) {
			return -1
		}
		return c
	}, mot)
	if mot == "" || mot == "-" {
		return nil
	}
	tour.mots = append(tour.mots, mot)
	n := len(tour.mots)
	liste := n == 1 && numeroDeListe(mot)
	if finit(mot, ".", "!", "?", "…") && !slices.Contains(m.r.Abreviations, mot) && !liste && n >= m.r.MotsMin {
		return m.dire(t, n)
	}
	maximum := m.r.PremiereMax
	if len(tour.phrases) > 0 {
		maximum = m.r.PhraseMax
	}
	if n < maximum {
		return nil
	}
	for i := n; i >= max(1, m.r.MotsMin); i-- {
		if finit(tour.mots[i-1], ",", ";", ":") {
			return m.dire(t, i)
		}
	}
	return m.dire(t, n)
}

func (m *Meneur) dire(t, n int) []any {
	tour := m.tour
	phrase := strings.Join(tour.mots[:n], " ")
	tour.mots = tour.mots[n:]
	tour.phrases = append(tour.phrases, phrase)
	if tour.tDire < 0 {
		tour.tDire = t
	}
	return []any{Objet{"ordre": "dire", "t": t, "tour": tour.numero, "phrase": len(tour.phrases), "texte": phrase}}
}

func (m *Meneur) secourir(t int) []any {
	m.tour.reste, m.tour.mots = "", strings.FieldsFunc(m.r.Secours, blanc)
	return m.dire(t, len(m.tour.mots))
}

func (m *Meneur) finReponse(t int) []any {
	ordres := m.mot(t, m.tour.reste)
	m.tour.reste = ""
	if n := len(m.tour.mots); n > 0 {
		ordres = append(ordres, m.dire(t, n)...)
	}
	if len(m.tour.phrases) == 0 {
		ordres = append(ordres, m.secourir(t)...)
	}
	m.tour.complet = true
	return append(ordres, m.clore(t)...)
}

func (m *Meneur) panne(t int) []any {
	delete(m.attendus, m.tour.numero)
	if m.tour.tTexte < 0 {
		m.tour.tTexte = t
	}
	m.tour.complet = true
	return m.secourir(t)
}

// ---- La voix : ce qui est vraiment sorti du haut-parleur ----
func (m *Meneur) lectureDebut(t, phrase, duree int) ([]any, error) {
	tour := m.tour
	if tour.joue != nil || phrase != tour.finies+1 || phrase > len(tour.phrases) {
		return nil, Erreur("lecture inattendue")
	}
	tour.joue = &Lecture{phrase, t, duree}
	if tour.tLecture >= 0 {
		return nil, nil
	}
	tour.tLecture = t
	return []any{Objet{"ordre": "latence", "t": t, "tour": tour.numero, "attente": tour.tFin - tour.finParole, "transcription": tour.tTexte - tour.tFin,
		"modele": tour.tDire - tour.tTexte, "voix": t - tour.tDire, "total": t - tour.finParole}}, nil
}

func (m *Meneur) lectureFin(t, phrase int) ([]any, error) {
	if m.tour.joue == nil || m.tour.joue.phrase != phrase {
		return nil, Erreur("lecture inattendue")
	}
	m.tour.joue = nil
	m.tour.finies++
	return m.clore(t), nil
}

func (m *Meneur) clore(t int) []any {
	tour := m.tour
	if !tour.complet || tour.finies < len(tour.phrases) {
		return nil
	}
	m.retenir("assistant", strings.Join(tour.phrases, " "))
	m.tour = nil
	return []any{Objet{"ordre": "fini", "t": t, "tour": tour.numero}}
}

// ---- Les événements ----
type Erreur string

func (e Erreur) Error() string { return string(e) }

// Un type Go remplirait un champ faux par zéro. On lit donc un objet libre, et l'on vérifie champ par champ.
type Champs struct {
	o      Objet
	erreur error // La première seulement.
}

func (c *Champs) refuser(nom string) {
	if c.erreur == nil {
		c.erreur = Erreur("champ invalide : " + nom)
	}
}

func (c *Champs) entier(nom string, minimum int) int {
	n, _ := c.o[nom].(json.Number)
	v, err := n.Int64()
	if err != nil || int(v) < minimum {
		c.refuser(nom)
		return minimum
	}
	return int(v)
}

func (c *Champs) part(nom string) float64 {
	n, _ := c.o[nom].(json.Number)
	v, err := n.Float64()
	if err != nil || v < 0 || v > 1 {
		c.refuser(nom)
	}
	return v
}

func (c *Champs) texte(nom string, permis ...string) string {
	v, bon := c.o[nom].(string)
	if !bon || len(permis) > 0 && !slices.Contains(permis, v) {
		c.refuser(nom)
	}
	return v
}

func (m *Meneur) traiter(ligne []byte) ([]any, error) {
	var brut any
	lecteur := json.NewDecoder(bytes.NewReader(ligne))
	lecteur.UseNumber()
	if !json.Valid(ligne) || lecteur.Decode(&brut) != nil {
		return nil, Erreur("illisible")
	}
	o, _ := brut.(Objet)
	genre, _ := o["type"].(string)
	if !slices.Contains([]string{"son", "texte", "jeton", "fin", "panne", "lecture"}, genre) {
		return nil, Erreur("type inconnu")
	}
	c := Champs{o: o}
	t := c.entier("t", 0)
	var voix, silence float64
	var tour, phrase, duree int
	var texte, etat string
	if genre == "son" {
		voix = c.part("voix")
	} else {
		tour = c.entier("tour", 1)
	}
	switch genre {
	case "texte":
		texte, silence = c.texte("texte"), c.part("silence")
	case "jeton":
		texte = c.texte("texte")
	case "lecture":
		phrase, etat = c.entier("phrase", 1), c.texte("etat", "debut", "fin")
		if etat == "debut" {
			duree = c.entier("duree", 1)
		}
	}
	if c.erreur != nil {
		return nil, c.erreur
	}
	if t < m.t {
		return nil, Erreur("temps en arrière")
	}
	m.t = t
	switch genre {
	case "son":
		return m.son(t, voix), nil
	case "texte":
		return m.texte(t, tour, texte, silence), nil
	}
	if m.tour == nil || m.tour.numero != tour { // Un tour déjà coupé : ses restes n'intéressent plus personne.
		return nil, nil
	}
	if m.tour.tTexte < 0 && genre != "panne" {
		return nil, Erreur("réponse avant la question")
	}
	if m.tour.complet && genre != "lecture" {
		return nil, Erreur("réponse déjà complète")
	}
	switch genre {
	case "jeton":
		return m.jeton(t, texte), nil
	case "fin":
		return m.finReponse(t), nil
	case "panne":
		return m.panne(t), nil
	}
	if etat == "debut" {
		return m.lectureDebut(t, phrase, duree)
	}
	return m.lectureFin(t, phrase)
}

func main() {
	log.SetFlags(0)
	brut, err := os.ReadFile(os.Getenv("CONVERSATION"))
	if err != nil {
		log.Fatal(err)
	}
	m := Meneur{attendus: map[int]bool{}}
	if err := json.Unmarshal(brut, &m.r); err != nil {
		log.Fatal(err)
	}
	if m.r.Coupure < m.r.ParoleMin { // Sinon, un bruit couperait la réponse, puis serait ignoré : plus personne ne parlerait.
		fmt.Fprintln(os.Stderr, "coupure_ms doit valoir au moins parole_min_ms")
		os.Exit(2)
	}
	entree, sortie := bufio.NewReader(os.Stdin), json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	ecrire := func(o any) {
		if err := sortie.Encode(o); err != nil {
			log.Fatal(err)
		}
	}
	for n := 1; ; n++ {
		ligne, fin := entree.ReadBytes('\n')
		if len(bytes.TrimSpace(ligne)) > 0 {
			ordres, err := m.traiter(ligne)
			if err != nil {
				ordres = []any{Objet{"erreur": fmt.Sprintf("ligne %d : %v", n, err)}}
			}
			for _, o := range ordres {
				ecrire(o)
			}
		}
		if fin != nil {
			break
		}
	}
	ecrire(Objet{"ordre": "bilan", "tours": m.numero, "interrompus": m.interrompus, "ignores": m.ignores})
}
