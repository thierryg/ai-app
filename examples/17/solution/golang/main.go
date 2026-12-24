// Une équipe d'agents en A2A 1.0. « agent PORT » : un spécialiste qui lit des journaux. « superviseur » : il répartit et rassemble.
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

type objet = map[string]any

const (
	version    = "1.0"
	relaisMax  = 3
	gardees    = 500
	octetsMax  = 1 << 20
	typeErreur = "type.googleapis.com/google.rpc."
)

var (
	finis     = []string{"COMPLETED", "FAILED", "CANCELED", "REJECTED"}
	attentes  = []string{"INPUT_REQUIRED", "AUTH_REQUIRED"}
	consignes struct {
		Lecteur       string          `json:"lecteur"`
		SchemaRapport json.RawMessage `json:"schema_rapport"`
		Plan          string          `json:"plan"`
		Synthese      string          `json:"synthese"`
	}
	nom    = cmp.Or(os.Getenv("NOM"), "superviseur")
	client = &http.Client{Transport: &http.Transport{DisableKeepAlives: true}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
)

func identifiant() string {
	b := make([]byte, 16)
	rand.Read(b)
	b[6], b[8] = b[6]&0x0f|0x40, b[8]&0x3f|0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", b[:4], b[4:6], b[6:8], b[8:10], b[10:])
}

func envoyer(ctx context.Context, adresse string, corps any, entetes map[string]string, delai time.Duration, sortie any) (int, error) {
	ctx, fin := context.WithTimeout(ctx, delai)
	defer fin()
	methode, lecteur := "GET", io.Reader(nil)
	if corps != nil {
		octets, err := json.Marshal(corps)
		if err != nil {
			return 0, err
		}
		methode, lecteur = "POST", bytes.NewReader(octets)
	}
	q, err := http.NewRequestWithContext(ctx, methode, adresse, lecteur)
	if err != nil {
		return 0, err
	}
	q.Header.Set("Content-Type", "application/json")
	for k, v := range entetes {
		if v != "" {
			q.Header.Set(k, v)
		}
	}
	r, err := client.Do(q)
	if err != nil {
		return 0, err
	}
	defer r.Body.Close()
	return r.StatusCode, json.NewDecoder(io.LimitReader(r.Body, octetsMax)).Decode(sortie)
}

// modele rend la réponse et le nombre de jetons.
func modele(ctx context.Context, consigne, texte string, schema any) (string, int, error) {
	corps := objet{"model": cmp.Or(os.Getenv("LLM_MODEL"), "faux-llm-1"), "temperature": 0, "max_tokens": 600,
		"messages": []objet{{"role": "system", "content": consigne}, {"role": "user", "content": texte}}}
	if schema != nil {
		corps["response_format"] = objet{"type": "json_schema", "json_schema": objet{"name": "reponse", "strict": true, "schema": schema}}
	}
	autorisation := ""
	if cle := os.Getenv("LLM_API_KEY"); cle != "" {
		autorisation = "Bearer " + cle
	}
	var r struct {
		Choices []struct {
			FinishReason string `json:"finish_reason"`
			Message      struct{ Content string }
		}
		Usage struct {
			Total int `json:"total_tokens"`
		}
	}
	statut, err := envoyer(ctx, os.Getenv("LLM_BASE_URL")+"/chat/completions", corps, map[string]string{"Authorization": autorisation}, 5*time.Minute, &r)
	if err != nil {
		return "", 0, err
	}
	if statut != 200 || len(r.Choices) == 0 || r.Choices[0].FinishReason != "stop" {
		return "", 0, errors.New("réponse du modèle inutilisable")
	}
	return r.Choices[0].Message.Content, r.Usage.Total, nil
}

// ---------------- Le protocole, en types ----------------

type partie struct {
	Text      string          `json:"text,omitempty"`
	Data      json.RawMessage `json:"data,omitempty"`
	Raw       *string         `json:"raw,omitempty"`
	URL       *string         `json:"url,omitempty"`
	MediaType string          `json:"mediaType,omitempty"`
}
type message struct {
	MessageID string   `json:"messageId"`
	Role      string   `json:"role"`
	Parts     []partie `json:"parts"`
	TaskID    string   `json:"taskId,omitempty"`
	ContextID string   `json:"contextId,omitempty"`
	Metadata  *struct {
		Trajet []string `json:"trajet"`
	} `json:"metadata,omitempty"`
}
type artefact struct {
	ID       string         `json:"artifactId"`
	Nom      string         `json:"name,omitempty"`
	Parts    []partie       `json:"parts"`
	Metadata map[string]int `json:"metadata,omitempty"`
}
type statut struct {
	State     string   `json:"state"`
	Timestamp string   `json:"timestamp,omitempty"`
	Message   *message `json:"message,omitempty"`
}
type vue struct {
	ID        string     `json:"id"`
	ContextID string     `json:"contextId"`
	Status    statut     `json:"status"`
	Artifacts []artefact `json:"artifacts,omitempty"`
}
type rapport struct {
	Service string  `json:"service"`
	Cause   string  `json:"cause"`
	Heure   *string `json:"heure"`
	Preuve  *string `json:"preuve"`
}
type erreur struct {
	Code    int     `json:"code"`
	Message string  `json:"message"`
	Data    []objet `json:"data,omitempty"`
}

func (e *erreur) Error() string { return e.Message }

func refuser(code int, texte, raison string) *erreur {
	return &erreur{code, texte, []objet{{"@type": typeErreur + "ErrorInfo", "reason": raison, "domain": "a2a-protocol.org"}}}
}
func invalide(champ, texte string) *erreur {
	return &erreur{-32602, texte, []objet{{"@type": typeErreur + "BadRequest", "fieldViolations": []objet{{"field": champ, "description": texte}}}}}
}

// ---------------- Le spécialiste ----------------

type tache struct {
	id, qui, contexte, etat, texte, date string
	numero                               int
	resultat                             *artefact
	stable                               chan struct{} // Fermé quand la tâche est finie ou attend une réponse.
	vie                                  context.Context
	couper                               context.CancelFunc
}

type specialiste struct {
	sync.Mutex // Protège tout ce qui suit.
	taches     map[string]*tache
	messages   map[[2]string]*tache
	numero     int
	places     chan struct{}
}

func journaux() []string {
	fichiers, _ := filepath.Glob(filepath.Join(os.Getenv("JOURNAUX"), "*.log"))
	noms := []string{}
	for _, f := range fichiers {
		if i, err := os.Lstat(f); err == nil && i.Mode().IsRegular() {
			noms = append(noms, strings.TrimSuffix(filepath.Base(f), ".log"))
		}
	}
	return noms
}

func carte(adresse string) objet {
	services, etiquettes, exemples := journaux(), []string{}, []string{}
	for _, s := range services {
		etiquettes = append(etiquettes, "service:"+s)
	}
	if len(services) > 0 {
		exemples = append(exemples, fmt.Sprintf(`{"service": %q}`, services[0]))
	}
	return objet{"name": nom, "description": "Lit les journaux de : " + strings.Join(services, ", ") + ". Rend la cause d'une panne, avec sa preuve. Ne répare rien.", "version": "1.0.0",
		"supportedInterfaces": []objet{{"url": adresse, "protocolBinding": "JSONRPC", "protocolVersion": version}},
		"capabilities":        objet{"streaming": false, "pushNotifications": false}, "defaultInputModes": []string{"application/json", "text/plain"}, "defaultOutputModes": []string{"application/json"},
		"securitySchemes": objet{"jeton": objet{"httpAuthSecurityScheme": objet{"scheme": "Bearer"}}}, "securityRequirements": []objet{{"schemes": objet{"jeton": objet{"list": []string{}}}}},
		"skills": []objet{{"id": "enqueter", "name": "Enquêter sur un service", "description": "Cherche la cause d'une panne dans un journal.", "tags": etiquettes, "examples": exemples}}}
}

func (s *specialiste) passer(t *tache, etat, texte string) {
	s.numero++
	t.etat, t.texte, t.numero, t.date = etat, texte, s.numero, time.Now().UTC().Format("2006-01-02T15:04:05.000Z")
	if slices.Contains(finis, etat) || slices.Contains(attentes, etat) {
		close(t.stable)
	}
}

func (t *tache) vue(avecArtefacts bool) vue {
	v := vue{ID: t.id, ContextID: t.contexte, Status: statut{State: "TASK_STATE_" + t.etat, Timestamp: t.date}}
	if t.texte != "" {
		v.Status.Message = &message{MessageID: identifiant(), Role: "ROLE_AGENT", TaskID: t.id, ContextID: t.contexte, Parts: []partie{{Text: t.texte}}}
	}
	if avecArtefacts && t.resultat != nil {
		v.Artifacts = []artefact{*t.resultat}
	}
	return v
}

func (s *specialiste) travailler(t *tache, service string) {
	s.places <- struct{}{}
	defer func() { <-s.places }()
	s.Lock()
	if t.etat != "SUBMITTED" {
		s.Unlock()
		return
	}
	s.passer(t, "WORKING", "")
	s.Unlock()
	r, jetons, err := enqueter(t.vie, service)
	s.Lock()
	defer s.Unlock()
	if t.etat != "WORKING" { // Annulée pendant le travail : le résultat arrive trop tard, on le jette.
		return
	}
	var constat *erreur
	switch {
	case err == nil:
		donnees, _ := json.Marshal(r)
		t.resultat = &artefact{"rapport", "rapport", []partie{{Data: donnees, MediaType: "application/json"}}, map[string]int{"jetons": jetons}}
		s.passer(t, "COMPLETED", "")
	case errors.As(err, &constat):
		s.passer(t, "FAILED", constat.Message)
	default:
		s.passer(t, "FAILED", "le modèle ne répond pas")
	}
}

func enqueter(ctx context.Context, service string) (*rapport, int, error) {
	contenu, err := os.ReadFile(filepath.Join(os.Getenv("JOURNAUX"), service+".log"))
	if err != nil {
		return nil, 0, err
	}
	lignes, total, remarque := strings.Split(strings.TrimRight(string(contenu), "\n"), "\n"), 0, ""
	numerotees := make([]string, len(lignes))
	for n, x := range lignes {
		numerotees[n] = fmt.Sprintf("%d| %s", n+1, x)
	}
	for range 2 {
		texte, jetons, err := modele(ctx, consignes.Lecteur, "### "+service+"\n"+strings.Join(numerotees, "\n")+"\n\nQuelle est la cause ?"+remarque, consignes.SchemaRapport)
		if err != nil {
			return nil, 0, err
		}
		var r struct {
			Ligne int
			Cause string
		}
		if err := json.Unmarshal([]byte(texte), &r); err != nil {
			return nil, 0, err
		}
		total += jetons
		if r.Cause == "aucune" {
			return &rapport{Service: service, Cause: "aucune"}, total, nil
		}
		if r.Ligne >= 1 && r.Ligne <= len(lignes) { // Le modèle montre une ligne, le programme la recopie : rien ne s'invente.
			preuve := lignes[r.Ligne-1]
			heure, _, _ := strings.Cut(preuve, " ")
			return &rapport{service, r.Cause, &heure, &preuve}, total, nil
		}
		remarque = fmt.Sprintf(" Le numéro de ligne va de 1 à %d.", len(lignes))
	}
	return nil, 0, &erreur{Message: "aucune preuve : la ligne citée n'existe pas"}
}

func (s *specialiste) mienne(id, qui string) (*tache, error) {
	if t := s.taches[id]; t != nil && t.qui == qui {
		return t, nil
	}
	return nil, refuser(-32001, "tâche inconnue", "TASK_NOT_FOUND") // « Pas à vous » et « n'existe pas » : la même réponse.
}

func (s *specialiste) envoyer(ctx context.Context, brut json.RawMessage, qui string) (any, error) {
	var p struct {
		Message       *message
		Configuration struct{ ReturnImmediately bool }
	}
	if err := json.Unmarshal(brut, &p); err != nil {
		return nil, invalide("message", "message illisible")
	}
	m := p.Message
	switch {
	case m == nil || m.MessageID == "":
		return nil, invalide("message.messageId", "message.messageId est obligatoire")
	case m.Role != "ROLE_USER":
		return nil, invalide("message.role", "message.role doit valoir ROLE_USER")
	case len(m.Parts) == 0:
		return nil, invalide("message.parts", "message.parts doit contenir au moins une partie")
	}
	for _, x := range m.Parts {
		if x.Raw != nil || x.URL != nil {
			return nil, refuser(-32005, "cet agent lit du texte et du JSON, pas des fichiers", "CONTENT_TYPE_NOT_SUPPORTED")
		}
	}
	s.Lock()
	cle := [2]string{qui, m.MessageID}
	t := s.messages[cle] // Le même message, renvoyé après une coupure : la même tâche.
	if t == nil {
		var err error
		if t, err = s.accueillir(m, qui); err != nil {
			s.Unlock()
			return nil, err
		}
		s.messages[cle] = t
		s.oublier()
	}
	stable := t.stable
	s.Unlock()
	if !p.Configuration.ReturnImmediately {
		select {
		case <-stable:
		case <-ctx.Done():
			return nil, ctx.Err()
		}
	}
	s.Lock()
	defer s.Unlock()
	return objet{"task": t.vue(true)}, nil
}

var separateurs = regexp.MustCompile(`[\s.,?]+`)

func (s *specialiste) accueillir(m *message, qui string) (*tache, error) {
	var t *tache
	if m.TaskID != "" {
		var err error
		if t, err = s.mienne(m.TaskID, qui); err != nil {
			return nil, err
		}
		if m.ContextID != "" && m.ContextID != t.contexte {
			return nil, invalide("message.contextId", "contextId ne correspond pas à cette tâche")
		}
		if t.etat != "INPUT_REQUIRED" {
			return nil, refuser(-32004, "cette tâche n'attend pas de message", "UNSUPPORTED_OPERATION")
		}
		t.stable = make(chan struct{})
	} else {
		t = &tache{id: identifiant(), qui: qui, contexte: cmp.Or(m.ContextID, identifiant()), stable: make(chan struct{})}
		t.vie, t.couper = context.WithCancel(context.Background())
		s.taches[t.id] = t
	}
	if m.Metadata != nil && (slices.Contains(m.Metadata.Trajet, nom) || len(m.Metadata.Trajet) > relaisMax) { // Je l'ai déjà eue en main : la reprendre serait tourner en rond.
		s.passer(t, "REJECTED", "boucle de délégation : "+strings.Join(m.Metadata.Trajet, " → "))
		return t, nil
	}
	connus, service, texte := journaux(), "", ""
	for _, x := range m.Parts {
		var d struct{ Service string }
		if service == "" && json.Unmarshal(x.Data, &d) == nil {
			service = d.Service
		}
		texte += " " + strings.ToLower(x.Text)
	}
	if service == "" {
		mots := separateurs.Split(texte, -1)
		if nommes := slices.DeleteFunc(slices.Clone(connus), func(c string) bool { return !slices.Contains(mots, c) }); len(nommes) == 1 {
			service = nommes[0]
		}
	}
	switch {
	case service == "":
		s.passer(t, "INPUT_REQUIRED", "Quel service ? Je connais : "+strings.Join(connus, ", "))
	case !slices.Contains(connus, service):
		s.passer(t, "REJECTED", "service inconnu. Je connais : "+strings.Join(connus, ", "))
	default:
		s.passer(t, "SUBMITTED", "")
		go s.travailler(t, service)
	}
	return t, nil
}

func (s *specialiste) triees(garder func(*tache) bool) []*tache {
	choix := []*tache{}
	for _, t := range s.taches {
		if garder(t) {
			choix = append(choix, t)
		}
	}
	slices.SortFunc(choix, func(a, b *tache) int { return b.numero - a.numero })
	return choix
}

func (s *specialiste) oublier() {
	finies := s.triees(func(t *tache) bool { return slices.Contains(finis, t.etat) })
	for i := len(finies) - 1; i >= 0 && len(s.taches) > gardees; i-- {
		delete(s.taches, finies[i].id)
		for cle, t := range s.messages {
			if t == finies[i] {
				delete(s.messages, cle)
			}
		}
	}
}

func (s *specialiste) annuler(id, qui string) (any, error) {
	s.Lock()
	defer s.Unlock()
	t, err := s.mienne(id, qui)
	if err != nil {
		return nil, err
	}
	if slices.Contains(finis, t.etat) {
		return nil, refuser(-32002, "cette tâche est terminée", "TASK_NOT_CANCELABLE")
	}
	if slices.Contains(attentes, t.etat) {
		t.stable = make(chan struct{})
	}
	s.passer(t, "CANCELED", "")
	t.couper() // Couper l'appel au modèle : sinon il calcule, et se paie, pour rien.
	return t.vue(true), nil
}

func (s *specialiste) lister(brut json.RawMessage, qui string) (any, error) {
	p := struct {
		PageSize                     *int
		PageToken, ContextID, Status string
		IncludeArtifacts             bool
	}{}
	if err := json.Unmarshal(brut, &p); err != nil {
		return nil, invalide("params", "paramètres illisibles")
	}
	taille, avant := 50, int(^uint(0)>>1)
	if p.PageSize != nil {
		taille = *p.PageSize
	}
	if taille < 1 || taille > 100 {
		return nil, invalide("pageSize", "pageSize va de 1 à 100")
	}
	if p.PageToken != "" {
		var err error
		if avant, err = strconv.Atoi(p.PageToken); err != nil {
			return nil, invalide("pageToken", "pageToken inconnu")
		}
	}
	s.Lock()
	defer s.Unlock()
	choix := s.triees(func(t *tache) bool {
		return t.qui == qui && (p.ContextID == "" || p.ContextID == t.contexte) && (p.Status == "" || p.Status == "TASK_STATE_UNSPECIFIED" || p.Status == "TASK_STATE_"+t.etat)
	})
	total, page, suite := len(choix), []vue{}, ""
	choix = slices.DeleteFunc(choix, func(t *tache) bool { return t.numero >= avant })
	for i, t := range choix {
		if i == taille {
			suite = strconv.Itoa(choix[i-1].numero)
			break
		}
		page = append(page, t.vue(p.IncludeArtifacts))
	}
	return objet{"tasks": page, "totalSize": total, "pageSize": len(page), "nextPageToken": suite}, nil
}

func (s *specialiste) traiter(ctx context.Context, octets []byte, vers, qui string) objet {
	var d struct {
		Jsonrpc, Method string
		ID              any
		Params          json.RawMessage
	}
	reponse := objet{"jsonrpc": "2.0", "id": nil}
	if !json.Valid(octets) {
		reponse["error"] = erreur{Code: -32700, Message: "JSON illisible"}
		return reponse
	}
	err := json.Unmarshal(octets, &d)
	_, texte := d.ID.(string)
	_, nombre := d.ID.(float64)
	if err != nil || d.Jsonrpc != "2.0" || d.Method == "" || !texte && !nombre {
		reponse["error"] = erreur{Code: -32600, Message: "demande JSON-RPC attendue"}
		return reponse
	}
	reponse["id"] = d.ID
	if len(d.Params) == 0 {
		d.Params = json.RawMessage("{}")
	}
	resultat, err := s.appeler(ctx, d.Method, d.Params, vers, qui)
	var connue *erreur
	switch {
	case err == nil:
		reponse["result"] = resultat
	case errors.As(err, &connue):
		reponse["error"] = connue
	default:
		reponse["error"] = erreur{Code: -32603, Message: "erreur interne"}
	}
	return reponse
}

func (s *specialiste) appeler(ctx context.Context, methode string, params json.RawMessage, vers, qui string) (any, error) {
	if params[0] != '{' {
		return nil, invalide("params", "params doit être un objet")
	}
	if vers != version { // Sans en-tête, la norme impose de lire « 0.3 ».
		return nil, refuser(-32009, "version "+cmp.Or(vers, "0.3")+" non prise en charge ; cet agent parle : "+version, "VERSION_NOT_SUPPORTED")
	}
	var cible struct{ ID string }
	json.Unmarshal(params, &cible)
	switch methode {
	case "SendMessage":
		return s.envoyer(ctx, params, qui)
	case "GetTask":
		s.Lock()
		defer s.Unlock()
		t, err := s.mienne(cible.ID, qui)
		if err != nil {
			return nil, err
		}
		return t.vue(true), nil
	case "CancelTask":
		return s.annuler(cible.ID, qui)
	case "ListTasks":
		return s.lister(params, qui)
	case "SendStreamingMessage", "SubscribeToTask", "GetExtendedAgentCard":
		return nil, refuser(-32004, "la carte de cet agent n'annonce pas cette capacité", "UNSUPPORTED_OPERATION")
	}
	if strings.HasSuffix(strings.TrimSuffix(methode, "s"), "TaskPushNotificationConfig") {
		return nil, refuser(-32003, "cet agent n'envoie pas de notification", "PUSH_NOTIFICATION_NOT_SUPPORTED")
	}
	return nil, &erreur{Code: -32601, Message: "méthode inconnue"}
}

func servir(port string) error {
	places, err := strconv.Atoi(cmp.Or(os.Getenv("PLACES"), "2"))
	if err != nil {
		return err
	}
	jetons := map[string]string{}
	if err := json.Unmarshal([]byte(os.Getenv("JETONS")), &jetons); err != nil {
		return err
	}
	s := &specialiste{taches: map[string]*tache{}, messages: map[[2]string]*tache{}, places: make(chan struct{}, places)}
	adresse := cmp.Or(os.Getenv("URL_PUBLIQUE"), "http://127.0.0.1:"+port+"/a2a")
	rendre := func(w http.ResponseWriter, code int, o any) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(code)
		json.NewEncoder(w).Encode(o)
	}
	http.HandleFunc("GET /.well-known/agent-card.json", func(w http.ResponseWriter, q *http.Request) { // Publique : elle dit comment s'identifier, pas les secrets.
		c := carte(adresse)
		octets, _ := json.Marshal(c)
		marque := fmt.Sprintf("%q", fmt.Sprintf("%x", sha256.Sum256(octets))[:16])
		if q.Header.Get("If-None-Match") == marque {
			w.WriteHeader(304)
			return
		}
		w.Header().Set("Cache-Control", "max-age=60")
		w.Header().Set("ETag", marque)
		rendre(w, 200, c)
	})
	http.HandleFunc("POST /a2a", func(w http.ResponseWriter, q *http.Request) {
		genre, jeton, _ := strings.Cut(q.Header.Get("Authorization"), " ")
		qui := jetons[jeton]
		if !strings.EqualFold(genre, "bearer") || qui == "" {
			w.Header().Set("WWW-Authenticate", "Bearer")
			rendre(w, 401, objet{"erreur": "jeton attendu"})
			return
		}
		octets, err := io.ReadAll(http.MaxBytesReader(w, q.Body, octetsMax))
		if err != nil {
			rendre(w, 413, objet{"erreur": "corps trop long"})
			return
		}
		rendre(w, 200, s.traiter(q.Context(), octets, strings.TrimSpace(q.Header.Get("A2A-Version")), qui))
	})
	serveur := &http.Server{Addr: cmp.Or(os.Getenv("ADRESSE"), "127.0.0.1") + ":" + port, ReadTimeout: 30 * time.Second}
	return serveur.ListenAndServe()
}

