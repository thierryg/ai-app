// Un superviseur d'agents : il décide, il compte, il arrête, il sait annuler. Une ligne JSON entre, une ligne JSON sort.
// Le journal est la seule mémoire. Au démarrage, on le relit : l'état se refait, arrêt d'urgence compris.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"
	"strings"
)

type objet = map[string]any

type politique struct {
	Boucle    int `json:"boucle"`
	Promotion struct {
		Reussites int `json:"reussites"`
	} `json:"promotion"`
	Outils map[string]struct {
		Classe  string `json:"classe"`
		Inverse string `json:"inverse"`
	} `json:"outils"`
	Agents map[string]struct {
		Niveau    int      `json:"niveau"`
		Plafond   int      `json:"plafond"`
		Perimetre []string `json:"perimetre"`
		Voir      []string `json:"voir"`
		Budget    struct{ Actions, Jetons, Secondes int }
	} `json:"agents"`
}

type agent struct {
	Niveau    int `json:"niveau"`
	Suite     int `json:"suite"`
	Incidents int `json:"incidents"`
}

type mission struct {
	agent, etat            string
	debut, jetons, actions int
	vus                    map[string]int
}

type action struct{ mission, outil, cible, etat, avant string }

// Un fait, tel qu'il est écrit. Un seul type pour tous : les champs absents restent à zéro.
type fait struct {
	Fait      string  `json:"fait"`
	T         int     `json:"t"`
	Mission   string  `json:"mission,omitempty"`
	Agent     string  `json:"agent,omitempty"`
	Outil     string  `json:"outil,omitempty"`
	Cible     string  `json:"cible,omitempty"`
	Arguments *string `json:"arguments,omitempty"`
	Jetons    int     `json:"jetons,omitempty"`
	Signature string  `json:"signature,omitempty"`
	Verdict   string  `json:"verdict,omitempty"`
	Raison    string  `json:"raison,omitempty"`
	Numero    int     `json:"numero,omitempty"`
	Oui       bool    `json:"oui,omitempty"`
	Ok        bool    `json:"ok,omitempty"`
	Avant     string  `json:"avant,omitempty"`
	Etat      string  `json:"etat,omitempty"`
	Par       string  `json:"par,omitempty"`
	Quoi      string  `json:"quoi,omitempty"`
	Motif     string  `json:"motif,omitempty"`
	Vers      int     `json:"vers,omitempty"`
}

type superviseur struct {
	p        politique
	journal  string
	agents   map[string]*agent
	missions map[string]*mission
	ordre    []string // Les missions dans l'ordre d'ouverture : une map de Go n'en a pas.
	actions  []*action
	arret    string
}

var classes = []string{"lecture", "reversible", "irreversible"}
var niveaux = map[int][3]string{1: {"demander", "refuser", "refuser"}, 2: {"faire", "demander", "refuser"}, 3: {"faire", "demander", "demander"},
	4: {"faire", "faire", "demander"}, 5: {"faire", "faire", "faire"}}

func permis(cible string, perimetre []string) bool {
	return slices.ContainsFunc(perimetre, func(p string) bool {
		debut, etoile := strings.CutSuffix(p, "*")
		return cible == p || etoile && strings.HasPrefix(cible, debut)
	})
}

// ---- L'état ne change qu'ici, à partir d'un fait écrit ----
func (s *superviseur) appliquer(f fait) error {
	m, a := s.missions[f.Mission], s.agents[f.Agent]
	numerote := slices.Contains([]string{"accord", "resultat", "annulee"}, f.Fait)
	if numerote && (f.Numero < 1 || f.Numero > len(s.actions)) || m == nil && slices.Contains([]string{"action", "fin"}, f.Fait) || a == nil && slices.Contains([]string{"mission", "incident", "niveau"}, f.Fait) {
		return errors.New("fait sans objet")
	}
	switch f.Fait {
	case "mission":
		s.missions[f.Mission] = &mission{agent: f.Agent, etat: "ouverte", debut: f.T, vus: map[string]int{}}
		s.ordre = append(s.ordre, f.Mission)
	case "action":
		m.jetons += f.Jetons
		m.actions++
		m.vus[f.Signature]++
		etat := map[string]string{"faire": "permise", "demander": "attente"}[f.Verdict]
		if etat == "" {
			etat = "refusee"
		}
		s.actions = append(s.actions, &action{f.Mission, f.Outil, f.Cible, etat, ""})
	case "accord":
		s.actions[f.Numero-1].etat = si(f.Oui, "permise", "refusee")
	case "resultat":
		x := s.actions[f.Numero-1]
		x.etat, x.avant = si(f.Ok, "faite", "ratee"), f.Avant
		if f.Ok && s.p.Outils[x.outil].Classe != "lecture" { // Le monde a changé : relire n'est plus tourner en rond. Refaire, si.
			vus := s.missions[x.mission].vus
			for sig := range vus {
				if outil, _, _ := strings.Cut(sig, " "); s.p.Outils[outil].Classe == "lecture" {
					delete(vus, sig)
				}
			}
		}
	case "annulee":
		s.actions[f.Numero-1].etat = si(f.Ok, "annulee", "faite")
	case "fin":
		m.etat = f.Etat
		x := s.agents[m.agent]
		x.Suite = si(f.Etat == "reussie", x.Suite+1, 0)
	case "incident":
		*a = agent{max(1, a.Niveau-1), 0, a.Incidents + 1}
	case "niveau":
		a.Niveau, a.Suite = f.Vers, 0
	case "arret":
		s.arret = f.Par
	case "reprise":
		s.arret = ""
	default:
		return errors.New("fait inconnu")
	}
	return nil
}

