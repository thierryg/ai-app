// Un petit opérateur GitOps : lire ce que l'on veut, regarder ce qui est, réduire l'écart. Puis recommencer.
package main

import (
	"bytes"
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/url"
	"os"
	"os/signal"
	"path/filepath"
	"reflect"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"syscall"
	"time"
)

const (
	etiquette = "cursus/application"
	empreinte = "cursus/empreinte"
	garder    = "cursus/garder"
)

type objet = map[string]any

type sorte struct{ nom, version, groupe, pluriel string }

// Dans l'ordre où on les applique.
var sortes = []sorte{
	{"ConfigMap", "v1", "/api/v1", "configmaps"},
	{"Service", "v1", "/api/v1", "services"},
	{"Deployment", "apps/v1", "/apis/apps/v1", "deployments"},
}

var (
	nomPermis = regexp.MustCompile(`^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$`)
	codes     = map[string]int{"synchro": 0, "ecart": 1, "erreur": 1, "invalide": 2, "injoignable": 3}
)

// refus : le cluster a répondu, et il a dit non.
type refus int

func (r refus) Error() string { return fmt.Sprintf("HTTP %d", int(r)) }

// Lire dans un objet sans planter : une clé absente, ou d'un autre type, donne la valeur vide.
func sous(o objet, cle string) objet     { v, _ := o[cle].(objet); return v }
func texte(o objet, cle string) string   { v, _ := o[cle].(string); return v }
func nombre(o objet, cle string) float64 { v, _ := o[cle].(float64); return v }
func meta(o objet) objet                 { return sous(o, "metadata") }

// ---- Le cluster

type cluster struct {
	base, espace string
	client       *http.Client
}

func (c *cluster) appeler(ctx context.Context, methode string, s sorte, nom, question string, corps any, genre string) (objet, error) {
	u := fmt.Sprintf("%s%s/namespaces/%s/%s", c.base, s.groupe, c.espace, s.pluriel)
	if nom != "" {
		u += "/" + nom
	}
	var envoi io.Reader
	if corps != nil {
		octets, err := json.Marshal(corps)
		if err != nil {
			return nil, err
		}
		envoi = bytes.NewReader(octets)
	}
	requete, err := http.NewRequestWithContext(ctx, methode, u+question, envoi)
	if err != nil {
		return nil, err
	}
	requete.Header.Set("Content-Type", genre)
	r, err := c.client.Do(requete)
	if err != nil {
		return nil, err
	}
	defer r.Body.Close()
	octets, err := io.ReadAll(r.Body)
	if err != nil {
		return nil, err
	}
	if r.StatusCode == http.StatusNotFound && methode != http.MethodPatch {
		return nil, nil
	}
	if r.StatusCode >= 300 {
		return nil, refus(r.StatusCode)
	}
	var rendu objet
	return rendu, json.Unmarshal(octets, &rendu)
}

func (c *cluster) lire(ctx context.Context, s sorte, nom string) (objet, error) {
	return c.appeler(ctx, http.MethodGet, s, nom, "", nil, "application/json")
}

func (c *cluster) lesNotres(ctx context.Context, s sorte, application string) ([]objet, error) {
	liste, err := c.appeler(ctx, http.MethodGet, s, "", "?labelSelector="+url.QueryEscape(etiquette+"="+application), nil, "application/json")
	var objets []objet
	elements, _ := liste["items"].([]any)
	for _, e := range elements {
		if o, ok := e.(objet); ok {
			objets = append(objets, o)
		}
	}
	slices.SortFunc(objets, func(a, b objet) int { return cmp.Compare(texte(meta(a), "name"), texte(meta(b), "name")) })
	return objets, err
}

// « Server-side apply » : le serveur retient quels champs sont à nous, et retire ceux que nous ne demandons plus.
func (c *cluster) appliquer(ctx context.Context, s sorte, o objet) (objet, error) {
	return c.appeler(ctx, http.MethodPatch, s, texte(meta(o), "name"), "?fieldManager=cursus&force=true", o, "application/apply-patch+yaml")
}

// Seulement CET objet : s'il a été recréé entre-temps sous le même nom, son uid a changé.
func (c *cluster) supprimer(ctx context.Context, s sorte, o objet) error {
	options := objet{"kind": "DeleteOptions", "apiVersion": "v1", "propagationPolicy": "Background", "preconditions": objet{"uid": texte(meta(o), "uid")}}
	_, err := c.appeler(ctx, http.MethodDelete, s, texte(meta(o), "name"), "", options, "application/json")
	return err
}

// ---- Le dossier

type voulu struct {
	s   sorte
	nom string
	o   objet
}

func (v voulu) cle() string { return v.s.nom + "/" + v.nom }