// ---------------- Le superviseur ----------------

type refus string

func (r refus) Error() string { return string(r) }

func raisonDe(err error) string {
	var r refus
	if errors.As(err, &r) {
		return string(r)
	}
	return "agent injoignable"
}

type agent struct {
	nom, url string
	services []string
}

// decouvrir rend l'adresse où parler, et les services connus. Une carte est un texte écrit par un autre : on la contrôle.
func decouvrir(base string) (*agent, error) {
	var c struct {
		Name                string
		SupportedInterfaces []struct{ URL, ProtocolBinding, ProtocolVersion string }
		Skills              []struct{ Tags []string }
	}
	code, err := envoyer(context.Background(), base+"/.well-known/agent-card.json", nil, nil, 5*time.Second, &c)
	if err != nil {
		return nil, err
	}
	for _, i := range c.SupportedInterfaces {
		if code != 200 || i.ProtocolBinding != "JSONRPC" || i.ProtocolVersion != version {
			continue
		}
		ici, err1 := url.Parse(base)
		la, err2 := url.Parse(i.URL)
		if err1 != nil || err2 != nil || ici.Scheme != la.Scheme || ici.Host != la.Host {
			return nil, refus("la carte désigne une autre machine") // Sinon, notre jeton partirait chez un inconnu.
		}
		a := &agent{nom: c.Name, url: i.URL}
		for _, s := range c.Skills {
			for _, t := range s.Tags {
				if service, ok := strings.CutPrefix(t, "service:"); ok {
					a.services = append(a.services, service)
				}
			}
		}
		return a, nil
	}
	return nil, refus("aucune interface JSON-RPC 1.0")
}

