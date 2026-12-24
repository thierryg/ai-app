// Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP.
package main

import (
	"bufio"
	"bytes"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"math"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode/utf8"
)

const (
	version    = "2026-07-28"
	prefixe    = "io.modelcontextprotocol/"
	octetsMax  = 1 << 20
	finJournal = 4000
)

type objet = map[string]any

// Erreur de protocole : la demande elle-même est mauvaise.
type Erreur struct {
	code    int
	message string
	data    objet
}

func (e *Erreur) Error() string { return e.message }

func (e *Erreur) objet() objet {
	o := objet{"code": e.code, "message": e.message}
	if e.data != nil {
		o["data"] = e.data
	}
	return o
}

type droitManquant string

func (d droitManquant) Error() string { return "droit manquant : " + string(d) }

type identite struct {
	nom    string
	droits []string
}

// ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ----

var b64 = base64.RawURLEncoding

func signature(texte, cle string) []byte {
	h := hmac.New(sha256.New, []byte(cle))
	h.Write([]byte(texte))
	return h.Sum(nil)
}

func signer(charge objet, cle string) string {
	octets, _ := json.Marshal(charge)
	texte := b64.EncodeToString([]byte(`{"alg":"HS256","typ":"JWT"}`)) + "." + b64.EncodeToString(octets)
	return texte + "." + b64.EncodeToString(signature(texte, cle))
}

// ouvrir rend la charge, ou nil. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas.
func ouvrir(jeton, cle string) objet {
	p := strings.Split(jeton, ".")
	if len(p) != 3 {
		return nil
	}
	partie := func(texte string) (o objet) {
		if octets, err := b64.DecodeString(texte); err == nil {
			_ = json.Unmarshal(octets, &o)
		}
		return o
	}
	recue, err := b64.DecodeString(p[2])
	if err != nil || partie(p[0])["alg"] != "HS256" || !hmac.Equal(recue, signature(p[0]+"."+p[1], cle)) {
		return nil
	}
	charge := partie(p[1])
	if exp, ok := charge["exp"].(float64); !ok || exp <= float64(time.Now().UnixMilli())/1000 {
		return nil
	}
	return charge
}

// ---- Le métier ----

var verrou sync.Mutex

func donnees(suite ...string) string {
	return filepath.Join(append([]string{os.Getenv("DONNEES")}, suite...)...)
}

func services() (s map[string]string, err error) {
	octets, err := os.ReadFile(donnees("services.json"))
	if err == nil {
		err = json.Unmarshal(octets, &s)
	}
	return s, err
}

type action struct {
	Service string `json:"service"`
	Qui     string `json:"qui"`
	Numero  string `json:"numero"`
}

// redemarrer : le numéro rend l'action unique, même si la demande est rejouée.
func redemarrer(a action) (string, error) {
	verrou.Lock()
	defer verrou.Unlock()
	f, err := os.OpenFile(donnees("actions.jsonl"), os.O_RDWR|os.O_CREATE|os.O_APPEND, 0o600)
	if err != nil {
		return "", err
	}
	defer f.Close()
	for lignes := bufio.NewScanner(f); lignes.Scan(); {
		var faite action
		if json.Unmarshal(lignes.Bytes(), &faite) == nil && faite.Numero == a.Numero {
			return a.Service + " : redémarrage déjà fait", nil
		}
	}
	ligne, _ := json.Marshal(a)
	_, err = f.Write(append(ligne, '\n'))
	return a.Service + " : redémarrage demandé", err
}

var schemaService = objet{"type": "object", "required": []string{"service"}, "additionalProperties": false,
	"properties": objet{"service": objet{"type": "string", "description": "Nom du service, par exemple atlas"}}}

var droits = map[string]string{"etat_service": "lire", "redemarrer_service": "agir"}

var outils = []objet{
	{"name": "etat_service", "title": "État d'un service", "description": "Donne l'état d'un service. Ne change rien.",
		"inputSchema": schemaService, "annotations": objet{"readOnlyHint": true}},
	{"name": "redemarrer_service", "title": "Redémarrer un service", "description": "Redémarre un service, après l'accord d'une personne.",
		"inputSchema": schemaService, "annotations": objet{"readOnlyHint": false, "destructiveHint": true}},
}

