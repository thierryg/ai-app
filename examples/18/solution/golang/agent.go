// L'agent : recevoir une demande, dialoguer avec le modèle, demander l'accord, agir.
package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"maps"
	"net/http"
	"slices"
	"strings"
	"time"
	"unicode/utf8"
)

// ---------------- Le monde ----------------

type Monde struct {
	base   string
	client http.Client
	effet  map[string]bool // Présent : l'outil existe. Vrai : il agit.
	outils []objet
}

func connaitreMonde(base string) (*Monde, error) {
	m := &Monde{base: base, client: http.Client{Timeout: 30 * time.Second}, effet: map[string]bool{}}
	r, err := m.client.Get(base + "/outils")
	if err != nil {
		return nil, err
	}
	defer r.Body.Close()
	var contrats []struct {
		Effet    bool  `json:"effet"`
		Function objet `json:"function"`
	}
	if err := json.NewDecoder(r.Body).Decode(&contrats); err != nil {
		return nil, err
	}
	for _, c := range contrats {
		m.effet[fmt.Sprint(c.Function["name"])] = c.Effet
		m.outils = append(m.outils, objet{"type": "function", "function": c.Function})
	}
	return m, nil
}

func (m *Monde) poster(chemin string, corps any, cle string) (int, objet, error) {
	demande, err := http.NewRequest("POST", m.base+chemin, strings.NewReader(canon(corps)))
	if err != nil {
		return 0, nil, err
	}
	demande.Header.Set("Content-Type", "application/json")
	if cle != "" {
		demande.Header.Set("Idempotency-Key", cle)
	}
	r, err := m.client.Do(demande)
	if err != nil {
		return 0, nil, err
	}
	defer r.Body.Close()
	octets, err := io.ReadAll(io.LimitReader(r.Body, 1<<20))
	if err != nil {
		return 0, nil, err
	}
	v, err := lire(octets)
	o, _ := v.(objet)
	return r.StatusCode, o, err
}

// apercu rend ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux.
func (m *Monde) apercu(outil string, arguments objet) (objet, string, error) {
	code, vu, err := m.poster("/apercu", objet{"outil": outil, "arguments": arguments}, "")
	if err != nil {
		return nil, "", err
	}
	if code != 200 {
		return nil, "", refus(422, "%v", vu["erreur"])
	}
	return vu, empreinte(canon([]any{outil, arguments, vu})), nil
}

// ---------------- Recevoir une demande ----------------

type Decision struct {
	accord           bool
	arguments        objet
	motif, empreinte string
}

// demander vérifie tout, puis lance l'exécution.
func (c *Console) demander(entree objet, qui Personne) (*Fil, error) {
	messages, ok := entree["messages"].([]any)
	run, _ := entree["runId"].(string)
	if !ok || !identifiant.MatchString(run) {
		return nil, refus(400, "threadId, runId et messages sont obligatoires")
	}
	reprise, ok := entree["resume"].([]any)
	if !ok && entree["resume"] != nil || slices.ContainsFunc(reprise, func(r any) bool { _, ok := r.(objet); return !ok }) {
		return nil, refus(400, "resume : une liste d'objets")
	}
	droit := "demander"
	if len(reprise) > 0 {
		droit = "approuver"
	}
	if err := exiger(qui, droit); err != nil {
		return nil, err
	}
	ident, _ := entree["threadId"].(string)
	f, err := c.fil(ident, true)
	if err != nil {
		return nil, err
	}
	f.Lock() // Un seul des deux clics passera cette porte.
	defer f.Unlock()
	var question string
	var decisions []Decision
	switch {
	case len(reprise) > 0:
		if canon(reprise) == f.Reprise {
			return f, nil // Le même envoi, une seconde fois : on montre l'exécution déjà lancée.
		}
		if len(f.Attente) == 0 || f.actif {
			return nil, refus(409, "rien à décider : une décision a déjà été prise")
		}
		if decisions, err = lireDecisions(f.Attente, reprise); err != nil {
			return nil, err
		}
		f.Reprise = canon(reprise)
	case f.actif:
		return nil, refus(409, "une exécution est en cours")
	case len(f.Attente) > 0:
		return nil, refus(409, "une décision est attendue")
	default:
		if question, err = derniereQuestion(messages); err != nil {
			return nil, err
		}
	}
	f.actif, f.stop, f.ouverts = true, false, nil
	f.execution = &Execution{change: make(chan struct{})}
	f.par, f.usage = qui.Nom, map[string]int{"inputTokens": 0, "outputTokens": 0, "totalTokens": 0}
	go c.derouler(f, run, question, decisions)
	return f, nil
}

