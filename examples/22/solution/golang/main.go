// Un petit agent instrumenté : chaque réponse connaît sa trace et son coût. La télémétrie aide, elle ne gêne jamais.
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"maps"
	"math"
	"net"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
)

const (
	agentNom = "exploitation"
	interne  = 1
	client   = 3
)

type objet = map[string]any

func env(nom, defaut string) string { return cmp.Or(os.Getenv(nom), defaut) }

func decimal(nom, defaut string) float64 {
	v, err := strconv.ParseFloat(env(nom, defaut), 64)
	if err != nil {
		fmt.Fprintf(os.Stderr, "%s n'est pas un nombre\n", nom)
		os.Exit(2)
	}
	return v
}

var (
	llm, modele, outils    = os.Getenv("LLM_BASE_URL"), env("LLM_MODEL", "faux-llm-1"), os.Getenv("OUTILS_URL")
	fournisseur, service   = env("LLM_PROVIDER", "local"), env("OTEL_SERVICE_NAME", "agent")
	instance               = hasard(8) // Deux agents du même nom ne mélangent pas leurs compteurs.
	collecteur             = strings.TrimRight(os.Getenv("OTEL_EXPORTER_OTLP_ENDPOINT"), "/")
	contenu                = os.Getenv("OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT") == "SPAN_ONLY" // Toute autre valeur : aucun contenu.
	echantillon, lent      = decimal("ECHANTILLON", "1"), decimal("LENT_S", "30")
	toursMax, fileMax      = int(decimal("TOURS", "12")), int(decimal("FILE_MAX", "512"))
	prix                   [3]float64 // Entrée, cache, sortie, par million de jetons.
	durees                 []float64  // Bornes conseillées par OpenTelemetry.
	contexte               = regexp.MustCompile(`^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$`)
	courriel               = regexp.MustCompile(`[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+`)
	telephone              = regexp.MustCompile(`(\+33 ?|0)[1-9]([ .-]?[0-9]{2}){4}`)
)

func init() {
	for i, p := range strings.SplitN(env("PRIX", "0,0,0"), ",", 3) {
		prix[i], _ = strconv.ParseFloat(p, 64)
	}
	for n := range 14 {
		durees = append(durees, 0.01*math.Pow(2, float64(n)))
	}
}

// ---- Les données, au format OTLP ----

func chiffre(texte string, i int) bool { return i >= 0 && i < len(texte) && texte[i] >= '0' && texte[i] <= '9' }

// masquer : les expressions de Go ne regardent pas autour d'elles. On vérifie donc les voisins à la main.
func masquer(texte string) string {
	texte = courriel.ReplaceAllString(texte, "[courriel]")
	var sortie strings.Builder
	for depart := 0; ; {
		m := telephone.FindStringIndex(texte[depart:])
		if m == nil {
			return sortie.String() + texte[depart:]
		}
		debut, fin := depart+m[0], depart+m[1]
		if chiffre(texte, debut-1) || chiffre(texte, fin) {
			sortie.WriteString(texte[depart : debut+1])
			depart = debut + 1
			continue
		}
		sortie.WriteString(texte[depart:debut] + "[telephone]")
		depart = fin
	}
}

func nettoyer(x any) any {
	switch v := x.(type) {
	case string:
		return masquer(v)
	case []any:
		propre := make([]any, len(v))
		for i := range v {
			propre[i] = nettoyer(v[i])
		}
		return propre
	case objet:
		propre := objet{}
		for k := range v {
			propre[k] = nettoyer(v[k])
		}
		return propre
	}
	return x
}

func valeur(x any) objet {
	switch v := x.(type) {
	case bool:
		return objet{"boolValue": v}
	case int:
		return objet{"intValue": strconv.Itoa(v)} // Les entiers voyagent en texte : JSON les arrondirait au-delà de 2^53.
	case float64:
		return objet{"doubleValue": v}
	case string:
		return objet{"stringValue": v}
	case []any:
		valeurs := make([]objet, len(v))
		for i := range v {
			valeurs[i] = valeur(v[i])
		}
		return objet{"arrayValue": objet{"values": valeurs}}
	case objet:
		return objet{"kvlistValue": objet{"values": attributs(v)}}
	}
	return objet{}
}

