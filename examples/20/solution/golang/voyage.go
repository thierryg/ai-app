package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"slices"
	"strings"
	"time"

	"go.temporal.io/sdk/temporal"
	"go.temporal.io/sdk/workflow"
)

// Le workflow : la suite des décisions. Aucun appel réseau, aucune horloge, aucun hasard.

const (
	seuil = 1000
	tours = 6
)

type Demande struct {
	Texte       string   `json:"texte"`
	DelaiAccord *float64 `json:"delai_accord_s"`
}

type Resultat struct {
	ID    string `json:"id"`
	Etat  string `json:"etat"`
	Motif string `json:"motif"`
	Total int    `json:"total"`
}

type Decision struct {
	Accord bool   `json:"accord"`
	Par    string `json:"par"`
}

type Choix struct {
	Train string `json:"train"`
	Hotel string `json:"hotel"`
	Nuits int    `json:"nuits"`
	total int
}

var errAPreciser = errors.New("proposition illisible")

func options(delai time.Duration, essais int32) workflow.ActivityOptions {
	return workflow.ActivityOptions{StartToCloseTimeout: delai, RetryPolicy: &temporal.RetryPolicy{
		InitialInterval: 200 * time.Millisecond, MaximumInterval: 5 * time.Minute, MaximumAttempts: essais}}
}

func Voyage(ctx workflow.Context, demande Demande) (Resultat, error) {
	r := Resultat{ID: workflow.GetInfo(ctx).WorkflowExecution.ID}
	etape := "l'agent prépare"
	if err := workflow.SetQueryHandler(ctx, "ou_en_est", func() (string, error) { return etape, nil }); err != nil {
		return r, err
	}
	choix, err := preparer(ctx, demande.Texte)
	if errors.Is(err, errAPreciser) {
		r.Etat, r.Motif = "à préciser", err.Error()
		return r, nil
	} else if err != nil {
		return r, err
	}
	r.Total = choix.total
	if r.Total >= seuil {
		etape = "attend l'accord"
		delai := 3 * 24 * time.Hour
		if demande.DelaiAccord != nil {
			delai = time.Duration(*demande.DelaiAccord * float64(time.Second))
		}
		var d Decision // Un seul message est lu : la première réponse compte.
		if recu, _ := workflow.GetSignalChannel(ctx, "decider").ReceiveWithTimeout(ctx, delai, &d); !recu {
			r.Etat, r.Motif = "expiré", "personne n'a répondu"
			return r, nil
		}
		if !d.Accord {
			r.Etat, r.Motif = "refusé", "refus de "+d.Par
			return r, nil
		}
	}
	etape = "réserve"
	r.Etat, r.Motif, err = reserver(ctx, r.ID, choix)
	return r, err
}

// La boucle de l'agent. Chaque appel au modèle et à un outil est une activité : aucun n'est payé deux fois.
func preparer(ctx workflow.Context, texte string) (Choix, error) {
	messages, prix := []Message{{Role: "user", Content: &texte}}, map[string]int{}
	catalogue := map[string]string{"chercher_trains": "trains", "chercher_hotels": "hotels"}
	for range tours {
		var reponse Message
		if err := workflow.ExecuteActivity(workflow.WithActivityOptions(ctx, options(time.Minute, 4)), DemanderModele, messages).Get(ctx, &reponse); err != nil {
			return Choix{}, err
		}
		messages = append(messages, reponse)
		if len(reponse.ToolCalls) == 0 {
			return verifier(reponse.Content, prix)
		}
		for _, appel := range reponse.ToolCalls {
			var a struct {
				Ville string `json:"ville"`
			}
			offres := []Offre{}
			quoi, connu := catalogue[appel.Function.Name]
			if connu && json.Unmarshal([]byte(appel.Function.Arguments), &a) == nil && a.Ville != "" {
				if err := workflow.ExecuteActivity(workflow.WithActivityOptions(ctx, options(5*time.Second, 4)), Chercher, quoi, a.Ville).Get(ctx, &offres); err != nil {
					return Choix{}, err
				}
			}
			for _, o := range offres {
				prix[o.Ref] = o.Prix
			}
			lu, err := json.Marshal(offres)
			if err != nil {
				return Choix{}, err
			}
			texte := string(lu)
			messages = append(messages, Message{Role: "tool", ToolCallID: appel.ID, Content: &texte})
		}
	}
	return Choix{}, fmt.Errorf("%w : l'agent n'a pas conclu", errAPreciser)
}

// Le modèle propose. Les prix viennent du catalogue, jamais de sa réponse.
func verifier(contenu *string, prix map[string]int) (Choix, error) {
	var c Choix
	if contenu == nil {
		return c, errAPreciser
	}
	debut, fin := strings.Index(*contenu, "{"), strings.LastIndex(*contenu, "}")
	if debut < 0 || fin < debut || json.Unmarshal([]byte((*contenu)[debut:fin+1]), &c) != nil {
		return c, errAPreciser
	}
	prixTrain, t := prix[c.Train]
	prixHotel, h := prix[c.Hotel]
	if !t || !h || c.Nuits < 1 || c.Nuits > 30 {
		return c, errAPreciser
	}
	c.total = prixTrain + c.Nuits*prixHotel
	return c, nil
}

// La saga : trois actions, et pour chacune son contraire, noté AVANT d'agir.
func reserver(ctx workflow.Context, id string, c Choix) (string, string, error) {
	aDefaire := []string{}
	for _, acte := range []struct {
		action string
		corps  map[string]any
	}{{"trains", map[string]any{"ref": c.Train}}, {"hotels", map[string]any{"ref": c.Hotel, "nuits": c.Nuits}},
		{"paiements", map[string]any{"montant": c.total}}} {
		aDefaire = append(aDefaire, acte.action)
		err := workflow.ExecuteActivity(workflow.WithActivityOptions(ctx, options(5*time.Second, 4)), Faire, acte.action, id+"-"+acte.action, acte.corps).Get(ctx, nil)
		if err == nil {
			continue
		}
		for _, action := range slices.Backward(aDefaire) { // Une annulation ne renonce jamais : zéro veut dire « sans limite ».
			if err := workflow.ExecuteActivity(workflow.WithActivityOptions(ctx, options(5*time.Second, 0)), Annuler, action, id+"-"+action).Get(ctx, nil); err != nil {
				return "", "", err
			}
		}
		return "annulé", acte.action + " : " + errors.Unwrap(err).Error(), nil
	}
	// Ajouté en version 2. Les voyages commencés avant n'ont pas cette étape.
	if workflow.GetVersion(ctx, "prevenir", workflow.DefaultVersion, 1) >= 1 {
		if err := workflow.ExecuteActivity(workflow.WithActivityOptions(ctx, options(5*time.Second, 0)), Faire, "messages", id+"-messages", map[string]any{"texte": "Voyage réservé"}).Get(ctx, nil); err != nil {
			return "", "", err
		}
	}
	return "réservé", "", nil
}