// derniereQuestion : le client envoie tout l'historique. On n'en croit que la dernière phrase, le reste est déjà chez nous.
func derniereQuestion(messages []any) (string, error) {
	if len(messages) > 0 {
		dernier, _ := messages[len(messages)-1].(objet)
		texte, _ := dernier["content"].(string)
		if texte = strings.TrimSpace(texte); dernier["role"] == "user" && texte != "" && utf8.RuneCountInString(texte) <= 4000 {
			return texte, nil
		}
	}
	return "", refus(400, "le dernier message doit être une question, 4000 caractères au plus")
}

// lireDecisions rend une décision par demande en attente, dans le même ordre.
func lireDecisions(attente []Demande, reprise []any) ([]Decision, error) {
	connues, manquantes := map[any]objet{}, []string{}
	for _, r := range reprise {
		if id, ok := r.(objet)["interruptId"].(string); ok {
			connues[id] = r.(objet)
		}
	}
	for _, a := range attente {
		if connues[a.ID] == nil {
			manquantes = append(manquantes, a.ID)
		}
	}
	if len(manquantes) > 0 {
		return nil, refus(422, "sans réponse : %s", strings.Join(manquantes, ", "))
	}
	var decisions []Decision
	for _, a := range attente {
		r := connues[a.ID]
		if r["status"] == "cancelled" {
			decisions = append(decisions, Decision{false, a.Arguments, "abandon", ""})
			continue
		}
		if time.Now().After(a.Expire) {
			return nil, refus(410, "cette demande a expiré : abandonnez-la")
		}
		corps, _ := r["payload"].(objet)
		accord, tranche := corps["approved"].(bool)
		motif, bonMotif := corps["motif"].(string)
		arguments, bonsArguments := corps["editedArgs"].(objet)
		_, avecMotif := corps["motif"]
		_, avecArguments := corps["editedArgs"]
		if r["status"] != "resolved" || !tranche || avecMotif && !bonMotif || avecArguments && !bonsArguments {
			return nil, refus(422, "réponse attendue : approved, et selon le cas empreinte, motif, editedArgs")
		}
		marque, signe := corps["empreinte"].(string)
		if accord && !signe {
			return nil, refus(422, "un accord porte l'empreinte de l'aperçu affiché")
		}
		if !avecArguments {
			arguments = a.Arguments
		}
		if lettres := []rune(motif); len(lettres) > 300 {
			motif = string(lettres[:300])
		}
		decisions = append(decisions, Decision{accord, arguments, motif, marque})
	}
	return decisions, nil
}

// ---------------- Dérouler une exécution ----------------

func (c *Console) derouler(f *Fil, run, question string, decisions []Decision) {
	if question != "" {
		f.Messages = append(f.Messages, Message{ID: uuid(), Role: "user", Content: question})
	}
	f.emettre("RUN_STARTED", objet{"threadId": f.ident, "runId": run, "protocolVersion": version})
	f.emettre("MESSAGES_SNAPSHOT", objet{"messages": f.Messages})
	f.emettre("STATE_SNAPSHOT", objet{"snapshot": f.Etat})
	attente, err := c.boucler(f, decisions)
	fin := objet{"threadId": f.ident, "runId": run, "usage": []any{f.usage}, "outcome": objet{"type": "success"}}
	var x *Refus
	switch {
	case err == nil:
		f.Attente = attente
		if len(attente) > 0 {
			demandes := []objet{}
			for _, a := range attente {
				demandes = append(demandes, a.interruption())
			}
			fin["outcome"] = objet{"type": "interrupt", "interrupts": demandes}
		}
		f.emettre("RUN_FINISHED", fin)
	default: // Rien ne doit laisser la page attendre pour toujours.
		for len(f.ouverts) > 0 {
			f.fermer()
		}
		f.solder()
		if f.arrete() {
			fin["outcome"] = objet{"type": "cancelled"}
			f.emettre("RUN_FINISHED", fin)
			break
		}
		log.Println("exécution en échec :", err)
		message := "le modèle ou un outil ne répond pas"
		if errors.As(err, &x) {
			message = x.raison
		}
		f.emettre("RUN_ERROR", objet{"message": message, "code": "execution"})
	}
	if err := f.garder(); err != nil {
		log.Println("conversation non gardée :", err)
	}
	f.Lock()
	defer f.Unlock()
	f.actif, f.execution.finie = false, true
	close(f.execution.change)
	f.execution.change = make(chan struct{})
}