func si[T any](c bool, oui, non T) T {
	if c {
		return oui
	}
	return non
}

func (s *superviseur) noter(f fait) {
	var b bytes.Buffer
	e := json.NewEncoder(&b)
	e.SetEscapeHTML(false)
	err := e.Encode(f)
	if err == nil {
		var j *os.File
		if j, err = os.OpenFile(s.journal, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o600); err == nil {
			_, err = j.Write(b.Bytes()) // D'abord écrire, ensuite agir.
			err = errors.Join(err, j.Close())
		}
	}
	if err == nil {
		err = s.appliquer(f)
	}
	if err != nil {
		mourir("journal : %v", err) // Sans mémoire, on ne surveille plus rien.
	}
}

func mourir(format string, a ...any) {
	fmt.Fprintf(os.Stderr, format+"\n", a...)
	os.Exit(2)
}

// ---- Les ordres ----
func (s *superviseur) mission(nom, etat string) (*mission, error) {
	m := s.missions[nom]
	if m == nil {
		return nil, errors.New("mission inconnue")
	}
	if etat != "" && m.etat != etat {
		return nil, errors.New("mission " + m.etat)
	}
	return m, nil
}

func (s *superviseur) action(numero int, etat string) (*action, error) {
	if numero < 1 || numero > len(s.actions) {
		return nil, errors.New("action inconnue")
	}
	if a := s.actions[numero-1]; a.etat != etat {
		return nil, errors.New("action " + a.etat)
	}
	return s.actions[numero-1], nil
}

// Un verdict et sa raison. Du plus grave au plus fin : la première règle qui répond a raison.
func (s *superviseur) juger(m *mission, o ordre, signature string) (string, string) {
	regles, niveau := s.p.Agents[m.agent], s.agents[m.agent].Niveau
	outil, connu := s.p.Outils[o.texte("outil")]
	switch {
	case m.actions+1 > regles.Budget.Actions:
		return "arreter", "budget : actions"
	case m.jetons+o.entier("jetons") > regles.Budget.Jetons:
		return "arreter", "budget : jetons"
	case o.entier("t")-m.debut > regles.Budget.Secondes:
		return "arreter", "budget : temps"
	case m.vus[signature]+1 >= s.p.Boucle:
		return "arreter", "boucle"
	case !connu:
		return "refuser", "outil inconnu"
	case !permis(o.texte("cible"), regles.Perimetre) && !(outil.Classe == "lecture" && permis(o.texte("cible"), regles.Voir)):
		return "refuser", "hors du périmètre"
	}
	verdict := niveaux[niveau][slices.Index(classes, outil.Classe)]
	return verdict, si(verdict == "faire", "", fmt.Sprintf("niveau %d, action %s", niveau, outil.Classe))
}

// Ce qu'il faut défaire, du dernier au premier. L'état d'avant voyage avec chaque ligne.
func (s *superviseur) plan(nom string) (gestes, restent []objet) {
	gestes, restent = []objet{}, []objet{}
	for i, a := range slices.Backward(s.actions) {
		outil := s.p.Outils[a.outil]
		if a.mission != nom || a.etat != "faite" || outil.Classe == "lecture" {
			continue
		}
		if outil.Classe == "reversible" {
			gestes = append(gestes, objet{"numero": i + 1, "outil": outil.Inverse, "cible": a.cible, "avant": a.avant})
		} else {
			restent = append(restent, objet{"numero": i + 1, "outil": a.outil, "cible": a.cible})
		}
	}
	return
}

type ordre objet

func (o ordre) texte(c string) string { t, _ := o[c].(string); return t }
func (o ordre) entier(c string) int   { n, _ := o[c].(float64); return int(n) }
func (o ordre) vrai(c string) bool    { b, _ := o[c].(bool); return b }