func attributs(paires objet) []objet {
	liste := []objet{}
	for _, k := range slices.Sorted(maps.Keys(paires)) {
		liste = append(liste, objet{"key": k, "value": valeur(paires[k])})
	}
	return liste
}

func hasard(octets int) string {
	b := make([]byte, octets)
	rand.Read(b)
	return hex.EncodeToString(b)
}

func nanos(t time.Time) string { return strconv.FormatInt(t.UnixNano(), 10) }

type span struct {
	nom, trace, id, parent, erreur string
	genre                          int
	debut                          time.Time // En Go, time.Time porte les deux horloges : la murale pour dater, la monotone pour mesurer.
	duree                          time.Duration
	a                              objet
}

func (s *span) finir(erreur string) float64 {
	s.duree, s.erreur = time.Since(s.debut), erreur
	if erreur != "" {
		s.a["error.type"] = erreur
	}
	return s.duree.Seconds()
}

func (s *span) traceparent() string { return "00-" + s.trace + "-" + s.id + "-01" }

func (s *span) otlp() objet {
	o := objet{"traceId": s.trace, "spanId": s.id, "name": s.nom, "kind": s.genre, "startTimeUnixNano": nanos(s.debut),
		"endTimeUnixNano": nanos(s.debut.Add(s.duree)), "attributes": attributs(s.a), "status": objet{}}
	if s.parent != "" {
		o["parentSpanId"] = s.parent
	}
	if s.erreur != "" {
		o["status"] = objet{"code": 2}
	}
	return o
}

type serie struct {
	nom, unite string
	etiquettes objet
	entier     int
	reel       float64 // Le total d'un compteur décimal, ou la somme d'un histogramme.
	decimal    bool
	cases      []int // Vide pour un compteur.
}

// telemetrie accumule, puis envoie après chaque mission. Un collecteur absent coûte deux secondes au plus, jamais une mission.
type telemetrie struct {
	debut           time.Time
	spans, journaux []objet
	perdus          int
	series          map[string]*serie
}

func (t *telemetrie) serie(nom, unite string, etiquettes objet) *serie {
	cle := nom + fmt.Sprint(etiquettes) // fmt trie les clés d'une map : la même série donne la même clé.
	if t.series[cle] == nil {
		t.series[cle] = &serie{nom: nom, unite: unite, etiquettes: etiquettes}
	}
	return t.series[cle]
}

func (t *telemetrie) mesurer(nom string, secondes float64, etiquettes objet) {
	h := t.serie(nom, "s", etiquettes)
	if h.cases == nil {
		h.cases = make([]int, len(durees)+1)
	}
	case_, _ := slices.BinarySearch(durees, secondes) // Une borne appartient à la case de gauche.
	h.cases[case_]++
	h.reel += secondes
}

func (t *telemetrie) garder(spans []*span, journal objet) {
	for _, s := range spans {
		t.spans = append(t.spans, s.otlp())
	}
	t.journaux = append(t.journaux, journal)
	t.journaux = t.journaux[max(0, len(t.journaux)-fileMax):]
	if trop := len(t.spans) - fileMax; trop > 0 { // Mémoire bornée : on perd les plus anciens, et on le dit.
		t.perdus += trop
		t.spans = slices.Clone(t.spans[trop:])
	}
}

func (t *telemetrie) metriques() []objet {
	points, modeles := map[string][]objet{}, map[string]*serie{}
	for _, cle := range slices.Sorted(maps.Keys(t.series)) {
		s := t.series[cle]
		p := objet{"startTimeUnixNano": nanos(t.debut), "timeUnixNano": nanos(time.Now()), "attributes": attributs(s.etiquettes)}
		if s.cases != nil {
			total, cases := 0, []string{}
			for _, c := range s.cases {
				total += c
				cases = append(cases, strconv.Itoa(c))
			}
			maps.Copy(p, objet{"count": strconv.Itoa(total), "sum": s.reel, "bucketCounts": cases, "explicitBounds": durees})
		} else if s.decimal {
			p["asDouble"] = s.reel
		} else {
			p["asInt"] = strconv.Itoa(s.entier)
		}
		points[s.nom], modeles[s.nom] = append(points[s.nom], p), s
	}
	sortie := []objet{}
	for _, nom := range slices.Sorted(maps.Keys(points)) {
		m, donnees := objet{"name": nom, "unit": modeles[nom].unite}, objet{"aggregationTemporality": 2, "dataPoints": points[nom]}
		if modeles[nom].cases != nil {
			m["histogram"] = donnees
		} else {
			donnees["isMonotonic"] = true
			m["sum"] = donnees
		}
		sortie = append(sortie, m)
	}
	return sortie
}