func (c *Console) boucler(f *Fil, decisions []Decision) ([]Demande, error) {
	if len(decisions) > 0 {
		if encore, err := c.appliquerTout(f, decisions); err != nil || len(encore) > 0 {
			return encore, err
		}
	}
	for range toursMax {
		f.Etat.Tour++
		f.delta("replace", "/tour", f.Etat.Tour)
		f.ouvrir("STEP_STARTED", "STEP_FINISHED", objet{"stepName": "réflexion"})
		appels, err := c.interroger(f)
		if err != nil {
			return nil, err
		}
		f.fermer()
		if len(appels) == 0 {
			return nil, nil
		}
		f.ouvrir("STEP_STARTED", "STEP_FINISHED", objet{"stepName": "outils"})
		var attente []Demande
		for _, appel := range appels {
			a, err := c.traiter(f, appel)
			if err != nil {
				return nil, err
			}
			if a != nil {
				attente = append(attente, *a)
			}
		}
		f.fermer()
		if len(attente) > 0 {
			return attente, nil
		}
	}
	return nil, refus(500, "arrêt après %d tours", toursMax)
}

func (c *Console) appliquerTout(f *Fil, decisions []Decision) ([]Demande, error) {
	for i, d := range decisions { // D'abord écrire toutes les décisions. Ensuite agir.
		a := f.Attente[i]
		if err := c.registre.noter(objet{"genre": "décision", "fil": f.ident, "appel": a.Appel, "outil": a.Outil, "propose": a.Arguments, "arguments": d.arguments,
			"accord": d.accord, "motif": d.motif, "par": f.par, "vu": a.Apercu["resume"]}); err != nil {
			return nil, err
		}
	}
	f.ouvrir("STEP_STARTED", "STEP_FINISHED", objet{"stepName": "décisions"})
	var encore []Demande
	refusee := false
	for i, d := range decisions { // Dans l'ordre voulu par l'agent : la suite dépend peut-être du début.
		if refusee && d.accord {
			encore = append(encore, *c.redemander(f.Attente[i], "Une action prévue juste avant a été refusée. "))
			continue
		}
		a, err := c.appliquer(f, f.Attente[i], d)
		if err != nil {
			return nil, err
		}
		if a != nil {
			encore = append(encore, *a)
		}
		refusee = refusee || !d.accord
	}
	f.fermer()
	return encore, nil
}

// traiter lit, agit selon la règle, ou rend une demande d'accord.
func (c *Console) traiter(f *Fil, appel Appel) (*Demande, error) {
	if f.arrete() {
		return nil, errAnnule
	}
	erreur := func(texte string) (*Demande, error) {
		f.rendre(appel.ID, canon(objet{"erreur": texte}))
		return nil, nil
	}
	nom := appel.Function.Name
	v, _ := lire([]byte(appel.Function.Arguments))
	arguments, ok := v.(objet)
	if !ok {
		return erreur("arguments illisibles")
	}
	effet, connu := c.monde.effet[nom]
	if !connu {
		return erreur("outil inconnu")
	}
	if !effet {
		lecture := nom
		for _, cle := range slices.Sorted(maps.Keys(arguments)) {
			lecture += fmt.Sprint(" ", arguments[cle])
		}
		f.Etat.Lectures = append(f.Etat.Lectures, lecture)
		f.delta("add", "/lectures/-", lecture)
		_, resultat, err := c.monde.poster("/outils/"+nom, arguments, "")
		if err == nil {
			f.rendre(appel.ID, canon(resultat))
		}
		return nil, err
	}
	apercu, marque, err := c.monde.apercu(nom, arguments)
	if x := (*Refus)(nil); errors.As(err, &x) {
		return erreur(x.raison)
	} else if err != nil {
		return nil, err
	}
	a := Demande{Appel: appel.ID, Outil: nom, Arguments: arguments, Apercu: apercu, Empreinte: marque}
	touches, _ := apercu["touches"].(json.Number)
	if n, err := touches.Int64(); err == nil && apercu["reversible"] == true && n <= int64(c.seuil) {
		if err := c.registre.noter(objet{"genre": "décision", "fil": f.ident, "appel": a.Appel, "outil": nom, "propose": arguments, "arguments": arguments, "accord": true,
			"motif": "réversible, personne n'est touché", "par": "règle", "vu": apercu["resume"]}); err != nil {
			return nil, err
		}
		return c.agir(f, a, arguments, apercu)
	}
	return c.redemander(a, ""), nil
}

