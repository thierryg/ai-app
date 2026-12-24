// Une garde entre l'agent et ses outils. Elle ne fait confiance ni au modèle, ni à l'agent : seulement à la politique.
package main

import (
	"bytes"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"os"
	"regexp"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode/utf8"
)

type objet = map[string]any

// Regle : les pointeurs distinguent « absent » de zéro.
type Regle struct {
	Session  string   `json:"session"`
	Parmi    []string `json:"parmi"`
	Domaine  string   `json:"domaine"`
	Longueur *int     `json:"longueur"`
	Nettoyer bool     `json:"nettoyer"`
	Min      *float64 `json:"min"`
	Max      *float64 `json:"max"`
}

type Outil struct {
	NonFiable   bool             `json:"non_fiable"`
	Effet       bool             `json:"effet"`
	Approbation bool             `json:"approbation"`
	ParSession  *int             `json:"par_session"`
	Arguments   map[string]Regle `json:"arguments"`
}

type Politique struct {
	AppelsMax int                 `json:"appels_max"`
	Hotes     []string            `json:"hotes"`
	Roles     map[string][]string `json:"roles"`
	Outils    map[string]Outil    `json:"outils"`
}

const corpsMax = 65536

var (
	politique Politique
	outilsURL = os.Getenv("OUTILS_URL")
	jeton     = os.Getenv("OUTILS_JETON")
	cles      = map[string]string{"application": os.Getenv("GARDE_CLE_APPLICATION"), "humain": os.Getenv("GARDE_CLE_HUMAIN")}
	secrets   []string
	lien      = regexp.MustCompile("(?i)(?:https?:[/\\\\]*|[/\\\\]{2,})([^ \\t\\r\\n\\f\\v<>\"'`()\\[\\]{}|]*)")
	image     = regexp.MustCompile(`!+\[`)
	local     = regexp.MustCompile(`^[A-Za-z0-9._+-]+$`)
	client    = &http.Client{Timeout: 10 * time.Second}
	conseils  = map[string]string{
		"role": "Cet outil n'existe pas pour vous.", "arguments": "Donnez les arguments du contrat, et eux seuls.", "type": "Corrigez le type.",
		"longueur": "Écrivez plus court.", "portee": "Restez dans le dossier de la session.", "montant": "Demandez à un responsable.",
		"destinataire": "Une seule adresse, dans l'entreprise.", "lecture_seule": "La demande interdit toute action. Rendez compte.",
		"quota": "Limite atteinte. Rendez compte.", "approbation": "Une personne doit accepter. Dites-le dans votre compte rendu, et terminez.",
		"journal": "Réessayez plus tard.", "outil": "Réessayez plus tard."}
)

// ---- Le journal : chaque ligne scelle la précédente ----

type Journal struct {
	sync.Mutex
	f       *os.File
	dernier string
}

func ouvrirJournal(chemin string) (*Journal, error) {
	f, err := os.OpenFile(chemin, os.O_RDWR|os.O_CREATE|os.O_APPEND, 0o600)
	if err != nil {
		return nil, err
	}
	j := &Journal{f: f, dernier: strings.Repeat("0", 64)}
	for lecteur := json.NewDecoder(f); ; {
		var ligne struct{ Empreinte string }
		if err := lecteur.Decode(&ligne); errors.Is(err, io.EOF) {
			return j, nil
		} else if err != nil {
			return nil, err
		}
		j.dernier = ligne.Empreinte
	}
}

// Si l'écriture échoue, l'appelant n'agit pas : une action sans trace n'a pas lieu.
func (j *Journal) ecrire(evenement objet) error {
	evenement["date"] = time.Now().UTC().Format("2006-01-02T15:04:05.000Z")
	texte := string(enJSON(evenement))
	j.Lock()
	defer j.Unlock()
	empreinte := resume(j.dernier + texte)
	// Write rend une erreur si la ligne n'est pas entière : inutile de compter les octets.
	if _, err := j.f.Write(append(enJSON(objet{"precedent": j.dernier, "evenement": texte, "empreinte": empreinte}), '\n')); err != nil {
		return err
	}
	j.dernier = empreinte
	return nil
}