type demande struct {
	Demande  string
	Services []string
	Delai    float64
}

type suivi struct {
	Service  string `json:"service,omitempty"`
	Agent    string `json:"agent"`
	Resultat string `json:"resultat"`
	Ms       *int64 `json:"ms,omitempty"`
}

type superviseur struct {
	demande
	sync.Mutex
	fin    time.Time
	jetons int
	suivi  []suivi
}

func appeler[T any](adresse, methode string, params any) (sortie T, err error) {
	r := struct {
		Result *T
		Error  *erreur
	}{}
	corps := objet{"jsonrpc": "2.0", "id": 1, "method": methode, "params": params}
	code, err := envoyer(context.Background(), adresse, corps, map[string]string{"Authorization": "Bearer " + os.Getenv("JETON"), "A2A-Version": version}, 10*time.Second, &r)
	switch {
	case err != nil:
		return sortie, err
	case r.Error != nil:
		return sortie, refus(r.Error.Message)
	case code != 200 || r.Result == nil:
		return sortie, refus(fmt.Sprintf("statut %d", code))
	}
	return *r.Result, nil
}

func (s *superviseur) deleguer(a agent, service string) (*rapport, error) {
	donnees, _ := json.Marshal(objet{"service": service})
	m := objet{"messageId": identifiant(), "role": "ROLE_USER", "parts": []partie{{Data: donnees, MediaType: "application/json"}}, "metadata": objet{"trajet": []string{nom}}}
	envoi := objet{"message": m, "configuration": objet{"returnImmediately": true}}
	type creee struct{ Task vue }
	c, err := appeler[creee](a.url, "SendMessage", envoi)
	var r refus
	if err != nil && !errors.As(err, &r) {
		c, err = appeler[creee](a.url, "SendMessage", envoi) // Même messageId au second essai : la tâche n'existera pas deux fois.
	}
	if err != nil {
		return nil, err
	}
	t, attente := c.Task, 50*time.Millisecond
	for {
		etat := strings.TrimPrefix(t.Status.State, "TASK_STATE_")
		if slices.Contains(finis, etat) || slices.Contains(attentes, etat) {
			break
		}
		if !time.Now().Before(s.fin) {
			if _, err := appeler[vue](a.url, "CancelTask", objet{"id": t.ID}); err != nil {
				return nil, err
			}
			return nil, refus("délai dépassé, tâche annulée")
		}
		time.Sleep(attente)
		attente = min(attente*3/2, time.Second)
		if t, err = appeler[vue](a.url, "GetTask", objet{"id": t.ID}); err != nil {
			return nil, err
		}
	}
	if t.Status.State != "TASK_STATE_COMPLETED" {
		if m := t.Status.Message; m != nil && len(m.Parts) > 0 && m.Parts[0].Text != "" {
			return nil, refus(m.Parts[0].Text)
		}
		return nil, refus(t.Status.State)
	}
	if len(t.Artifacts) == 0 || len(t.Artifacts[0].Parts) == 0 {
		return nil, refus("tâche terminée sans rapport")
	}
	s.Lock()
	s.jetons += t.Artifacts[0].Metadata["jetons"]
	s.Unlock()
	rendu := &rapport{}
	return rendu, json.Unmarshal(t.Artifacts[0].Parts[0].Data, rendu)
}