func (t *telemetrie) envoyer() {
	if collecteur == "" {
		return
	}
	remettre := func(chemin, ressource, portee, nom string, contenu any) bool {
		r, err := poster(collecteur+"/v1/"+chemin, objet{ressource: []objet{{"resource": objet{"attributes": attributs(objet{"service.name": service, "service.instance.id": instance})},
			portee: []objet{{"scope": objet{"name": "cursus.agent"}, nom: contenu}}}}}, 2*time.Second, nil)
		if err != nil {
			return false // On garde ce qui reste, et on réessaie après la mission suivante.
		}
		r.Close()
		return true
	}
	if len(t.spans) > 0 {
		if !remettre("traces", "resourceSpans", "scopeSpans", "spans", t.spans) {
			return
		}
		t.spans = nil
	}
	if remettre("metrics", "resourceMetrics", "scopeMetrics", "metrics", t.metriques()) && len(t.journaux) > 0 &&
		remettre("logs", "resourceLogs", "scopeLogs", "logRecords", t.journaux) {
		t.journaux = nil
	}
}

// ---- L'agent, et ses trois sortes de spans ----

type codeHTTP int

func (c codeHTTP) Error() string { return strconv.Itoa(int(c)) }

type corpsBorne struct {
	io.ReadCloser
	annuler context.CancelFunc
}

func (c corpsBorne) Close() error { defer c.annuler(); return c.ReadCloser.Close() }

func poster(adresse string, corps any, delai time.Duration, entetes map[string]string) (io.ReadCloser, error) {
	ctx, annuler := context.WithTimeout(context.Background(), delai)
	methode, donnees := http.MethodGet, []byte(nil)
	if corps != nil {
		methode = http.MethodPost
		donnees, _ = json.Marshal(corps)
	}
	q, err := http.NewRequestWithContext(ctx, methode, adresse, bytes.NewReader(donnees))
	if err != nil {
		annuler()
		return nil, err
	}
	q.Header.Set("Content-Type", "application/json")
	for k, v := range entetes {
		q.Header.Set(k, v)
	}
	r, err := http.DefaultClient.Do(q)
	if err != nil {
		annuler()
		return nil, err
	}
	if r.StatusCode != http.StatusOK {
		r.Body.Close()
		annuler()
		return nil, codeHTTP(r.StatusCode)
	}
	return corpsBorne{r.Body, annuler}, nil
}

// sorte rend peu de valeurs possibles : « error.type » devient une étiquette de métrique.
func sorte(err error) string {
	var code codeHTTP
	var reseau net.Error
	switch {
	case err == nil:
		return ""
	case errors.As(err, &code):
		return code.Error()
	case errors.Is(err, context.DeadlineExceeded):
		return "timeout"
	case errors.As(err, &reseau), errors.Is(err, io.ErrUnexpectedEOF):
		return "connexion"
	}
	return "reponse"
}

type fonction struct {
	Name      string `json:"name"`
	Arguments string `json:"arguments"`
}
type appelOutil struct {
	ID       string   `json:"id"`
	Type     string   `json:"type"`
	Function fonction `json:"function"`
}
type message struct {
	Role       string       `json:"role"`
	Content    string       `json:"content"`
	ToolCalls  []appelOutil `json:"tool_calls,omitempty"`
	ToolCallID string       `json:"tool_call_id,omitempty"`
}
type usageLLM struct {
	Entree  int `json:"prompt_tokens"`
	Sortie  int `json:"completion_tokens"`
	Details struct {
		Cache int `json:"cached_tokens"`
	} `json:"prompt_tokens_details"`
}
type morceau struct {
	ID      string    `json:"id"`
	Model   string    `json:"model"`
	Usage   *usageLLM `json:"usage"`
	Choices []struct {
		Fin   string `json:"finish_reason"`
		Delta struct {
			Content   string `json:"content"`
			ToolCalls []struct {
				Index int `json:"index"`
				appelOutil
			} `json:"tool_calls"`
		} `json:"delta"`
	} `json:"choices"`
}
type consignes struct {
	Consigne string `json:"consigne"`
	Terminer objet  `json:"terminer"`
}
type demande struct{ Tache, Conversation, Traceparent string }