func texte(message string, erreur bool) objet {
	return objet{"content": []objet{{"type": "text", "text": message}}, "isError": erreur}
}

func appeler(params, client objet, qui identite) (objet, error) {
	nom, _ := params["name"].(string)
	droit, connu := droits[nom]
	if !connu {
		return nil, &Erreur{-32602, "outil inconnu", nil}
	}
	if !slices.Contains(qui.droits, droit) {
		return nil, droitManquant(droit)
	}
	connus, err := services()
	if err != nil {
		return nil, err
	}
	arguments, _ := params["arguments"].(objet)
	service, _ := arguments["service"].(string)
	etatService, existe := connus[service]
	if len(arguments) != 1 || !existe {
		noms := make([]string, 0, len(connus))
		for n := range connus {
			noms = append(noms, n)
		}
		slices.Sort(noms)
		return texte("Service inconnu. Services : "+strings.Join(noms, ", "), true), nil // Le modèle peut se corriger.
	}
	if nom == "etat_service" {
		return texte(service+" : "+etatService, false), nil
	}
	if _, retour := params["requestState"]; !retour { // Premier passage : demander.
		if _, sait := client["elicitation"]; !sait {
			return nil, &Erreur{-32021, "ce client ne sait pas interroger une personne", objet{"requiredCapabilities": objet{"elicitation": objet{}}}}
		}
		duree, err := strconv.ParseFloat(os.Getenv("DUREE_ETAT"), 64)
		if err != nil {
			duree = 300
		}
		hasard := make([]byte, 8)
		rand.Read(hasard)
		etat := objet{"qui": qui.nom, "service": service, "numero": hex.EncodeToString(hasard), "exp": float64(time.Now().UnixMilli())/1000 + duree}
		return objet{"resultType": "input_required", "requestState": signer(etat, os.Getenv("SECRET_ETAT")), "inputRequests": objet{"accord": objet{
			"method": "elicitation/create", "params": objet{"mode": "form", "message": "Redémarrer " + service + " ?", "requestedSchema": objet{
				"type": "object", "properties": objet{"confirmer": objet{"type": "boolean", "title": "Je confirme"}}, "required": []string{"confirmer"}}}}}}, nil
	}
	jeton, _ := params["requestState"].(string) // Second passage : l'état revient du client.
	etat := ouvrir(jeton, os.Getenv("SECRET_ETAT"))
	if etat == nil || etat["qui"] != qui.nom || etat["service"] != service {
		return nil, &Erreur{-32602, "état refusé : falsifié, périmé, ou émis pour une autre demande", nil}
	}
	reponses, _ := params["inputResponses"].(objet)
	accord, _ := reponses["accord"].(objet)
	contenu, _ := accord["content"].(objet)
	if accord["action"] != "accept" || contenu["confirmer"] != true {
		return texte(service+" : annulé, la personne n'a pas confirmé", false), nil
	}
	numero, _ := etat["numero"].(string)
	message, err := redemarrer(action{service, qui.nom, numero})
	return texte(message, false), err
}

func journaux() ([]string, error) {
	entrees, err := os.ReadDir(donnees("journaux")) // Déjà triées par nom.
	var noms []string
	for _, e := range entrees {
		if e.Type().IsRegular() && strings.HasSuffix(e.Name(), ".log") {
			noms = append(noms, e.Name())
		}
	}
	return noms, err
}

func lire(uri any) (objet, error) {
	noms, err := journaux()
	if err != nil {
		return nil, err
	}
	i := slices.IndexFunc(noms, func(n string) bool { return uri == "journal:///"+n }) // Aucun chemin n'est construit avec l'URI.
	if i < 0 {
		return nil, &Erreur{-32602, "ressource inconnue", objet{"uri": uri}}
	}
	octets, err := os.ReadFile(donnees("journaux", noms[i]))
	if len(octets) > finJournal {
		_, octets, _ = bytes.Cut(octets[len(octets)-finJournal:], []byte("\n"))
	}
	return objet{"contents": []objet{{"uri": uri, "mimeType": "text/plain", "text": strings.ToValidUTF8(string(octets), "�")}}}, err
}

// ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ----

func cache(resultat objet, portee string) objet {
	resultat["ttlMs"], resultat["cacheScope"] = 60000, portee
	return resultat
}

func repondre(methode string, params, client objet, qui identite) (objet, error) {
	switch methode {
	case "server/discover":
		return cache(objet{"supportedVersions": []string{version}, "capabilities": objet{"tools": objet{}, "resources": objet{}},
			"instructions": "Supervision des services. Lire l'état avant de redémarrer."}, "public"), nil
	case "tools/list":
		permis := []objet{}
		for _, o := range outils {
			if slices.Contains(qui.droits, droits[o["name"].(string)]) {
				permis = append(permis, o)
			}
		}
		return cache(objet{"tools": permis}, "private"), nil
	case "tools/call":
		return appeler(params, client, qui)
	case "resources/list":
		noms, err := journaux()
		liste := []objet{}
		for _, n := range noms {
			liste = append(liste, objet{"uri": "journal:///" + n, "name": n, "mimeType": "text/plain"})
		}
		return cache(objet{"resources": liste}, "private"), err
	case "resources/read":
		r, err := lire(params["uri"])
		if err != nil {
			return nil, err
		}
		return cache(r, "private"), nil
	}
	return nil, &Erreur{-32601, "méthode inconnue en version " + version, nil}
}

// valider lit l'enveloppe. Le modificateur « reponse » reçoit l'identifiant dès qu'il est connu.
func valider(message any, reponse objet) (methode string, params, client objet, err error) {
	m, ok := message.(objet)
	methode, texte := m["method"].(string)
	if !ok || !texte || m["jsonrpc"] != "2.0" {
		return "", nil, nil, &Erreur{-32600, "message JSON-RPC attendu", nil}
	}
	id, present := m["id"]
	if !present {
		return methode, nil, nil, nil
	}
	nombre, estNombre := id.(float64)
	if _, estTexte := id.(string); !estTexte && (!estNombre || nombre != math.Trunc(nombre)) {
		return methode, nil, nil, &Erreur{-32600, "id doit être un texte ou un entier", nil}
	}
	reponse["id"] = id // Inconnu, il est omis : le schéma n'admet pas null.
	params, _ = m["params"].(objet)
	meta, _ := params["_meta"].(objet)
	v, aVersion := meta[prefixe+"protocolVersion"].(string)
	client, aClient := meta[prefixe+"clientCapabilities"].(objet)
	if methode == "initialize" && !aVersion || aVersion && v != version { // Un client ancien doit comprendre pourquoi.
		if !aVersion {
			v, _ = params["protocolVersion"].(string)
		}
		return methode, params, nil, &Erreur{-32022, "version non prise en charge ; ce serveur parle : " + version, objet{"supported": []string{version}, "requested": v}}
	}
	if !aVersion || !aClient {
		return methode, params, nil, &Erreur{-32602, "_meta doit porter protocolVersion et clientCapabilities", nil}
	}
	return methode, params, client, nil
}