// confier essaie chaque agent capable, l'un après l'autre.
func (s *superviseur) confier(service string, agents []agent) (*rapport, string) {
	raison := "aucun agent ne connaît ce service"
	for _, a := range agents {
		if !slices.Contains(a.services, service) {
			continue
		}
		debut := time.Now()
		r, err := s.deleguer(a, service)
		if err == nil && r.Service != service {
			err = refus("rapport d'un autre service")
		}
		raison = "rapport reçu"
		if err != nil {
			raison = raisonDe(err)
		}
		ms := time.Since(debut).Milliseconds()
		s.Lock()
		s.suivi = append(s.suivi, suivi{service, a.nom, raison, &ms})
		s.Unlock()
		if err == nil {
			return r, ""
		}
		if !time.Now().Before(s.fin) {
			break
		}
	}
	return nil, raison
}

func (s *superviseur) planifier(connus []string) []string {
	if len(connus) == 0 {
		return connus
	}
	schema := objet{"type": "object", "additionalProperties": false, "required": []string{"services"}, "properties": objet{"services": objet{"type": "array", "items": objet{"type": "string", "enum": connus}}}}
	texte, jetons, err := modele(context.Background(), consignes.Plan, "Services : "+strings.Join(connus, ", ")+"\nDemande : "+s.Demande, schema)
	s.jetons += jetons
	var plan struct{ Services []string }
	if err == nil && json.Unmarshal([]byte(texte), &plan) == nil {
		if choisis := slices.DeleteFunc(slices.Clone(connus), func(c string) bool { return !slices.Contains(plan.Services, c) }); len(choisis) > 0 {
			return choisis
		}
	}
	return connus // Un plan vide ou perdu : on examine tout.
}