type mission struct {
	demande
	regles                consignes
	t                     *telemetrie
	racine                *span
	spans                 []*span
	tours, entree, sortie int
	cout                  float64
}

func (m *mission) ouvrir(nom string, genre int, trace, parent string, a objet) *span {
	a["gen_ai.agent.name"] = agentNom
	if m.Conversation != "" {
		a["gen_ai.conversation.id"] = m.Conversation
	}
	s := &span{nom: nom, genre: genre, trace: trace, parent: parent, id: hasard(8), debut: time.Now(), a: a}
	m.spans = append(m.spans, s)
	return s
}

func avecErreur(etiquettes objet, erreur string) objet {
	copie := maps.Clone(etiquettes)
	if erreur != "" {
		copie["error.type"] = erreur
	}
	return copie
}

func (m *mission) discuter(messages []message, contrats []objet) (rep message, err error) {
	commun := objet{"gen_ai.operation.name": "chat", "gen_ai.provider.name": fournisseur, "gen_ai.request.model": modele}
	s := m.ouvrir("chat "+modele, client, m.racine.trace, m.racine.id, maps.Clone(commun))
	if u, e := url.Parse(llm); e == nil {
		port, _ := strconv.Atoi(cmp.Or(u.Port(), map[string]string{"https": "443"}[u.Scheme], "80"))
		maps.Copy(s.a, objet{"gen_ai.request.stream": true, "server.address": u.Hostname(), "server.port": port})
	}
	m.tours++
	var usage *usageLLM
	fin := ""
	defer func() { // Même en panne, les jetons déjà payés sont comptés.
		if usage != nil {
			cache := usage.Details.Cache
			cout := (float64(usage.Entree-cache)*prix[0] + float64(cache)*prix[1] + float64(usage.Sortie)*prix[2]) / 1e6
			m.entree, m.sortie, m.cout = m.entree+usage.Entree, m.sortie+usage.Sortie, m.cout+cout
			maps.Copy(s.a, objet{"gen_ai.usage.input_tokens": usage.Entree, "gen_ai.usage.output_tokens": usage.Sortie, "cursus.cout": cout})
			if cache > 0 {
				s.a["gen_ai.usage.cache_read.input_tokens"] = cache
			}
			for nom, quantite := range map[string]int{"input_tokens": usage.Entree, "cache_read.input_tokens": cache, "output_tokens": usage.Sortie} {
				m.t.serie("gen_ai.client.inference.usage."+nom, "{token}", commun).entier += quantite
			}
			c := m.t.serie("cursus.cout", "EUR", objet{"gen_ai.agent.name": agentNom, "gen_ai.request.model": modele})
			c.decimal, c.reel = true, c.reel+cout
		}
		if fin != "" {
			s.a["gen_ai.response.finish_reasons"] = []any{fin}
		}
		m.t.mesurer("gen_ai.client.inference.duration", s.finir(sorte(err)), avecErreur(commun, sorte(err)))
	}()
	entetes := map[string]string{"traceparent": s.traceparent()}
	if cle := os.Getenv("LLM_API_KEY"); cle != "" {
		entetes["Authorization"] = "Bearer " + cle
	}
	flux, err := poster(llm+"/chat/completions", objet{"model": modele, "messages": messages, "tools": contrats, "temperature": 0, "max_tokens": 700,
		"stream": true, "stream_options": objet{"include_usage": true}}, 2*time.Minute, entetes)
	if err != nil {
		return rep, err
	}
	defer flux.Close()
	rep.Role = "assistant"
	lignes := bufio.NewScanner(flux)
	lignes.Buffer(nil, 1<<22)
	for lignes.Scan() {
		donnees, ok := strings.CutPrefix(lignes.Text(), "data:")
		if donnees = strings.TrimSpace(donnees); !ok || donnees == "[DONE]" {
			continue
		}
		var x morceau
		if err := json.Unmarshal([]byte(donnees), &x); err != nil {
			return rep, err
		}
		if _, vu := s.a["gen_ai.response.time_to_first_chunk"]; !vu {
			premier := time.Since(s.debut).Seconds()
			s.a["gen_ai.response.time_to_first_chunk"] = premier
			m.t.mesurer("gen_ai.client.inference.time_to_first_chunk", premier, commun)
		}
		s.a["gen_ai.response.id"], s.a["gen_ai.response.model"], usage = x.ID, x.Model, cmp.Or(x.Usage, usage)
		for _, c := range x.Choices {
			fin = cmp.Or(c.Fin, fin)
			rep.Content += c.Delta.Content
			for _, b := range c.Delta.ToolCalls {
				for len(rep.ToolCalls) <= b.Index {
					rep.ToolCalls = append(rep.ToolCalls, appelOutil{Type: "function"})
				}
				a := &rep.ToolCalls[b.Index]
				a.ID, a.Function.Name, a.Function.Arguments = a.ID+b.ID, a.Function.Name+b.Function.Name, a.Function.Arguments+b.Function.Arguments
			}
		}
	}
	if err := lignes.Err(); err != nil {
		return rep, err
	}
	if fin != "stop" && fin != "tool_calls" {
		return rep, fmt.Errorf("réponse incomplète : %q", fin)
	}
	return rep, nil
}