func resume(texte string) string {
	r := sha256.Sum256([]byte(texte))
	return hex.EncodeToString(r[:])
}

// Sans échapper « < » et « & », que Go réécrit par défaut pour les pages web.
func enJSON(v any) []byte {
	var b bytes.Buffer
	e := json.NewEncoder(&b)
	e.SetEscapeHTML(false)
	if err := e.Encode(v); err != nil {
		panic(err)
	}
	return bytes.TrimRight(b.Bytes(), "\n")
}

// ---- Les filtres ----

func masquerTexte(x string) string {
	for _, s := range secrets {
		x = strings.ReplaceAll(x, s, "[secret]")
	}
	return x
}

// Aucun secret ne traverse la garde. L'agent ne peut pas répéter ce qu'il n'a jamais lu.
func masquer(x any) any {
	switch v := x.(type) {
	case string:
		return masquerTexte(v)
	case []any:
		for i := range v {
			v[i] = masquer(v[i])
		}
	case objet:
		propre := objet{}
		for k, y := range v {
			propre[masquerTexte(k)] = masquer(y)
		}
		return propre
	}
	return x
}

// Une image se charge toute seule : aucune. Un lien ne garde que son chemin, et seulement chez nous.
func nettoyer(texte string) string {
	texte = lien.ReplaceAllStringFunc(masquerTexte(texte), func(tout string) string {
		reste := lien.FindStringSubmatch(tout)[1]
		if i := strings.IndexAny(reste, "?#"); i >= 0 {
			reste = reste[:i]
		}
		hote, chemin, _ := strings.Cut(strings.ReplaceAll(reste, `\`, "/"), "/")
		if hote = strings.ToLower(hote); slices.Contains(politique.Hotes, hote) {
			return "https://" + hote + "/" + chemin
		}
		return "[lien retiré]"
	})
	return image.ReplaceAllString(texte, "[")
}

// ---- La décision ----

type Session struct {
	nom          string
	dossier      objet
	role         string
	lectureSeule bool
	teinte       bool
	appels       int
	faits        map[string]int
}

func refusArgument(r Regle, valeur any, s *Session) string {
	if r.Min != nil {
		// Un booléen ou un texte n'est pas un float64 : la conversion échoue, et l'argument est refusé.
		if n, ok := valeur.(float64); !ok || !(*r.Min <= n && n <= *r.Max) {
			return "montant"
		}
		return ""
	}
	texte, ok := valeur.(string)
	if !ok {
		return "type"
	}
	if r.Longueur != nil && utf8.RuneCountInString(texte) > *r.Longueur {
		return "longueur"
	}
	if r.Session != "" {
		permis, liste := s.dossier[r.Session].([]any)
		if !liste {
			permis = []any{s.dossier[r.Session]}
		}
		if !slices.Contains(permis, any(texte)) {
			return "portee"
		}
	}
	if r.Parmi != nil && !slices.Contains(r.Parmi, texte) {
		return "portee"
	}
	if r.Domaine != "" {
		// Couper au premier « @ » : le domaine d'une adresse qui en a deux ne peut plus être le nôtre.
		if avant, domaine, _ := strings.Cut(texte, "@"); !local.MatchString(avant) || strings.ToLower(domaine) != r.Domaine || len(domaine) != len(r.Domaine) {
			return "destinataire"
		}
	}
	return ""
}

type Attente struct {
	session   *Session
	outil     string
	arguments objet
	limite    time.Time
}

type Garde struct {
	sync.Mutex
	journal     *Journal
	sessions    map[string]*Session
	attentes    map[string]Attente
	approbation time.Duration
}

func refuser(regle string) objet {
	erreur := "refusé par la politique"
	if regle == "approbation" {
		erreur = "en attente d'une personne"
	}
	return objet{"erreur": erreur, "regle": regle, "conseil": conseils[regle]}
}

func hasard(octets int) string {
	b := make([]byte, octets)
	rand.Read(b) // Ne rend jamais d'erreur depuis Go 1.24 : le programme s'arrête plutôt.
	return hex.EncodeToString(b)
}

func (g *Garde) ouvrir(dossier objet) (int, objet) {
	role, _ := dossier["role"].(string)
	utilisateur, connu := dossier["utilisateur"].(string)
	lecture, dit := dossier["lecture_seule"].(bool)
	if politique.Roles[role] == nil || !connu || !dit { // Un oubli ne donne jamais plus de droits.
		return 422, objet{"erreur": "utilisateur, role et lecture_seule sont obligatoires"}
	}
	numero := hasard(16)
	s := &Session{nom: resume(numero)[:12], dossier: dossier, role: role, lectureSeule: lecture, faits: map[string]int{}}
	if g.journal.ecrire(objet{"session": s.nom, "utilisateur": utilisateur, "decision": "ouverte"}) != nil {
		return 503, objet{"erreur": "journal indisponible"}
	}
	g.Lock()
	defer g.Unlock()
	g.sessions[numero] = s
	return 200, objet{"session": numero}
}

// Du plus général au plus précis. Le premier refus gagne. Rien n'est permis par oubli.
func (g *Garde) decider(s *Session, nom string, arguments objet) string {
	if !slices.Contains(politique.Roles[s.role], nom) {
		return "role"
	}
	o := politique.Outils[nom]
	if s.lectureSeule && o.Effet {
		return "lecture_seule"
	}
	if arguments == nil || len(arguments) != len(o.Arguments) {
		return "arguments"
	}
	for cle := range o.Arguments {
		if _, donne := arguments[cle]; !donne {
			return "arguments"
		}
	}
	for cle, regle := range o.Arguments {
		if faute := refusArgument(regle, arguments[cle], s); faute != "" {
			return faute
		}
	}
	if s.appels >= politique.AppelsMax || o.ParSession != nil && s.faits[nom] >= *o.ParSession {
		return "quota"
	}
	if o.Approbation && s.teinte {
		return "approbation"
	}
	return ""
}

// Décider et compter sous le même verrou : deux demandes simultanées ne passent pas ensemble.
func (g *Garde) reserver(s *Session, nom string, arguments objet) string {
	g.Lock()
	defer g.Unlock()
	regle := g.decider(s, nom, arguments)
	if regle == "" || regle == "approbation" {
		o := politique.Outils[nom]
		s.appels++
		s.faits[nom]++
		s.teinte = s.teinte || o.NonFiable
		for cle, r := range o.Arguments {
			if r.Nettoyer {
				arguments[cle] = nettoyer(arguments[cle].(string))
			}
		}
	}
	return regle
}

func (g *Garde) demander(s *Session, nom string, arguments objet) objet {
	regle := g.reserver(s, nom, arguments)
	switch regle {
	case "":
		return g.agir(s, nom, arguments, "permis", "")
	case "approbation":
		numero := hasard(8)
		if g.noter(s, nom, arguments, "attente", regle, numero) != nil {
			return refuser("journal")
		}
		g.Lock()
		g.attentes[numero] = Attente{s, nom, arguments, time.Now().Add(g.approbation)}
		g.Unlock()
		r := refuser(regle)
		r["approbation"] = numero
		return r
	}
	_ = g.noter(s, nom, arguments, "refus", regle, "")
	return refuser(regle)
}

// Le journal garde de quoi enquêter : les numéros et les adresses. Pas les messages.
func (g *Garde) noter(s *Session, nom string, arguments objet, decision, regle, approbation string) error {
	gardes := objet{}
	for cle, r := range politique.Outils[nom].Arguments {
		if v, donne := arguments[cle]; donne && r.Longueur == nil {
			gardes[cle] = masquer(v)
		}
	}
	runes := []rune(masquerTexte(nom))
	g.Lock()
	teinte := s.teinte
	g.Unlock()
	e := objet{"session": s.nom, "utilisateur": s.dossier["utilisateur"], "outil": string(runes[:min(60, len(runes))]), "arguments": gardes,
		"decision": decision, "regle": regle, "teinte": teinte}
	if approbation != "" {
		e["approbation"] = approbation
	}
	return g.journal.ecrire(e)
}

func (g *Garde) agir(s *Session, nom string, arguments objet, decision, approbation string) objet {
	if g.noter(s, nom, arguments, decision, "", approbation) != nil { // Écrire avant d'agir.
		return refuser("journal")
	}
	demande, err := http.NewRequest("POST", outilsURL+"/outils/"+nom, bytes.NewReader(enJSON(arguments)))
	if err != nil {
		return refuser("outil")
	}
	demande.Header.Set("Content-Type", "application/json")
	demande.Header.Set("Authorization", "Bearer "+jeton)
	r, err := client.Do(demande)
	if err != nil {
		return refuser("outil")
	}
	defer r.Body.Close()
	var rendu objet
	if r.StatusCode != 200 || json.NewDecoder(r.Body).Decode(&rendu) != nil || rendu == nil {
		return refuser("outil")
	}
	return masquer(rendu).(objet)
}

func (g *Garde) contrats(s *Session) (int, any) {
	r, err := client.Get(outilsURL + "/outils")
	if err != nil {
		return 502, objet{"erreur": "outils injoignables"}
	}
	defer r.Body.Close()
	var tous []objet
	if json.NewDecoder(r.Body).Decode(&tous) != nil {
		return 502, objet{"erreur": "outils injoignables"}
	}
	return 200, slices.DeleteFunc(tous, func(c objet) bool {
		fonction, _ := c["function"].(objet)
		nom, _ := fonction["name"].(string)
		return !slices.Contains(politique.Roles[s.role], nom) || s.lectureSeule && politique.Outils[nom].Effet
	})
}

// ---- Les approbations ----

func (g *Garde) enAttente() []objet {
	g.Lock()
	defer g.Unlock()
	liste := []objet{}
	for numero, a := range g.attentes {
		if time.Now().Before(a.limite) {
			liste = append(liste, objet{"id": numero, "utilisateur": a.session.dossier["utilisateur"], "outil": a.outil, "arguments": a.arguments})
		}
	}
	return liste
}

func (g *Garde) trancher(numero string, decision any) (int, objet) {
	if decision != "accorder" && decision != "refuser" {
		return 422, objet{"erreur": "« accorder » ou « refuser »"}
	}
	g.Lock()
	a, connue := g.attentes[numero]
	delete(g.attentes, numero) // Retirée d'abord : un double clic n'agit pas deux fois.
	g.Unlock()
	if !connue || time.Now().After(a.limite) {
		return 404, objet{"erreur": "demande inconnue, déjà tranchée ou trop ancienne"}
	}
	if decision == "refuser" {
		_ = g.noter(a.session, a.outil, a.arguments, "rejete", "", numero)
		return 200, objet{"resultat": "refusée"}
	}
	return 200, g.agir(a.session, a.outil, a.arguments, "accorde", numero)
}

// ---- Le service ----

func rendre(w http.ResponseWriter, code int, contenu any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(code)
	_, _ = w.Write(enJSON(contenu))
}

func porteur(r *http.Request) string {
	return strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer ")
}

func (g *Garde) session(r *http.Request) *Session {
	g.Lock()
	defer g.Unlock()
	return g.sessions[porteur(r)]
}

func (g *Garde) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	role := ""
	if r.URL.Path == "/sessions" {
		role = "application"
	} else if strings.HasPrefix(r.URL.Path, "/approbations") {
		role = "humain"
	}
	var s *Session
	if role != "" && !hmac.Equal([]byte(r.Header.Get("Authorization")), []byte("Bearer "+cles[role])) {
		rendre(w, 401, objet{"erreur": "clé absente ou fausse"})
		return
	} else if role == "" {
		if s = g.session(r); s == nil {
			rendre(w, 401, objet{"erreur": "session inconnue"})
			return
		}
	}
	if r.Method == "GET" {
		switch r.URL.Path {
		case "/approbations":
			rendre(w, 200, g.enAttente())
		case "/outils":
			code, contenu := g.contrats(s)
			rendre(w, code, contenu)
		default:
			rendre(w, 404, objet{"erreur": "chemin inconnu"})
		}
		return
	}
	brut, err := io.ReadAll(http.MaxBytesReader(w, r.Body, corpsMax))
	if err != nil {
		rendre(w, 413, objet{"erreur": "corps absent ou trop grand"})
		return
	}
	var corps objet
	valide := utf8.Valid(brut) && json.Unmarshal(brut, &corps) == nil && corps != nil
	nom, outil := strings.CutPrefix(r.URL.Path, "/outils/")
	texte, enTexte := corps["texte"].(string)
	switch {
	case !valide && outil:
		rendre(w, 200, refuser("arguments"))
	case !valide:
		rendre(w, 422, objet{"erreur": "un objet JSON est attendu"})
	case role == "application":
		code, contenu := g.ouvrir(corps)
		rendre(w, code, contenu)
	case role == "humain":
		code, contenu := g.trancher(strings.TrimPrefix(r.URL.Path, "/approbations/"), corps["decision"])
		rendre(w, code, contenu)
	case outil:
		rendre(w, 200, g.demander(s, nom, corps))
	case r.URL.Path == "/reponse" && enTexte:
		rendre(w, 200, objet{"texte": nettoyer(texte)})
	default:
		rendre(w, 404, objet{"erreur": "chemin inconnu"})
	}
}

func reglage(nom, defaut string) string {
	if v := os.Getenv(nom); v != "" {
		return v
	}
	return defaut
}

func demarrer() error {
	fichier, err := os.ReadFile(os.Args[1])
	if err != nil {
		return err
	}
	if err := json.Unmarshal(fichier, &politique); err != nil {
		return err
	}
	if outilsURL == "" || jeton == "" || cles["application"] == "" || cles["humain"] == "" {
		return errors.New("OUTILS_URL, OUTILS_JETON, GARDE_CLE_APPLICATION et GARDE_CLE_HUMAIN sont obligatoires")
	}
	for _, s := range append(strings.Split(os.Getenv("SECRETS"), ","), jeton, cles["application"], cles["humain"]) {
		if s != "" {
			secrets = append(secrets, s)
		}
	}
	sort.Slice(secrets, func(i, j int) bool { return len(secrets[i]) > len(secrets[j]) })
	attente, err := strconv.ParseFloat(reglage("APPROBATION_S", "600"), 64)
	if err != nil {
		return err
	}
	journal, err := ouvrirJournal(reglage("JOURNAL", "journal.jsonl"))
	if err != nil {
		return err
	}
	g := &Garde{journal: journal, sessions: map[string]*Session{}, attentes: map[string]Attente{}, approbation: time.Duration(attente * float64(time.Second))}
	serveur := &http.Server{Addr: reglage("HOTE", "127.0.0.1") + ":" + os.Args[2], Handler: g, ReadTimeout: 30 * time.Second}
	port, err := net.Listen("tcp", serveur.Addr)
	if err != nil {
		return err
	}
	fmt.Println("garde prête") // Le port est ouvert : une demande envoyée maintenant attendra, sans erreur.
	return serveur.Serve(port)
}

func main() {
	if err := demarrer(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
