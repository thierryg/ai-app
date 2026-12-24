// Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions. Usage : console PORT
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

const (
	version  = "1.0"
	toursMax = 8
	corpsMax = 200_000
	consigne = "Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne " +
		"donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases."
)

var identifiant = regexp.MustCompile(`^[A-Za-z0-9_-]{1,64}$`)

type objet = map[string]any

// Refus : une raison que l'on peut montrer, avec le code HTTP qui va avec.
type Refus struct {
	code   int
	raison string
}

func (r *Refus) Error() string { return r.raison }

func refus(code int, format string, a ...any) error { return &Refus{code, fmt.Sprintf(format, a...)} }

var errAnnule = errors.New("annulé")

// canon écrit un objet toujours de la même façon : clés triées, sans espace. Deux objets égaux ont alors la même empreinte.
func canon(v any) string {
	var b strings.Builder
	e := json.NewEncoder(&b)
	e.SetEscapeHTML(false)
	if err := e.Encode(v); err != nil {
		panic(err) // Nos objets viennent tous d'un JSON : cela n'arrive pas.
	}
	return strings.TrimSuffix(b.String(), "\n")
}

// lire garde les nombres tels qu'ils sont écrits : 9007199254740993 reste 9007199254740993.
func lire(octets []byte) (any, error) {
	d := json.NewDecoder(strings.NewReader(string(octets)))
	d.UseNumber()
	var v any
	if err := d.Decode(&v); err != nil {
		return nil, err
	}
	if _, err := d.Token(); err != io.EOF {
		return nil, errors.New("texte après le JSON")
	}
	return v, nil
}

func empreinte(texte string) string {
	h := sha256.Sum256([]byte(texte))
	return hex.EncodeToString(h[:])
}

func iso(t time.Time) string { return t.UTC().Format("2006-01-02T15:04:05.000Z") }

func reglage(nom, defaut string) string {
	if v := os.Getenv(nom); v != "" {
		return v
	}
	return defaut
}

// Registre : un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente.
type Registre struct {
	sync.Mutex
	chemin, precedent string
}

func ouvrirRegistre(chemin string) *Registre {
	r := &Registre{chemin: chemin, precedent: strings.Repeat("0", 64)}
	octets, _ := os.ReadFile(chemin)
	if lignes := strings.Split(strings.TrimSuffix(string(octets), "\n"), "\n"); len(octets) > 0 {
		r.precedent = empreinte(lignes[len(lignes)-1])
	}
	return r
}

func (r *Registre) noter(faits objet) error {
	r.Lock()
	defer r.Unlock()
	faits["le"], faits["precedent"] = iso(time.Now()), r.precedent
	ligne := canon(faits)
	f, err := os.OpenFile(r.chemin, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600)
	if err != nil {
		return err
	}
	defer f.Close()
	if _, err = f.WriteString(ligne + "\n"); err != nil {
		return err
	}
	if err = f.Sync(); err == nil { // La décision survit à une coupure, avant toute action.
		r.precedent = empreinte(ligne)
	}
	return err
}

type Personne struct {
	Nom    string   `json:"nom"`
	Droits []string `json:"droits"`
}

func exiger(p Personne, droit string) error {
	if !slices.Contains(p.Droits, droit) {
		return refus(403, "droit nécessaire : %s", droit)
	}
	return nil
}

type Console struct {
	dossier, page    string
	monde            *Monde
	registre         *Registre
	jetons           map[string]Personne
	delai            time.Duration
	seuil            int
	modele, nom, cle string
	verrou           sync.Mutex // Protège « fils ». Chaque fil a son propre verrou.
	fils             map[string]*Fil
}

func (c *Console) fil(ident string, creer bool) (*Fil, error) {
	if !identifiant.MatchString(ident) { // Un nom de fichier vient de l'extérieur : on le contrôle avant tout.
		return nil, refus(400, "threadId : lettres, chiffres, - et _, 64 au plus")
	}
	c.verrou.Lock()
	defer c.verrou.Unlock()
	if f := c.fils[ident]; f != nil {
		return f, nil
	}
	f, err := chargerFil(ident, filepath.Join(c.dossier, ident+".json"))
	if errors.Is(err, os.ErrNotExist) && !creer {
		return nil, refus(404, "conversation inconnue")
	} else if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	c.fils[ident] = f
	return f, nil
}

// ---------------- HTTP ----------------

func repondre(w http.ResponseWriter, code int, genre string, corps []byte) {
	h := w.Header()
	h.Set("Content-Type", genre)
	h.Set("Content-Length", strconv.Itoa(len(corps)))
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'")
	w.WriteHeader(code)
	w.Write(corps)
}

func rendre(w http.ResponseWriter, code int, v any) {
	repondre(w, code, "application/json", []byte(canon(v)))
}

func (c *Console) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	err := c.router(w, r)
	var x *Refus
	if errors.As(err, &x) {
		rendre(w, x.code, objet{"erreur": x.raison})
	} else if err != nil {
		rendre(w, 502, objet{"erreur": "un service ne répond pas"})
	}
}

func lireCorps(r *http.Request) (objet, error) {
	octets, err := io.ReadAll(io.LimitReader(r.Body, corpsMax+1))
	if err != nil || len(octets) > corpsMax || r.ContentLength < 0 {
		return nil, refus(413, "corps absent ou supérieur à %d octets", corpsMax)
	}
	if len(octets) == 0 {
		return nil, nil
	}
	v, err := lire(octets)
	if err != nil {
		return nil, refus(400, "JSON illisible")
	}
	o, _ := v.(objet) // Autre chose qu'un objet : nil, que chaque route refuse à sa façon.
	return o, nil
}