// traiter rend le statut HTTP et la réponse. Une notification n'a pas de réponse.
func traiter(message any, qui identite) (statut int, reponse objet) {
	debut, verdict := time.Now(), "ok"
	reponse = objet{"jsonrpc": "2.0"}
	methode, params, client, err := valider(message, reponse)
	defer func() {
		var cible any = params["name"]
		if cible == nil {
			cible = params["uri"]
		}
		ligne, _ := json.Marshal(objet{"audit": methode, "cible": cible, "qui": qui.nom, "verdict": verdict, "ms": time.Since(debut).Milliseconds()})
		fmt.Fprintln(os.Stderr, string(ligne))
	}()
	if err == nil && reponse["id"] == nil {
		return http.StatusAccepted, nil
	}
	var resultat objet
	if err == nil {
		resultat, err = repondre(methode, params, client, qui)
	}
	var protocole *Erreur
	var droit droitManquant
	switch {
	case errors.As(err, &protocole):
		verdict, reponse["error"] = strconv.Itoa(protocole.code), protocole.objet()
		if protocole.code == -32601 {
			return http.StatusNotFound, reponse
		}
		return http.StatusBadRequest, reponse
	case errors.As(err, &droit):
		verdict, reponse["error"] = "droit_manquant", objet{"code": 403, "message": droit.Error(), "data": objet{"droit": string(droit)}}
		return http.StatusForbidden, reponse
	case err != nil:
		fmt.Fprintln(os.Stderr, err) // Le détail reste chez nous.
		verdict, reponse["error"] = "interne", objet{"code": -32603, "message": "erreur interne"}
		return http.StatusInternalServerError, reponse
	}
	if resultat["resultType"] == nil {
		resultat["resultType"] = "complete"
	} else {
		verdict = "demande"
	}
	if resultat["isError"] == true {
		verdict = "erreur_outil"
	}
	resultat["_meta"] = objet{prefixe + "serverInfo": objet{"name": "supervision", "version": "1.0.0"}}
	reponse["result"] = resultat
	return http.StatusOK, reponse
}

func analyser(octets []byte) (message any, ok bool) {
	return message, utf8.Valid(octets) && json.Unmarshal(octets, &message) == nil
}

var mauvaisJSON = objet{"jsonrpc": "2.0", "error": objet{"code": -32700, "message": "JSON illisible"}}

func stdio() {
	permis, defini := os.LookupEnv("DROITS")
	if !defini {
		permis = "lire"
	}
	qui := identite{"local", strings.Fields(permis)} // Pas de jeton : le poste a lancé ce programme.
	sortie := json.NewEncoder(os.Stdout)             // Un message par ligne.
	sortie.SetEscapeHTML(false)
	for entree := bufio.NewReader(os.Stdin); ; {
		ligne, err := entree.ReadBytes('\n')
		if len(ligne) > 0 {
			reponse := mauvaisJSON
			if message, ok := analyser(ligne); ok {
				_, reponse = traiter(message, qui)
			}
			if reponse != nil {
				_ = sortie.Encode(reponse)
			}
		}
		if err != nil {
			return
		}
	}
}

// ---- Le transport HTTP ----

func enteteMcp(valeur string) string {
	if v, ok := strings.CutPrefix(valeur, "=?base64?"); ok && strings.HasSuffix(v, "?=") {
		octets, _ := base64.StdEncoding.DecodeString(strings.TrimSuffix(v, "?="))
		return string(octets)
	}
	return valeur
}

// ecart : l'en-tête sert aux intermédiaires, le corps sert au serveur. Ils doivent dire la même chose.
func ecart(message any, entetes http.Header) string {
	m, _ := message.(objet)
	if m["id"] == nil || m["method"] == "initialize" {
		return ""
	}
	params, _ := m["params"].(objet)
	meta, _ := params["_meta"].(objet)
	attendus := []struct {
		nom, recu string
		valeur    any
	}{{"MCP-Protocol-Version", entetes.Get("MCP-Protocol-Version"), meta[prefixe+"protocolVersion"]}, {"Mcp-Method", entetes.Get("Mcp-Method"), m["method"]}, {"Mcp-Name", enteteMcp(entetes.Get("Mcp-Name")), nil}}
	switch m["method"] {
	case "tools/call", "prompts/get":
		attendus[2].valeur = params["name"]
	case "resources/read":
		attendus[2].valeur = params["uri"]
	}
	for _, a := range attendus {
		if a.valeur != nil && a.valeur != a.recu {
			return "l'en-tête " + a.nom + " manque ou contredit le corps"
		}
	}
	return ""
}

