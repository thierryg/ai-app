// Un veilleur : il apprend l'habitude, voit ce qui s'en écarte, regroupe les alertes, et classe les causes avec leurs preuves.
// Il ne répare rien. Il propose un geste à une personne, ou explique pourquoi il n'en propose pas.
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"maps"
	"math"
	"os"
	"slices"
	"strings"
)

const (
	HEURE   = 3600
	SEMAINE = 7 * 86400
)

type Ensemble map[string]bool

type Topologie struct {
	Services  map[string][]string `json:"services"`
	Reglages  Reglages            `json:"reglages"`
	Arrets    []Maintenance       `json:"maintenances"`
	Procedure []Runbook           `json:"runbooks"`
}
type Reglages struct {
	Seuil, Plancher                                         float64
	Suite, Minimum, Memoire, Fenetre, Retard, Marge, Causes int
}
type Maintenance struct {
	Services     []string
	Debut, Duree int
}
type Runbook struct{ Nom, Service, Alerte, Outil string }

type Point struct {
	semaine int
	v       float64
}
type Repere struct{ centre, echelle float64 }
type Serie struct {
	cases  map[int][]Point
	suite  int
	heure  int     // Celle pour laquelle le repère a été calculé.
	repere *Repere // nil : pas assez de passé.
}
type Incident struct {
	debut, fin, alertes int
	services            map[string]map[string]int // Service, puis alerte, puis première apparition.
}
type Changement struct {
	quoi, service string
	t             int
}
type Cause struct {
	Service string   `json:"service"`
	Points  int      `json:"points"`
	Pour    []string `json:"pour"`
	Contre  []string `json:"contre"`
}
type Objet = map[string]any

type Veilleur struct {
	Topologie
	sous        map[string]Ensemble // Tout ce dont un service dépend, de près ou de loin.
	series      map[[2]string]*Serie
	incidents   []*Incident
	changements []Changement
	silence, t  int
}

func NouveauVeilleur(t Topologie) *Veilleur {
	v := &Veilleur{Topologie: t, sous: map[string]Ensemble{}, series: map[[2]string]*Serie{}}
	for s := range t.Services {
		vus, pile := Ensemble{}, slices.Clone(t.Services[s])
		for len(pile) > 0 {
			d := pile[len(pile)-1]
			pile = pile[:len(pile)-1]
			if !vus[d] {
				vus[d] = true
				pile = append(pile, t.Services[d]...)
			}
		}
		v.sous[s] = vus
	}
	return v
}

func mediane(valeurs []float64) float64 {
	v, m := slices.Sorted(slices.Values(valeurs)), len(valeurs)/2
	if len(v)%2 == 1 {
		return v[m]
	}
	return (v[m-1] + v[m]) / 2
}

func arrondi(x float64) float64 { return math.Floor(x*10+0.5) / 10 } // Le même dans tous les langages.

// ---- Détecter : comparer à la même heure de la même journée, les semaines d'avant ----

// reperer rend la médiane, et l'écart habituel autour d'elle. Une journée folle ne les déplace presque pas.
func (v *Veilleur) reperer(points []Point, semaine int) *Repere {
	var passe, ecarts []float64
	for _, p := range points {
		if p.semaine >= semaine-v.Reglages.Memoire && p.semaine < semaine {
			passe = append(passe, p.v)
		}
	}
	if len(passe) == 0 || len(passe) < v.Reglages.Minimum {
		return nil
	}
	centre := mediane(passe)
	for _, x := range passe {
		ecarts = append(ecarts, math.Abs(x-centre))
	}
	return &Repere{centre, max(1.4826*mediane(ecarts), v.Reglages.Plancher*math.Abs(centre), 0.001)}
}

