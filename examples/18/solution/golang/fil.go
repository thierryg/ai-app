// Une conversation, et l'exécution en cours. Une seule à la fois.
package main

import (
	"context"
	"crypto/rand"
	"encoding/json"
	"fmt"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"
)

type Message struct {
	ID         string  `json:"id"`
	Role       string  `json:"role"`
	Content    string  `json:"content"`
	ToolCallID string  `json:"toolCallId,omitempty"`
	ToolCalls  []Appel `json:"toolCalls,omitempty"`
}

type Appel struct {
	ID       string `json:"id"`
	Type     string `json:"type"`
	Function struct {
		Name      string `json:"name"`
		Arguments string `json:"arguments"`
	} `json:"function"`
}

type Etat struct {
	Tour     int      `json:"tour"`
	Lectures []string `json:"lectures"`
	Actions  []objet  `json:"actions"`
}

// Demande : une action qui attend l'accord d'une personne.
type Demande struct {
	ID        string    `json:"id"`
	Appel     string    `json:"appel"`
	Outil     string    `json:"outil"`
	Arguments objet     `json:"arguments"`
	Apercu    objet     `json:"apercu"`
	Empreinte string    `json:"empreinte"`
	Expire    time.Time `json:"expire"`
	Prevenir  string    `json:"prevenir"`
}

// Execution : les événements émis, et un canal fermé à chaque nouveauté. Fermer un canal réveille tous ceux qui l'écoutent.
type Execution struct {
	lignes []json.RawMessage
	finie  bool
	change chan struct{}
}

type ouvert struct {
	fin    string
	champs objet
}

type Fil struct {
	sync.Mutex     // Protège actif, stop, couper et l'exécution. Le reste n'appartient qu'à l'exécution en cours.
	ident, fichier string
	actif, stop    bool
	couper         context.CancelFunc
	execution      *Execution
	ouverts        []ouvert
	par            string
	usage          map[string]int
	garde
}

// garde : ce qui survit à un redémarrage.
type garde struct {
	Messages   []Message         `json:"messages"`
	Etat       Etat              `json:"etat"`
	Attente    []Demande         `json:"attente"`
	Reprise    string            `json:"reprise"` // Les dernières décisions reçues, pour reconnaître un double envoi.
	Evenements []json.RawMessage `json:"evenements"`
}

func uuid() string {
	var o [16]byte
	rand.Read(o[:])
	return fmt.Sprintf("%x", o)
}

func chargerFil(ident, fichier string) (*Fil, error) {
	f := &Fil{ident: ident, fichier: fichier, garde: garde{Messages: []Message{}, Etat: Etat{Lectures: []string{}, Actions: []objet{}}}}
	octets, err := os.ReadFile(fichier)
	if err == nil {
		d := json.NewDecoder(strings.NewReader(string(octets)))
		d.UseNumber()
		err = d.Decode(&f.garde)
	}
	f.execution = &Execution{lignes: f.Evenements, finie: true, change: make(chan struct{})}
	return f, err
}

func (f *Fil) garder() error {
	f.Evenements = f.execution.lignes
	octets, err := json.Marshal(f.garde)
	if err != nil {
		return err
	}
	if err = os.WriteFile(f.fichier+".tmp", octets, 0o600); err != nil {
		return err
	}
	return os.Rename(f.fichier+".tmp", f.fichier) // L'ancien fichier ou le nouveau, jamais une moitié.
}

func (f *Fil) emettre(genre string, champs objet) {
	f.Lock()
	defer f.Unlock()
	e := objet{"type": genre, "timestamp": time.Now().UnixMilli(), "metadata": objet{"seq": len(f.execution.lignes)}}
	for nom, valeur := range champs {
		e[nom] = valeur
	}
	f.execution.lignes = append(f.execution.lignes, json.RawMessage(canon(e)))
	close(f.execution.change)
	f.execution.change = make(chan struct{})
}

// ouvrir émet un début, et retient la fin à émettre.
func (f *Fil) ouvrir(debut, fin string, champs objet) {
	f.emettre(debut, champs)
	reste := objet{}
	for _, nom := range []string{"messageId", "toolCallId", "stepName"} {
		if v, present := champs[nom]; present {
			reste[nom] = v
		}
	}
	f.ouverts = append(f.ouverts, ouvert{fin, reste})
}

func (f *Fil) fermer() {
	dernier := f.ouverts[len(f.ouverts)-1]
	f.ouverts = f.ouverts[:len(f.ouverts)-1]
	f.emettre(dernier.fin, dernier.champs)
}

func (f *Fil) delta(op, chemin string, valeur any) {
	f.emettre("STATE_DELTA", objet{"delta": []objet{{"op": op, "path": chemin, "value": valeur}}})
}

func (f *Fil) agi(outil, issue string) {
	f.Etat.Actions = append(f.Etat.Actions, objet{"outil": outil, "issue": issue})
	f.delta("add", "/actions/-", objet{"outil": outil, "issue": issue})
}

// rendre donne au modèle, et à la page, le résultat d'un appel d'outil.
func (f *Fil) rendre(appel, contenu string) {
	m := Message{ID: uuid(), Role: "tool", ToolCallID: appel, Content: contenu}
	f.Messages = append(f.Messages, m)
	f.emettre("TOOL_CALL_RESULT", objet{"messageId": m.ID, "toolCallId": appel, "content": contenu, "role": "tool"})
}

func (f *Fil) arrete() bool {
	f.Lock()
	defer f.Unlock()
	return f.stop
}

func (f *Fil) annuler() error {
	f.Lock()
	defer f.Unlock()
	if !f.actif {
		return refus(409, "aucune exécution en cours")
	}
	f.stop = true
	if f.couper != nil {
		f.couper() // Fermer la connexion arrête aussi le calcul du modèle.
	}
	return nil
}

// solder répond aux appels restés sans résultat : ils rendraient la conversation illisible pour le modèle.
func (f *Fil) solder() {
	f.Attente = nil
	faits := map[string]bool{}
	for _, m := range f.Messages {
		faits[m.ToolCallID] = true
	}
	for _, m := range f.Messages {
		for _, a := range m.ToolCalls {
			if !faits[a.ID] {
				f.Messages = append(f.Messages, Message{ID: uuid(), Role: "tool", ToolCallID: a.ID, Content: "arrêté avant la fin, résultat inconnu"})
			}
		}
	}
}

// ecouter annonce le port quand il est vraiment ouvert.
func ecouter(s *http.Server) error {
	prise, err := net.Listen("tcp", s.Addr)
	if err != nil {
		return err
	}
	fmt.Println("console prête sur le port", prise.Addr().(*net.TCPAddr).Port)
	return s.Serve(prise)
}