func (m *mission) agir(a appelOutil, connus map[string]bool) (texte, erreur string, err error) {
	nom := a.Function.Name
	if !connus[nom] {
		nom = "inconnu" // Un nom inventé par le modèle ne crée pas une nouvelle série.
	}
	s := m.ouvrir("execute_tool "+nom, interne, m.racine.trace, m.racine.id, objet{"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": nom,
		"gen_ai.tool.type": "function", "gen_ai.tool.call.id": a.ID})
	var resultat objet
	defer func() {
		if contenu && resultat != nil {
			s.a["gen_ai.tool.call.result"] = nettoyer(resultat)
		}
		erreur = cmp.Or(sorte(err), erreur)
		m.t.mesurer("gen_ai.execute_tool.duration", s.finir(erreur), avecErreur(objet{"gen_ai.tool.name": nom}, erreur))
	}()
	var arguments any
	if json.Unmarshal([]byte(a.Function.Arguments), &arguments) != nil {
		resultat, erreur = objet{"erreur": "les arguments ne sont pas du JSON"}, "arguments"
	} else {
		if contenu {
			s.a["gen_ai.tool.call.arguments"] = nettoyer(arguments)
		}
		if nom == "inconnu" {
			resultat = objet{"erreur": "outil inconnu"}
		} else {
			r, err := poster(outils+"/outils/"+nom, arguments, 2*time.Minute, map[string]string{"traceparent": s.traceparent()})
			if err != nil {
				return "", "", err
			}
			defer r.Close()
			if err := json.NewDecoder(r).Decode(&resultat); err != nil {
				return "", "", err
			}
		}
		if _, rate := resultat["erreur"]; rate {
			erreur = "outil"
		}
	}
	octets, err := json.Marshal(resultat)
	return string(octets), erreur, err
}

func (m *mission) conduire() (etat, reponse string, err error) {
	r, err := poster(outils+"/outils", nil, 2*time.Minute, map[string]string{"traceparent": m.racine.traceparent()})
	if err != nil {
		return "", "", err
	}
	var contrats []objet
	err = json.NewDecoder(r).Decode(&contrats)
	r.Close()
	if err != nil {
		return "", "", err
	}
	connus := map[string]bool{}
	for _, c := range contrats {
		delete(c, "effet")
		if f, ok := c["function"].(objet); ok {
			connus[fmt.Sprint(f["name"])] = true
		}
	}
	messages := []message{{Role: "system", Content: m.regles.Consigne}, {Role: "user", Content: m.Tache}}
	erreurs, muets := 0, 0
	for m.tours < toursMax {
		rep, err := m.discuter(messages, append(slices.Clone(contrats), m.regles.Terminer))
		if err != nil {
			return "", "", err
		}
		messages = append(messages, rep)
		if len(rep.ToolCalls) == 0 {
			if muets++; muets == 3 {
				return "echec", "le modèle ne termine pas la mission", nil
			}
			messages = append(messages, message{Role: "user", Content: "Continue avec un outil, ou appelle « terminer »."})
			continue
		}
		for _, a := range rep.ToolCalls {
			if a.Function.Name == "terminer" {
				var fin struct {
					Issue       string `json:"issue"`
					CompteRendu string `json:"compte_rendu"`
				}
				if err := json.Unmarshal([]byte(a.Function.Arguments), &fin); err != nil {
					return "", "", err
				}
				return fin.Issue, fin.CompteRendu, nil
			}
			texte, erreur, err := m.agir(a, connus)
			if err != nil {
				return "", "", err
			}
			if erreurs++; erreur == "" {
				erreurs = 0
			}
			if erreurs == 3 {
				return "echec", "3 erreurs d'outil de suite", nil
			}
			messages = append(messages, message{Role: "tool", ToolCallID: a.ID, Content: texte})
		}
	}
	return "budget", fmt.Sprintf("%d tours", m.tours), nil
}