func lireObjet(octets []byte, espace, application string) (voulu, bool) {
	var o objet
	if json.Unmarshal(octets, &o) != nil {
		return voulu{}, false
	}
	i := slices.IndexFunc(sortes, func(s sorte) bool { return s.nom == texte(o, "kind") && s.version == texte(o, "apiVersion") })
	m, nom := meta(o), texte(meta(o), "name")
	if i < 0 || !nomPermis.MatchString(nom) {
		return voulu{}, false
	}
	if autre, present := m["namespace"]; present && autre != espace {
		return voulu{}, false
	}
	for genre, note := range map[string][2]string{"labels": {etiquette, application}, "annotations": {empreinte, resume(octets)}} {
		if _, present := m[genre]; !present {
			m[genre] = objet{}
		}
		if sous(m, genre) == nil {
			return voulu{}, false
		}
		sous(m, genre)[note[0]] = note[1]
	}
	return voulu{sortes[i], nom, o}, true
}

func resume(octets []byte) string {
	somme := sha256.Sum256(octets)
	return hex.EncodeToString(somme[:])
}

// Tout est lu et vérifié avant le premier geste. Un seul fichier faux, et rien ne bouge.
func lireDossier(dossier, espace, application string) ([]voulu, error) {
	entrees, err := os.ReadDir(dossier) // Déjà triées par nom.
	if err != nil {
		return nil, err
	}
	var voulus []voulu
	for _, e := range entrees {
		if !strings.HasSuffix(e.Name(), ".json") || strings.HasPrefix(e.Name(), ".") {
			continue
		}
		octets, err := os.ReadFile(filepath.Join(dossier, e.Name()))
		if err != nil {
			return nil, err
		}
		v, juste := lireObjet(octets, espace, application)
		if !juste {
			return nil, fmt.Errorf("%s : objet refusé", e.Name())
		}
		if slices.ContainsFunc(voulus, func(x voulu) bool { return x.cle() == v.cle() }) {
			return nil, fmt.Errorf("%s : %s est décrit deux fois", e.Name(), v.cle())
		}
		voulus = append(voulus, v)
	}
	if len(voulus) == 0 {
		return nil, errors.New("dossier vide : je ne supprime pas tout") // Une copie ratée ressemble à « on ne veut plus rien ».
	}
	slices.SortFunc(voulus, func(a, b voulu) int {
		return cmp.Or(cmp.Compare(slices.Index(sortes, a.s), slices.Index(sortes, b.s)), cmp.Compare(a.nom, b.nom))
	})
	return voulus, nil
}

// ---- La comparaison

// Tout ce que l'on demande est-il là ? Le serveur ajoute des dizaines de champs : ils ne nous regardent pas.
func couvre(voulu, reel any) bool {
	switch v := voulu.(type) {
	case objet:
		r, ok := reel.(objet)
		if !ok {
			return false
		}
		for cle, valeur := range v {
			if !couvre(valeur, r[cle]) {
				return false
			}
		}
		return true
	case []any:
		r, ok := reel.([]any)
		return ok && slices.EqualFunc(v, r, couvre)
	}
	return reflect.DeepEqual(voulu, reel)
}

func sante(o objet) string {
	etat, voulues := sous(o, "status"), 1.0
	if n, ok := sous(o, "spec")["replicas"].(float64); ok {
		voulues = n
	}
	conditions, _ := etat["conditions"].([]any)
	for _, e := range conditions {
		if c, _ := e.(objet); texte(c, "type") == "Progressing" && texte(c, "status") == "False" {
			return "degrade"
		}
	}
	aJour := nombre(etat, "updatedReplicas")
	switch {
	case nombre(etat, "observedGeneration") < nombre(meta(o), "generation"): // Cet état parle encore de la version d'avant.
		return "en_cours"
	case aJour >= voulues && nombre(etat, "availableReplicas") >= voulues && nombre(etat, "replicas") <= aJour:
		return "sain"
	}
	return "en_cours"
}

// ---- Un tour

type action struct {
	Geste string `json:"geste"`
	Objet string `json:"objet"`
}

type bilan struct {
	Etat    string   `json:"etat"`
	Sante   string   `json:"sante"`
	Actions []action `json:"actions"`
	Raison  string   `json:"raison,omitempty"`
}

type operateur struct {
	c                *cluster
	application      string
	reparer, elaguer bool
}

// traiter rend le geste fait, et la santé s'il y a lieu.
func (op *operateur) traiter(ctx context.Context, v voulu) (geste, etat string, err error) {
	reel, err := op.c.lire(ctx, v.s, v.nom)
	if err != nil {
		return "", "", err
	}
	switch {
	case reel == nil:
		geste = "creer"
	case texte(meta(reel), "deletionTimestamp") != "":
		return "", "en_cours", nil // Il part. On le recréera au prochain tour.
	case texte(sous(meta(reel), "labels"), etiquette) != op.application:
		return "refuser", "", nil // Quelqu'un d'autre l'a créé : on n'y touche pas.
	case texte(sous(meta(reel), "annotations"), empreinte) != texte(sous(meta(v.o), "annotations"), empreinte):
		geste = "mettre_a_jour" // Le dossier a changé.
	case !couvre(v.o, reel): // Le cluster a changé, pas le dossier.
		geste = "signaler"
		if op.reparer {
			geste = "reparer"
		}
	}
	if geste != "" && geste != "signaler" {
		if reel, err = op.c.appliquer(ctx, v.s, v.o); err != nil {
			return "", "", err
		}
	}
	if v.s.nom == "Deployment" {
		etat = sante(reel)
	}
	return geste, etat, nil
}