func conduire(d demande) objet {
	s := &superviseur{demande: d, fin: time.Now().Add(time.Duration(cmp.Or(d.Delai, 60) * float64(time.Second))), suivi: []suivi{}}
	var adresses []string
	json.Unmarshal([]byte(os.Getenv("AGENTS")), &adresses)
	trouves := make([]*agent, len(adresses))
	var groupe sync.WaitGroup
	for i, base := range adresses {
		groupe.Go(func() {
			a, err := decouvrir(base)
			if err != nil {
				s.Lock()
				s.suivi = append(s.suivi, suivi{Agent: base, Resultat: raisonDe(err)})
				s.Unlock()
				return
			}
			trouves[i] = a
		})
	}
	groupe.Wait()
	agents, connus := []agent{}, []string{}
	for _, a := range trouves {
		if a != nil {
			agents, connus = append(agents, *a), append(connus, a.services...)
		}
	}
	slices.Sort(connus)
	services := d.Services
	if services == nil {
		services = s.planifier(slices.Compact(connus))
	}
	rapports, manquants := map[string]*rapport{}, map[string]string{}
	for _, service := range services {
		groupe.Go(func() {
			r, raison := s.confier(service, agents)
			s.Lock()
			defer s.Unlock()
			if r != nil {
				rapports[service] = r
			} else {
				manquants[service] = raison
			}
		})
	}
	groupe.Wait()

	slices.Sort(services)
	var premiere *string
	faits, absents, heure := []string{}, []string{}, ""
	for _, service := range services {
		r := rapports[service]
		if r == nil {
			absents = append(absents, service)
			continue
		}
		fait := service + " : " + r.Cause
		if r.Heure != nil {
			fait += " depuis " + *r.Heure
			if r.Cause != "aucune" && r.Cause != "dependance" && (premiere == nil || *r.Heure < heure) { // Comparer des heures n'est pas un travail de modèle.
				premiere, heure = &r.Service, *r.Heure
			}
		}
		faits = append(faits, fait)
	}
	etat, sans, nommee := "complet", "", "inconnue"
	if len(absents) > 0 {
		etat, sans = "partiel", "Sans rapport : "+strings.Join(absents, ", ")+"."
	}
	if len(faits) == 0 {
		etat = "echec"
	}
	if premiere != nil {
		nommee = *premiere
	}
	texte, jetons := "", 0
	if len(faits) > 0 { // Rien à résumer ? Un modèle inventerait.
		var err error
		texte, jetons, err = modele(context.Background(), consignes.Synthese, "Demande : "+cmp.Or(d.Demande, "bilan de la nuit")+"\nRapports :\n"+strings.Join(faits, "\n")+"\nPremière panne : "+nommee+"\n"+sans, nil)
		if err != nil {
			texte = strings.Join(faits, " ; ") // Sans modèle, les faits suffisent.
		}
	}
	return objet{"etat": etat, "premiere": premiere, "rapports": rapports, "manquants": manquants, "jetons": s.jetons + jetons, "suivi": s.suivi,
		"reponse": strings.TrimSpace(strings.TrimSpace(texte) + " " + sans)} // Le manque est écrit par le programme : le modèle pourrait l'oublier.
}

func principal() error {
	contenu, err := os.ReadFile(os.Getenv("CONSIGNES"))
	if err != nil {
		return err
	}
	if err := json.Unmarshal(contenu, &consignes); err != nil {
		return err
	}
	if len(os.Args) > 2 && os.Args[1] == "agent" {
		return servir(os.Args[2])
	}
	lignes, sortie := bufio.NewScanner(os.Stdin), json.NewEncoder(os.Stdout)
	lignes.Buffer(nil, octetsMax)
	sortie.SetEscapeHTML(false)
	for lignes.Scan() {
		var d demande
		if err := json.Unmarshal(lignes.Bytes(), &d); err != nil {
			return err
		}
		if err := sortie.Encode(conduire(d)); err != nil {
			return err
		}
	}
	return lignes.Err()
}

func main() {
	if err := principal(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