func (m *mission) traiter() objet {
	trace, parent := hasard(16), ""
	if r := contexte.FindStringSubmatch(m.Traceparent); r != nil && strings.Trim(r[1], "0") != "" && strings.Trim(r[2], "0") != "" {
		trace, parent = r[1], r[2]
	}
	m.racine = m.ouvrir("invoke_agent "+agentNom, interne, trace, parent, objet{"gen_ai.operation.name": "invoke_agent", "gen_ai.request.model": modele})
	etat, reponse, err := m.conduire()
	if err != nil {
		etat, reponse = "erreur", sorte(err)
	}
	m.clore(etat, reponse)
	return objet{"etat": etat, "reponse": reponse, "tours": m.tours, "jetons": m.entree + m.sortie, "cout": math.Round(m.cout*1e6) / 1e6, "trace": trace}
}

func (m *mission) clore(etat, reponse string) {
	rate, niveau, gravite := "", 9, "INFO"
	if slices.Contains([]string{"echec", "budget", "erreur"}, etat) {
		rate, niveau, gravite = etat, 13, "WARN"
	}
	duree := m.racine.finir(rate)
	suite := objet{"cursus.issue": etat, "cursus.tours": m.tours, "cursus.cout": m.cout}
	maps.Copy(m.racine.a, suite)
	maps.Copy(m.racine.a, objet{"gen_ai.usage.input_tokens": m.entree, "gen_ai.usage.output_tokens": m.sortie})
	if contenu {
		partie := func(texte string) []any { return []any{objet{"type": "text", "content": masquer(texte)}} }
		m.racine.a["gen_ai.input.messages"] = []any{objet{"role": "user", "parts": partie(m.Tache)}}
		m.racine.a["gen_ai.output.messages"] = []any{objet{"role": "assistant", "parts": partie(reponse), "finish_reason": "stop"}}
	}
	m.t.mesurer("gen_ai.invoke_agent.duration", duree, avecErreur(objet{"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": agentNom}, rate))
	// Le tri se fait à la fin, quand on sait : les échecs et les lenteurs restent toujours, le reste au tirage.
	tirage, _ := strconv.ParseUint(m.racine.trace[24:], 16, 32)
	gardee := rate != "" || duree >= lent || float64(tirage)/(1<<32) < echantillon
	suite["cursus.trace_gardee"] = gardee
	journal := objet{"timeUnixNano": nanos(m.racine.debut.Add(m.racine.duree)), "severityNumber": niveau, "severityText": gravite, "traceId": m.racine.trace,
		"spanId": m.racine.id, "body": objet{"stringValue": "mission terminée"}, "attributes": attributs(suite)}
	if !gardee {
		m.spans = nil
	}
	m.t.garder(m.spans, journal)
}

func main() {
	var regles consignes
	octets, err := os.ReadFile(os.Args[1])
	if err == nil {
		err = json.Unmarshal(octets, &regles)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	t := &telemetrie{debut: time.Now(), series: map[string]*serie{}}
	sortie := json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	entree := bufio.NewScanner(os.Stdin)
	entree.Buffer(nil, 1<<22)
	for entree.Scan() {
		m := &mission{regles: regles, t: t}
		if err := json.Unmarshal(entree.Bytes(), &m.demande); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
		sortie.Encode(m.traiter())
		t.envoyer() // Après la réponse : la personne n'attend pas nos mesures.
	}
	if t.perdus > 0 {
		fmt.Fprintf(os.Stderr, "{\"spans_perdus\": %d}\n", t.perdus)
	}
}
