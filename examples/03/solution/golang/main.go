// Juge de déploiement : promouvoir, attendre ou revenir, d'après des mesures lues sur l'entrée standard.
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
)

// Des pointeurs : un champ absent reste nil, alors qu'un int vaudrait 0 sans rien dire.
type regles struct {
	RequetesMin *int64 `json:"requetes_min"`
	ErreursMax  *int64 `json:"erreurs_max_pour_mille"`
	LenteurMax  *int64 `json:"lenteur_max_pour_cent"`
}

type mesure struct {
	Requetes *int64 `json:"requetes"`
	Echecs   *int64 `json:"echecs"`
	P95      *int64 `json:"p95_ms"`
}

type entree struct {
	Regles    regles `json:"regles"`
	EnPlace   mesure `json:"en_place"`
	Candidate mesure `json:"candidate"`
}

func auMoins(minimum int64, valeurs ...*int64) bool {
	for _, v := range valeurs {
		if v == nil || *v < minimum {
			return false
		}
	}
	return true
}

func (e entree) verifier() error {
	r := e.Regles
	if !auMoins(1, r.RequetesMin) || !auMoins(0, r.ErreursMax) || !auMoins(100, r.LenteurMax) {
		return errors.New("regles : champ absent ou hors limites")
	}
	for _, m := range []mesure{e.EnPlace, e.Candidate} {
		if !auMoins(0, m.Requetes, m.Echecs, m.P95) || *m.Echecs > *m.Requetes {
			return errors.New("mesure : champ absent, négatif ou incohérent")
		}
	}
	return nil
}

func juger(e entree) (decision, raison string, code int) {
	minimum, candidate := *e.Regles.RequetesMin, e.Candidate
	// Ces échecs suffisent déjà à dépasser la limite, même si toutes les requêtes suivantes réussissent.
	if *candidate.Echecs*1000 > *e.Regles.ErreursMax*max(*candidate.Requetes, minimum) {
		return "revenir", "erreurs", 1
	}
	if *candidate.Requetes < minimum {
		return "attendre", "echantillon", 3
	}
	if *e.EnPlace.Requetes < minimum {
		return "attendre", "reference", 3
	}
	if *candidate.P95*100 > *e.Regles.LenteurMax**e.EnPlace.P95 {
		return "revenir", "lenteur", 1
	}
	return "promouvoir", "sain", 0
}

func main() {
	var e entree
	err := json.NewDecoder(os.Stdin).Decode(&e)
	if err == nil {
		err = e.verifier()
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "mesures invalides :", err)
		os.Exit(2)
	}
	decision, raison, code := juger(e)
	fmt.Printf("{\"decision\": %q, \"raison\": %q}\n", decision, raison)
	os.Exit(code)
}