func (c *Console) router(w http.ResponseWriter, r *http.Request) error {
	fichiers := map[string][2]string{"/": {"page.html", "text/html; charset=utf-8"}, "/page.mjs": {"page.mjs", "text/javascript"}, "/vue.mjs": {"vue.mjs", "text/javascript"}}
	if f, connu := fichiers[r.URL.Path]; connu && r.Method == "GET" && c.page != "" {
		octets, err := os.ReadFile(filepath.Join(c.page, f[0]))
		if err == nil {
			repondre(w, 200, f[1], octets)
		}
		return err
	}
	route := r.Method + " " + r.URL.Path
	if route == "GET /sante" {
		rendre(w, 200, objet{"etat": "ok"})
		return nil
	}
	var corps objet
	if r.Method == "POST" {
		var err error
		if corps, err = lireCorps(r); err != nil {
			return err
		}
	}
	qui, connu := c.jetons[strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer ")]
	if !connu {
		return refus(401, "jeton absent ou inconnu")
	}
	if err := exiger(qui, "lire"); err != nil {
		return err
	}
	switch route {
	case "GET /audit":
		octets, _ := os.ReadFile(c.registre.chemin)
		repondre(w, 200, "application/x-ndjson", octets)
		return nil
	case "POST /agent":
		f, err := c.demander(corps, qui)
		if err != nil {
			return err
		}
		return c.diffuser(w, r, f)
	case "POST /apercu":
		if err := exiger(qui, "approuver"); err != nil {
			return err
		}
		outil, _ := corps["outil"].(string)
		arguments, ok := corps["arguments"].(objet)
		if !ok || !c.monde.effet[outil] {
			return refus(400, "attendu : outil, arguments")
		}
		vu, marque, err := c.monde.apercu(outil, arguments)
		if err != nil {
			return err
		}
		vu["empreinte"] = marque
		rendre(w, 200, vu)
		return nil
	}
	ident, dansFil := strings.CutPrefix(r.URL.Path, "/fils/")
	ident, annuler := strings.CutSuffix(ident, "/annuler")
	if !dansFil || annuler != (r.Method == "POST") {
		return refus(404, "adresse inconnue")
	}
	if annuler {
		if err := exiger(qui, "demander"); err != nil {
			return err
		}
	}
	f, err := c.fil(ident, false)
	if err != nil {
		return err
	}
	if !annuler {
		return c.diffuser(w, r, f)
	}
	if err := f.annuler(); err != nil {
		return err
	}
	rendre(w, 202, objet{"etat": "arrêt demandé"})
	return nil
}

// diffuser envoie tout depuis le début de l'exécution, puis la suite. Un retardataire voit exactement la même chose que les autres.
func (c *Console) diffuser(w http.ResponseWriter, r *http.Request, f *Fil) error {
	h := w.Header()
	h.Set("Content-Type", "text/event-stream")
	h.Set("Cache-Control", "no-store")
	h.Set("X-Accel-Buffering", "no")
	w.WriteHeader(200)
	f.Lock()
	x := f.execution // Cette exécution-là, même si une autre commence ensuite.
	f.Unlock()
	for rang := 0; ; {
		f.Lock()
		nouvelles, fini, change := x.lignes[rang:], x.finie, x.change
		f.Unlock()
		for _, ligne := range nouvelles {
			if _, err := fmt.Fprintf(w, "data: %s\n\n", ligne); err != nil {
				return nil // Le lecteur est parti. L'exécution, elle, continue.
			}
		}
		rang += len(nouvelles)
		http.NewResponseController(w).Flush()
		if fini {
			return nil
		}
		select {
		case <-change:
		case <-r.Context().Done():
			return nil
		case <-time.After(15 * time.Second):
			io.WriteString(w, ": toujours la\n\n") // Un commentaire, pour que personne ne coupe une ligne muette.
		}
	}
}

func main() {
	log.SetFlags(0)
	if len(os.Args) != 2 {
		log.Fatal("Usage : console PORT")
	}
	c := &Console{dossier: os.Getenv("DOSSIER"), page: os.Getenv("PAGE"), fils: map[string]*Fil{}, modele: os.Getenv("LLM_BASE_URL"), nom: reglage("LLM_MODEL", "modele"), cle: os.Getenv("LLM_API_KEY")}
	secondes, err := strconv.ParseFloat(reglage("DELAI_ACCORD", "900"), 64)
	seuil, err2 := strconv.Atoi(reglage("SEUIL", "0"))
	if err := errors.Join(err, err2, json.Unmarshal([]byte(os.Getenv("JETONS")), &c.jetons), os.MkdirAll(c.dossier, 0o700)); err != nil {
		log.Fatal("réglage : ", err)
	}
	c.delai, c.seuil = time.Duration(secondes*float64(time.Second)), seuil
	c.registre = ouvrirRegistre(filepath.Join(c.dossier, "audit.jsonl"))
	if c.monde, err = connaitreMonde(os.Getenv("MONDE_URL")); err != nil {
		log.Fatal("monde : ", err)
	}
	serveur := &http.Server{Addr: reglage("ADRESSE", "127.0.0.1") + ":" + os.Args[1], Handler: c, ReadHeaderTimeout: 30 * time.Second}
	if err := ecouter(serveur); err != nil {
		log.Fatal(err)
	}
}