// defi (RFC 6750 et 9728) : le refus dit où obtenir un jeton, et avec quels droits.
func defi(w http.ResponseWriter, droits, erreur string) {
	u, _ := url.Parse(os.Getenv("RESSOURCE"))
	d := fmt.Sprintf(`Bearer resource_metadata="%s://%s/.well-known/oauth-protected-resource/mcp", scope="%s"`, u.Scheme, u.Host, droits)
	if erreur != "" {
		d += `, error="` + erreur + `"`
	}
	w.Header().Set("WWW-Authenticate", d)
}

func identifier(autorisation string) (identite, bool) {
	genre, jeton, _ := strings.Cut(autorisation, " ")
	c := ouvrir(strings.TrimSpace(jeton), os.Getenv("SECRET_JETONS"))
	nom, ok := c["sub"].(string)
	if !ok || !strings.EqualFold(genre, "bearer") || c["iss"] != os.Getenv("EMETTEUR") || c["aud"] != os.Getenv("RESSOURCE") {
		return identite{}, false // Un jeton destiné à un autre service ne vaut rien ici.
	}
	permis, _ := c["scope"].(string)
	return identite{nom, strings.Fields(permis)}, true
}

func rendre(w http.ResponseWriter, statut int, corps objet) {
	if corps == nil {
		w.WriteHeader(statut)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(statut)
	_ = json.NewEncoder(w).Encode(corps)
}

func servirMCP(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", "POST")
		rendre(w, http.StatusMethodNotAllowed, nil)
		return
	}
	if o := r.Header.Get("Origin"); o != "" && !slices.Contains(strings.Split(os.Getenv("ORIGINES"), ","), o) {
		rendre(w, http.StatusForbidden, nil) // Une page web hostile, dans le navigateur d'un collègue.
		return
	}
	qui, ok := identifier(r.Header.Get("Authorization"))
	if !ok {
		erreur := ""
		if r.Header.Get("Authorization") != "" {
			erreur = "invalid_token"
		}
		defi(w, "lire", erreur)
		rendre(w, http.StatusUnauthorized, nil)
		return
	}
	if r.ContentLength > octetsMax {
		rendre(w, http.StatusRequestEntityTooLarge, nil)
		return
	}
	octets, err := io.ReadAll(http.MaxBytesReader(w, r.Body, octetsMax))
	if err != nil {
		rendre(w, http.StatusRequestEntityTooLarge, nil)
		return
	}
	message, ok := analyser(octets)
	if !ok {
		rendre(w, http.StatusBadRequest, mauvaisJSON)
		return
	}
	if faute := ecart(message, r.Header); faute != "" {
		rendre(w, http.StatusBadRequest, objet{"jsonrpc": "2.0", "id": message.(objet)["id"], "error": objet{"code": -32020, "message": faute}})
		return
	}
	statut, reponse := traiter(message, qui)
	if statut == http.StatusForbidden {
		demandes := append(slices.Clone(qui.droits), reponse["error"].(objet)["data"].(objet)["droit"].(string))
		slices.Sort(demandes)
		defi(w, strings.Join(slices.Compact(demandes), " "), "insufficient_scope")
	}
	rendre(w, statut, reponse)
}

func main() {
	if len(os.Args) != 3 || os.Args[1] != "http" {
		stdio()
		return
	}
	adresse := os.Getenv("ADRESSE")
	if adresse == "" {
		adresse = "127.0.0.1"
	}
	mux := http.NewServeMux()
	mux.HandleFunc("/mcp", servirMCP)
	mux.HandleFunc("GET /.well-known/oauth-protected-resource/mcp", func(w http.ResponseWriter, _ *http.Request) {
		rendre(w, http.StatusOK, objet{"resource": os.Getenv("RESSOURCE"), "authorization_servers": []string{os.Getenv("EMETTEUR")},
			"scopes_supported": []string{"lire"}, "bearer_methods_supported": []string{"header"}})
	})
	serveur := &http.Server{Addr: adresse + ":" + os.Args[2], Handler: mux, ReadHeaderTimeout: 10 * time.Second, ReadTimeout: 30 * time.Second}
	fmt.Fprintln(os.Stderr, "prêt")
	log.Fatal(serveur.ListenAndServe())
}