func (v *Veilleur) mesurer(service, mesure string, t int, valeur float64) []any {
	cle := [2]string{service, mesure}
	s := v.series[cle]
	if s == nil {
		s = &Serie{cases: map[int][]Point{}, heure: -1}
		v.series[cle] = s
	}
	heure, semaine := t/HEURE, t/SEMAINE
	numero := heure % 168
	if s.heure != heure {
		s.heure, s.repere = heure, v.reperer(s.cases[numero], semaine)
	}
	s.cases[numero] = append(s.cases[numero], Point{semaine, valeur})
	if s.repere == nil { // Pas assez de passé : on se tait, plutôt que d'inventer.
		return nil
	}
	ecart := (valeur - s.repere.centre) / s.repere.echelle
	if math.Abs(ecart) >= v.Reglages.Seuil {
		s.suite++
	} else {
		s.suite = 0
	}
	if s.suite < v.Reglages.Suite {
		return nil
	}
	v.alerter(service, mesure, t)
	if s.suite > v.Reglages.Suite { // Déjà dit.
		return nil
	}
	return []any{Objet{"alerte": mesure, "service": service, "t": t, "v": valeur, "attendu": arrondi(s.repere.centre), "ecart": arrondi(ecart)}}
}

// ---- Regrouper ----

func (v *Veilleur) enMaintenance(service string, t int) bool {
	return slices.ContainsFunc(v.Arrets, func(m Maintenance) bool {
		depuis := ((t-m.Debut)%SEMAINE + SEMAINE) % SEMAINE // En Go, -1 % 7 vaut -1.
		return depuis < m.Duree && slices.Contains(m.Services, service)
	})
}

// lies : l'un dépend de l'autre, ou les deux s'appuient directement sur le même service.
func (v *Veilleur) lies(a, b string) bool {
	return a == b || v.sous[a][b] || v.sous[b][a] ||
		slices.ContainsFunc(v.Services[a], func(s string) bool { return slices.Contains(v.Services[b], s) })
}

func (v *Veilleur) alerter(service, nom string, t int) {
	if v.enMaintenance(service, t) {
		v.silence++
		return
	}
	var i *Incident
	v.incidents = slices.DeleteFunc(v.incidents, func(x *Incident) bool {
		proche := t-x.fin <= v.Reglages.Fenetre && slices.ContainsFunc(slices.Collect(maps.Keys(x.services)), func(s string) bool { return v.lies(service, s) })
		if !proche {
			return false
		}
		if i == nil {
			i = x
			return false
		}
		i.alertes += x.alertes // Cette alerte fait le pont : c'était le même incident.
		for s, noms := range x.services {
			for n, quand := range noms {
				i.noter(s, n, quand)
			}
		}
		return true
	})
	if i == nil {
		i = &Incident{debut: t, services: map[string]map[string]int{}}
		v.incidents = append(v.incidents, i)
	}
	i.fin = t
	i.alertes++
	i.noter(service, nom, t)
}

func (i *Incident) noter(service, nom string, t int) {
	if i.services[service] == nil {
		i.services[service] = map[string]int{}
	}
	if deja, vu := i.services[service][nom]; !vu || t < deja {
		i.services[service][nom] = t
	}
}

// ---- Chercher la cause : des points, et surtout des raisons ----

func (v *Veilleur) causes(i *Incident) []Cause {
	candidats := Ensemble{}
	for s := range i.services {
		candidats[s] = true
		maps.Copy(candidats, v.sous[s])
	}
	var r []Cause
	for c := range candidats {
		explique := 0
		for s := range i.services {
			if s == c || v.sous[s][c] {
				explique++
			}
		}
		x := Cause{c, explique * 100 / len(i.services), []string{fmt.Sprintf("explique %d services sur %d", explique, len(i.services))}, []string{}}
		if noms := i.services[c]; noms != nil {
			x.Pour = append(x.Pour, "en alerte : "+strings.Join(slices.Sorted(maps.Keys(noms)), ", "))
			x.Points += 30
			if retard := slices.Min(slices.Collect(maps.Values(noms))) - i.debut; retard > v.Reglages.Retard {
				x.Contre = append(x.Contre, fmt.Sprintf("en alerte %d s après le début", retard))
				x.Points -= 20
			}
		} else {
			x.Contre = append(x.Contre, "aucune alerte sur ce service")
		}
		for _, h := range slices.Backward(v.changements) {
			if h.service != c || h.t < i.debut-HEURE || h.t > i.fin {
				continue
			}
			if h.t <= i.debut {
				x.Pour = append(x.Pour, fmt.Sprintf("changement %d s avant : %s", i.debut-h.t, h.quoi))
				x.Points += 40
			} else {
				x.Contre = append(x.Contre, fmt.Sprintf("changement %d s après : %s", h.t-i.debut, h.quoi))
			}
			break
		}
		r = append(r, x)
	}
	slices.SortFunc(r, func(a, b Cause) int { return cmp.Or(b.Points-a.Points, strings.Compare(a.Service, b.Service)) })
	return r
}