func (op *operateur) unTour(ctx context.Context, dossier string) bilan {
	b := bilan{Etat: "synchro", Sante: "inconnu", Actions: []action{}}
	voulus, err := lireDossier(dossier, op.c.espace, op.application)
	if err != nil {
		b.Etat, b.Raison = "invalide", err.Error()
		return b
	}
	noter := func(geste, cle string) {
		if geste != "" {
			b.Actions = append(b.Actions, action{geste, cle})
		}
	}
	// Un refus concerne un objet : on le note et on passe au suivant. Une panne de réseau arrête le tour.
	arreter := func(err error) bilan {
		b.Etat, b.Raison = "injoignable", "réseau"
		if r, ok := errors.AsType[refus](err); ok {
			b.Etat, b.Raison = "erreur", r.Error()
		}
		return b
	}
	a := func(gestes ...string) bool {
		return slices.ContainsFunc(b.Actions, func(x action) bool { return slices.Contains(gestes, x.Geste) })
	}
	estRefus := func(err error) bool { _, ok := errors.AsType[refus](err); return ok }

	var santes []string
	for _, v := range voulus {
		geste, etat, err := op.traiter(ctx, v)
		if estRefus(err) {
			geste, err = "echouer", nil
		}
		if err != nil {
			return arreter(err)
		}
		noter(geste, v.cle())
		santes = append(santes, etat)
	}
	if !a("refuser", "echouer") { // On ne retire rien tant que le neuf n'est pas en place.
		for _, s := range slices.Backward(sortes) {
			objets, err := op.c.lesNotres(ctx, s, op.application)
			if err != nil {
				return arreter(err)
			}
			for _, o := range objets {
				cle := s.nom + "/" + texte(meta(o), "name")
				if texte(meta(o), "deletionTimestamp") != "" || slices.ContainsFunc(voulus, func(v voulu) bool { return v.cle() == cle }) {
					continue
				}
				geste := "supprimer"
				if texte(sous(meta(o), "annotations"), garder) == "true" {
					geste = "garder"
				} else if !op.elaguer {
					geste = "signaler"
				} else if err := op.c.supprimer(ctx, s, o); estRefus(err) {
					geste = "echouer"
				} else if err != nil {
					return arreter(err)
				}
				noter(geste, cle)
			}
		}
	}
	if a("refuser", "echouer") {
		b.Etat = "erreur"
	} else if a("signaler") {
		b.Etat = "ecart"
	}
	b.Sante = "sain"
	for _, s := range []string{"en_cours", "degrade"} { // Le pire l'emporte.
		if slices.Contains(santes, s) {
			b.Sante = s
		}
	}
	return b
}

func exige(nom string) string {
	v := os.Getenv(nom)
	if v == "" {
		log.Fatalf("%s est obligatoire", nom)
	}
	return v
}

func main() {
	log.SetFlags(0)
	if len(os.Args) != 2 {
		log.Fatal("usage : reconcilier DOSSIER")
	}
	periode, err := strconv.ParseFloat(cmp.Or(os.Getenv("PERIODE_S"), "0"), 64)
	if err != nil {
		log.Fatal("PERIODE_S : un nombre de secondes")
	}
	op := &operateur{&cluster{strings.TrimRight(exige("KUBE_URL"), "/"), exige("ESPACE"), &http.Client{Timeout: 10 * time.Second}},
		exige("APPLICATION"), os.Getenv("REPARER") != "0", os.Getenv("ELAGUER") != "0"}
	ctx, fin := signal.NotifyContext(context.Background(), syscall.SIGTERM, os.Interrupt)
	defer fin()
	for derniere := ""; ; {
		b := op.unTour(context.WithoutCancel(ctx), os.Args[1]) // Un tour commencé se termine : pas de travail à moitié fait.
		octets, err := json.Marshal(b)
		if err != nil {
			log.Fatal(err)
		}
		if ligne := string(octets); ligne != derniere { // Un opérateur bavard n'est plus lu.
			fmt.Println(ligne)
			derniere = ligne
		}
		if periode == 0 {
			os.Exit(codes[b.Etat])
		}
		select {
		case <-ctx.Done():
			return
		case <-time.After(time.Duration(periode * float64(time.Second))):
		}
	}
}