// redemander travaille sur une copie : « a » est passée par valeur.
func (c *Console) redemander(a Demande, prevenir string) *Demande {
	a.ID, a.Expire, a.Prevenir = uuid(), time.Now().Add(c.delai), prevenir
	return &a
}

func (a Demande) interruption() objet {
	texte := objet{"type": "string"}
	schema := objet{"type": "object", "required": []string{"approved"}, "properties": objet{"approved": objet{"type": "boolean"}, "empreinte": texte, "motif": texte, "editedArgs": objet{"type": "object"}}}
	return objet{"id": a.ID, "reason": "tool_call", "message": a.Prevenir + fmt.Sprint(a.Apercu["resume"]), "toolCallId": a.Appel, "responseSchema": schema, "expiresAt": iso(a.Expire),
		"metadata": objet{"ag-ui:tool-execution": "server", "outil": a.Outil, "arguments": a.Arguments, "touches": a.Apercu["touches"], "reversible": a.Apercu["reversible"], "empreinte": a.Empreinte}}
}

func (c *Console) appliquer(f *Fil, a Demande, d Decision) (*Demande, error) {
	if f.arrete() {
		return nil, errAnnule
	}
	if !d.accord {
		f.agi(a.Outil, "refusée")
		f.rendre(a.Appel, canon(objet{"refuse_par": f.par, "motif": d.motif, "conseil": "Rien n'a été fait. Ne reproposez pas cette action."}))
		return nil, nil
	}
	apercu, actuelle, err := c.monde.apercu(a.Outil, d.arguments)
	if x := (*Refus)(nil); errors.As(err, &x) {
		return c.redemander(a, "Modification impossible : "+x.raison+". "), nil
	} else if err != nil {
		return nil, err
	}
	if actuelle != d.empreinte { // La personne a dit oui à autre chose que ce qui se passerait.
		a.Arguments, a.Apercu, a.Empreinte = d.arguments, apercu, actuelle
		return c.redemander(a, "La situation a changé. "), nil
	}
	return c.agir(f, a, d.arguments, apercu)
}

func (c *Console) agir(f *Fil, a Demande, arguments, apercu objet) (*Demande, error) {
	action := objet{"outil": a.Outil, "arguments": arguments, "version": apercu["version"]}
	code, resultat, err := c.monde.poster("/actions", action, a.Appel)
	if err != nil { // Réponse perdue : la même clé rend la même réponse, sans agir deux fois.
		code, resultat, err = c.monde.poster("/actions", action, a.Appel)
	}
	if err != nil {
		return nil, errors.Join(refus(502, "%s : résultat inconnu, vérifiez avant de recommencer", a.Outil), c.registre.noter(objet{"genre": "inconnu", "fil": f.ident, "appel": a.Appel, "outil": a.Outil}))
	}
	if code == 409 {
		apercu, marque, err := c.monde.apercu(a.Outil, arguments)
		if err != nil {
			return nil, err
		}
		a.Arguments, a.Apercu, a.Empreinte = arguments, apercu, marque
		return c.redemander(a, "La situation a changé. "), nil
	}
	if err := c.registre.noter(objet{"genre": "résultat", "fil": f.ident, "appel": a.Appel, "outil": a.Outil, "resultat": resultat}); err != nil {
		return nil, err
	}
	issue := "en échec"
	if code == 200 {
		issue = "faite"
	}
	f.agi(a.Outil, issue)
	if canon(arguments) != canon(a.Arguments) {
		resultat["modifie_par_la_personne"] = arguments
	}
	f.rendre(a.Appel, canon(resultat))
	return nil, nil
}

// ---------------- Parler au modèle ----------------

type morceau struct {
	Usage *struct {
		Entree int `json:"prompt_tokens"`
		Sortie int `json:"completion_tokens"`
	} `json:"usage"`
	Choices []struct {
		Delta struct {
			Content   string `json:"content"`
			ToolCalls []struct {
				Index    int `json:"index"`
				Function struct {
					Name      string `json:"name"`
					Arguments string `json:"arguments"`
				} `json:"function"`
			} `json:"tool_calls"`
		} `json:"delta"`
	} `json:"choices"`
}