// proposer rend un geste écrit d'avance, pour une cause qui se détache. Sinon, la raison de ne rien proposer.
func (v *Veilleur) proposer(i *Incident, causes []Cause) Objet {
	premiere := causes[0].Service
	if len(causes) > 1 && causes[0].Points-causes[1].Points < v.Reglages.Marge {
		return Objet{"raison": "causes trop proches : " + premiere + ", " + causes[1].Service}
	}
	for _, b := range v.Procedure {
		if _, sonne := i.services[premiere][b.Alerte]; sonne && b.Service == premiere {
			return Objet{"outil": b.Outil, "cible": b.Service, "runbook": b.Nom}
		}
	}
	return Objet{"raison": "aucun runbook pour " + premiere}
}

func (v *Veilleur) bilan() []any {
	r := []Objet{}
	for n, i := range v.incidents {
		causes := v.causes(i)
		r = append(r, Objet{"incident": n + 1, "debut": i.debut, "fin": i.fin, "ouvert": v.t-i.fin <= v.Reglages.Fenetre, "alertes": i.alertes,
			"services": slices.Sorted(maps.Keys(i.services)), "causes": causes[:min(v.Reglages.Causes, len(causes))], "action": v.proposer(i, causes)})
	}
	return []any{Objet{"incidents": r, "silence": v.silence}}
}

// ---- Les événements ----

func (v *Veilleur) traiter(ligne []byte) ([]any, error) {
	var tout any
	d := json.NewDecoder(bytes.NewReader(ligne))
	d.UseNumber() // 1.5 ne doit pas devenir 1.
	if d.Decode(&tout) != nil || d.Decode(new(any)) != io.EOF {
		return nil, errors.New("illisible")
	}
	o, _ := tout.(Objet)
	genres := []string{"mesure", "alerte", "changement", "bilan"}
	k := slices.IndexFunc(genres, func(g string) bool { _, present := o[g]; return present })
	if k < 0 {
		return nil, errors.New("genre inconnu")
	}
	genre := genres[k]
	if genre == "bilan" {
		return v.bilan(), nil
	}
	nom, _ := o[genre].(string)
	service, _ := o["service"].(string)
	if nom == "" {
		return nil, errors.New("champ invalide : " + genre)
	}
	if _, connu := v.Services[service]; !connu {
		return nil, errors.New("service inconnu")
	}
	brut, _ := o["t"].(json.Number)
	t, err := brut.Int64()
	if err != nil || t < 0 {
		return nil, errors.New("champ invalide : t")
	}
	brut, _ = o["v"].(json.Number)
	valeur, err := brut.Float64()
	if genre == "mesure" && err != nil {
		return nil, errors.New("champ invalide : v")
	}
	if int(t) < v.t {
		return nil, errors.New("temps en arrière")
	}
	v.t = int(t)
	switch genre {
	case "mesure":
		return v.mesurer(service, nom, v.t, valeur), nil
	case "alerte":
		v.alerter(service, nom, v.t)
	case "changement":
		v.changements = append(v.changements, Changement{nom, service, v.t})
	}
	return nil, nil
}

func main() {
	log.SetFlags(0)
	brut, err := os.ReadFile(os.Getenv("TOPOLOGIE"))
	if err != nil {
		log.Fatal(err)
	}
	var t Topologie
	if err := json.Unmarshal(brut, &t); err != nil {
		log.Fatal(err)
	}
	v, entree, sortie := NouveauVeilleur(t), bufio.NewReader(os.Stdin), json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	for n := 1; ; n++ {
		ligne, fin := entree.ReadBytes('\n')
		if len(bytes.TrimSpace(ligne)) > 0 {
			reponses, err := v.traiter(ligne)
			if err != nil {
				reponses = []any{Objet{"erreur": fmt.Sprintf("ligne %d : %v", n, err)}}
			}
			for _, r := range reponses {
				if err := sortie.Encode(r); err != nil {
					log.Fatal(err)
				}
			}
		}
		if fin != nil {
			return
		}
	}
}