// Le nom de l'ordre, puis ses champs : e pour entier, s pour texte, S pour texte peut-être vide, b pour booléen, ? pour facultatif.
var ordres = []struct{ nom, champs string }{
	{"ouvrir", "s:ouvrir s:agent e:t"}, {"agir", "s:agir s:outil s:cible e:t ?S:arguments ?e:jetons"}, {"accord", "e:accord b:oui s:par e:t"}, {"resultat", "e:resultat b:ok e:t ?S:avant"},
	{"annuler", "s:annuler"}, {"annulee", "e:annulee b:ok e:t"}, {"fermer", "s:fermer b:reussie e:t"}, {"incident", "s:incident s:quoi e:t"}, {"promouvoir", "s:promouvoir s:par e:t"},
	{"arreter", "s:arreter s:motif e:t"}, {"reprendre", "s:reprendre e:t"}, {"etat", ""}}

func valider(o ordre, champs string) error {
	for _, c := range strings.Fields(champs) {
		genre, nom, _ := strings.Cut(c, ":")
		genre, facultatif := strings.CutPrefix(genre, "?")
		v, present := o[nom]
		if facultatif && !present {
			continue
		}
		t, texte := v.(string)
		n, nombre := v.(float64)
		_, booleen := v.(bool)
		if !(genre == "S" && texte || genre == "s" && texte && t != "" || genre == "b" && booleen || genre == "e" && nombre && n >= 0 && n <= 1<<53 && n == float64(int(n))) {
			return errors.New("champ invalide : " + nom)
		}
	}
	return nil
}

func (s *superviseur) traiter(ligne []byte) (objet, error) {
	var v any
	if json.Unmarshal(ligne, &v) != nil {
		return nil, errors.New("ordre illisible")
	}
	o, _ := v.(objet)
	for _, x := range ordres {
		if _, present := o[x.nom]; present {
			if err := valider(ordre(o), x.champs); err != nil {
				return nil, err
			}
			return s.faire(x.nom, ordre(o))
		}
	}
	return nil, errors.New("ordre inconnu")
}