func (c *Console) corps(f *Fil) objet {
	messages := []objet{{"role": "system", "content": consigne}}
	for _, m := range f.Messages {
		x := objet{"role": m.Role, "content": m.Content}
		if m.Role == "tool" {
			x["tool_call_id"] = m.ToolCallID
		} else if len(m.ToolCalls) > 0 {
			x["tool_calls"] = m.ToolCalls
		}
		messages = append(messages, x)
	}
	return objet{"model": c.nom, "temperature": 0, "stream": true, "stream_options": objet{"include_usage": true}, "tools": c.monde.outils, "messages": messages}
}

// interroger relaie la réponse morceau par morceau. Rend les appels d'outils complets.
func (c *Console) interroger(f *Fil) (complets []Appel, err error) {
	ctx, couper := context.WithCancel(context.Background())
	defer couper()
	silence := time.AfterFunc(2*time.Minute, couper) // Relancé à chaque ligne : seul le silence est limité.
	defer silence.Stop()
	f.Lock()
	f.couper = couper
	arrete := f.stop
	f.Unlock()
	defer func() { f.Lock(); f.couper = nil; f.Unlock() }()
	if arrete {
		return nil, errAnnule
	}
	demande, err := http.NewRequestWithContext(ctx, "POST", c.modele+"/chat/completions", strings.NewReader(canon(c.corps(f))))
	if err != nil {
		return nil, err
	}
	demande.Header.Set("Content-Type", "application/json")
	demande.Header.Set("Authorization", "Bearer "+c.cle)
	r, err := http.DefaultClient.Do(demande)
	if err != nil {
		return nil, err
	}
	defer r.Body.Close()
	if r.StatusCode != 200 {
		return nil, fmt.Errorf("modèle : code %d", r.StatusCode)
	}
	ident, texte := uuid(), ""
	var appels []Appel
	rangs := map[int]int{} // Le numéro donné par le modèle, et la place dans notre liste.
	defer func() {         // Un texte coupé reste dans la conversation. Un appel coupé en deux ne sera jamais exécuté.
		if texte != "" || len(complets) > 0 {
			f.Messages = append(f.Messages, Message{ID: ident, Role: "assistant", Content: texte, ToolCalls: complets})
		}
	}()
	lecteur := bufio.NewReader(r.Body)
	for {
		ligne, err := lecteur.ReadBytes('\n')
		if f.arrete() {
			return nil, errAnnule
		}
		if err != nil {
			return nil, fmt.Errorf("réponse du modèle coupée : %w", err)
		}
		silence.Reset(2 * time.Minute)
		donnee, ok := bytes.CutPrefix(ligne, []byte("data:"))
		if !ok {
			continue
		}
		if donnee = bytes.TrimSpace(donnee); string(donnee) == "[DONE]" {
			break
		}
		var m morceau
		if err := json.Unmarshal(donnee, &m); err != nil {
			return nil, err
		}
		if m.Usage != nil {
			f.usage["inputTokens"] += m.Usage.Entree
			f.usage["outputTokens"] += m.Usage.Sortie
			f.usage["totalTokens"] = f.usage["inputTokens"] + f.usage["outputTokens"]
		}
		if len(m.Choices) == 0 {
			continue
		}
		delta := m.Choices[0].Delta
		if delta.Content != "" {
			if texte == "" {
				f.ouvrir("TEXT_MESSAGE_START", "TEXT_MESSAGE_END", objet{"messageId": ident, "role": "assistant"})
			}
			texte += delta.Content
			f.emettre("TEXT_MESSAGE_CONTENT", objet{"messageId": ident, "delta": delta.Content})
		}
		for _, partie := range delta.ToolCalls {
			rang, connu := rangs[partie.Index]
			if !connu {
				if texte != "" || len(appels) > 0 {
					f.fermer() // On ferme ce qui précède avant d'ouvrir autre chose.
				}
				a := Appel{ID: uuid(), Type: "function"}
				a.Function.Name = partie.Function.Name
				rang = len(appels)
				rangs[partie.Index], appels = rang, append(appels, a)
				f.ouvrir("TOOL_CALL_START", "TOOL_CALL_END", objet{"toolCallId": a.ID, "toolCallName": a.Function.Name, "parentMessageId": ident})
			}
			if bout := partie.Function.Arguments; bout != "" {
				appels[rang].Function.Arguments += bout
				f.emettre("TOOL_CALL_ARGS", objet{"toolCallId": appels[rang].ID, "delta": bout})
			}
		}
	}
	if texte != "" || len(appels) > 0 {
		f.fermer()
	}
	return appels, nil
}