func (s *superviseur) faire(nom string, o ordre) (objet, error) {
	t, sujet, numero := o.entier("t"), o.texte(nom), o.entier(nom)
	switch nom {
	case "ouvrir":
		if s.arret != "" {
			return nil, errors.New("arrêt d'urgence, par " + s.arret)
		}
		a := s.agents[o.texte("agent")]
		if a == nil {
			return nil, errors.New("agent inconnu")
		}
		if s.missions[sujet] != nil {
			return nil, errors.New("mission déjà ouverte")
		}
		s.noter(fait{Fait: "mission", T: t, Mission: sujet, Agent: o.texte("agent")})
		return objet{"niveau": a.Niveau}, nil
	case "agir":
		m, err := s.mission(sujet, "ouverte")
		if err != nil {
			return nil, err
		}
		arguments := o.texte("arguments")
		signature := o.texte("outil") + " " + o.texte("cible") + " " + arguments
		verdict, raison := s.juger(m, o, signature)
		s.noter(fait{Fait: "action", T: t, Mission: sujet, Outil: o.texte("outil"), Cible: o.texte("cible"), Arguments: &arguments, Jetons: o.entier("jetons"), Signature: signature, Verdict: verdict, Raison: raison})
		if verdict == "arreter" {
			s.noter(fait{Fait: "fin", T: t, Mission: sujet, Etat: "arretee"})
		}
		return objet{"numero": len(s.actions), "verdict": verdict, "raison": raison}, nil
	case "accord":
		a, err := s.action(numero, "attente")
		if err == nil {
			_, err = s.mission(a.mission, "ouverte")
		}
		if err != nil {
			return nil, err
		}
		s.noter(fait{Fait: "accord", T: t, Numero: numero, Oui: o.vrai("oui"), Par: o.texte("par")})
		return objet{"verdict": si(o.vrai("oui"), "faire", "refuser")}, nil
	case "resultat": // Même après un arrêt : ce qui est parti doit être raconté.
		if _, err := s.action(numero, "permise"); err != nil {
			return nil, err
		}
		s.noter(fait{Fait: "resultat", T: t, Numero: numero, Ok: o.vrai("ok"), Avant: o.texte("avant")})
		return objet{"note": true}, nil
	case "annuler":
		if _, err := s.mission(sujet, ""); err != nil {
			return nil, err
		}
		gestes, restent := s.plan(sujet)
		return objet{"gestes": gestes, "irreversibles": restent}, nil
	case "annulee":
		a, err := s.action(numero, "faite")
		if err != nil {
			return nil, err
		}
		if s.p.Outils[a.outil].Classe != "reversible" {
			return nil, errors.New("action irréversible")
		}
		s.noter(fait{Fait: "annulee", T: t, Numero: numero, Ok: o.vrai("ok")})
		gestes, _ := s.plan(a.mission)
		return objet{"reste": len(gestes)}, nil
	case "fermer":
		if _, err := s.mission(sujet, "ouverte"); err != nil {
			return nil, err
		}
		if slices.ContainsFunc(s.actions, func(a *action) bool { return a.mission == sujet && (a.etat == "attente" || a.etat == "permise") }) {
			return nil, errors.New("une action est encore en cours")
		}
		etat := si(o.vrai("reussie"), "reussie", "ratee")
		s.noter(fait{Fait: "fin", T: t, Mission: sujet, Etat: etat})
		return objet{"etat": etat}, nil
	case "incident": // Un dégât constaté après coup, même sur une mission « réussie ». L'agent descend d'un niveau.
		m, err := s.mission(sujet, "")
		if err != nil {
			return nil, err
		}
		s.noter(fait{Fait: "incident", T: t, Mission: sujet, Agent: m.agent, Quoi: o.texte("quoi")})
		return objet{"agent": m.agent, "niveau": s.agents[m.agent].Niveau}, nil
	case "promouvoir":
		a := s.agents[sujet]
		if a == nil {
			return nil, errors.New("agent inconnu")
		}
		if plafond := s.p.Agents[sujet].Plafond; a.Niveau >= plafond {
			return nil, fmt.Errorf("plafond atteint : %d", plafond)
		}
		if a.Suite < s.p.Promotion.Reussites {
			return nil, fmt.Errorf("%d réussites de suite, il en faut %d", a.Suite, s.p.Promotion.Reussites)
		}
		s.noter(fait{Fait: "niveau", T: t, Agent: sujet, Vers: a.Niveau + 1, Par: o.texte("par")})
		return objet{"niveau": a.Niveau}, nil
	case "arreter": // On rend ce qui est déjà parti : personne ne sait encore comment cela finira.
		s.noter(fait{Fait: "arret", T: t, Par: sujet, Motif: o.texte("motif")})
		arretees, enCours := []string{}, []int{}
		for _, n := range s.ordre {
			if s.missions[n].etat == "ouverte" {
				arretees = append(arretees, n)
				s.noter(fait{Fait: "fin", T: t, Mission: n, Etat: "arretee"})
			}
		}
		for i, a := range s.actions {
			if a.etat == "permise" {
				enCours = append(enCours, i+1)
			}
		}
		return objet{"arretees": arretees, "en_cours": enCours}, nil
	case "reprendre":
		if s.arret == "" {
			return nil, errors.New("aucun arrêt en cours")
		}
		if sujet == s.arret {
			return nil, errors.New("une autre personne doit décider de la reprise")
		}
		s.noter(fait{Fait: "reprise", T: t, Par: sujet})
		return objet{"repris": true}, nil
	}
	etats := map[string]string{}
	for n, m := range s.missions {
		etats[n] = m.etat
	}
	return objet{"arret": si[any](s.arret == "", nil, s.arret), "agents": s.agents, "missions": etats}, nil
}

func main() {
	s := &superviseur{journal: os.Getenv("JOURNAL"), agents: map[string]*agent{}, missions: map[string]*mission{}}
	texte, err := os.ReadFile(os.Getenv("POLITIQUE"))
	if err = errors.Join(err, json.Unmarshal(texte, &s.p)); err != nil {
		mourir("politique : %v", err)
	}
	for n, a := range s.p.Agents {
		s.agents[n] = &agent{Niveau: a.Niveau}
	}
	passe, err := os.ReadFile(s.journal)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		mourir("journal : %v", err)
	}
	for i, l := range bytes.Split(passe, []byte("\n")) {
		var f fait
		if len(l) > 0 && (json.Unmarshal(l, &f) != nil || s.appliquer(f) != nil) {
			mourir("journal illisible, ligne %d", i+1)
		}
	}
	entree, sortie := bufio.NewReader(os.Stdin), json.NewEncoder(os.Stdout)
	sortie.SetEscapeHTML(false)
	for {
		l, fin := entree.ReadBytes('\n')
		if len(bytes.TrimSpace(l)) > 0 {
			r, err := s.traiter(l)
			if err != nil {
				r = objet{"erreur": err.Error()}
			}
			if sortie.Encode(r) != nil {
				os.Exit(1)
			}
		}
		if fin != nil {
			if fin != io.EOF {
				mourir("entrée : %v", fin)
			}
			return
		}
	}
}
