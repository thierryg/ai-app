// Observatoire : choisir un acteur selon un besoin, surveiller l'état des projets.
package main

import (
	"cmp"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"net/http"
	"os"
	"slices"
	"strconv"
	"strings"
	"time"
)

type Fiche struct {
	Nom         string `json:"nom"`
	Couche      string `json:"couche"`
	Etat        string `json:"etat"`
	TypeLicence string `json:"type_licence"`
	Depot       string `json:"depot"` // Un null JSON devient une chaîne vide.
}

type Besoin struct {
	Couche       string                    `json:"couche"`
	LicenceLibre bool                      `json:"licence_libre"`
	Poids        map[string]int            `json:"poids"`
	Notes        map[string]map[string]int `json:"notes"`
}

type Retenu struct {
	Nom  string `json:"nom"`
	Note int    `json:"note"`
}

type Ecarte struct {
	Nom    string `json:"nom"`
	Raison string `json:"raison"`
}

type Choix struct {
	Retenus []Retenu `json:"retenus"`
	Ecartes []Ecarte `json:"ecartes"`
}

type Changement struct {
	Nom   string `json:"nom"`
	Avant string `json:"avant"`
	Apres string `json:"apres"`
}

type Deplacement struct {
	Nom  string `json:"nom"`
	Vers string `json:"vers"`
}

type Bilan struct {
	Changements []Changement  `json:"changements"`
	Deplaces    []Deplacement `json:"deplaces"`
	NonVerifies []string      `json:"non_verifies"`
	Verifies    int           `json:"verifies"`
}

type Depot struct {
	NomComplet string    `json:"full_name"`
	Archive    bool      `json:"archived"`
	Envoi      time.Time `json:"pushed_at"`
}

func lire(chemin string, cible any) error {
	octets, err := os.ReadFile(chemin)
	if err != nil {
		return err
	}
	return json.Unmarshal(octets, cible)
}

func raisonDEcart(f Fiche, b Besoin) string {
	if slices.Contains([]string{"archivé", "arrêté", "introuvable"}, f.Etat) {
		return "état : " + f.Etat
	}
	if b.LicenceLibre && f.TypeLicence != "libre" {
		return "licence : " + f.TypeLicence
	}
	// L'ordre de parcours d'une map est aléatoire en Go : on trie pour un résultat stable.
	for _, critere := range slices.Sorted(maps.Keys(b.Poids)) {
		if _, present := b.Notes[f.Nom][critere]; !present {
			return "note absente : " + critere
		}
	}
	return ""
}

func choisir(fiches []Fiche, b Besoin) (Choix, int, error) {
	total := 0
	for _, p := range b.Poids {
		total += p
	}
	if total <= 0 {
		return Choix{}, 2, errors.New("la somme des poids doit être positive")
	}
	// Des tranches vides, et non nil : elles s'écrivent [] en JSON, pas null.
	choix := Choix{Retenus: []Retenu{}, Ecartes: []Ecarte{}}
	for _, f := range fiches {
		if f.Couche != b.Couche {
			continue
		}
		if raison := raisonDEcart(f, b); raison != "" {
			choix.Ecartes = append(choix.Ecartes, Ecarte{f.Nom, raison})
			continue
		}
		somme := 0
		for critere, p := range b.Poids {
			somme += p * b.Notes[f.Nom][critere]
		}
		choix.Retenus = append(choix.Retenus, Retenu{f.Nom, (200*somme + total) / (2 * total)})
	}
	slices.SortFunc(choix.Retenus, func(x, y Retenu) int {
		return cmp.Or(cmp.Compare(y.Note, x.Note), cmp.Compare(x.Nom, y.Nom))
	})
	if len(choix.Retenus) == 0 {
		return choix, 1, nil
	}
	return choix, 0, nil
}

// interroger renvoie le code HTTP, ou 0 sans réponse exploitable.
func interroger(client *http.Client, base, depot, jeton string) (int, Depot) {
	var d Depot
	demande, err := http.NewRequest(http.MethodGet, base+"/repos/"+depot, nil)
	if err != nil {
		return 0, d
	}
	demande.Header.Set("User-Agent", "observatoire")
	demande.Header.Set("Accept", "application/vnd.github+json")
	if jeton != "" {
		demande.Header.Set("Authorization", "Bearer "+jeton)
	}
	reponse, err := client.Do(demande)
	if err != nil {
		return 0, d
	}
	defer reponse.Body.Close()
	if reponse.StatusCode == http.StatusOK && json.NewDecoder(reponse.Body).Decode(&d) != nil {
		return 0, d
	}
	return reponse.StatusCode, d
}

func etatObserve(d Depot, jour time.Time, seuil int) string {
	if d.Archive {
		return "archivé"
	}
	if jour.Sub(d.Envoi.UTC().Truncate(24*time.Hour)) > time.Duration(seuil)*24*time.Hour {
		return "peu actif"
	}
	return "actif"
}

func veiller(fiches []Fiche, base, jeton string, jour time.Time, seuil int) (Bilan, int) {
	client := &http.Client{Timeout: 10 * time.Second}
	bilan := Bilan{[]Changement{}, []Deplacement{}, []string{}, 0}
	quotaEpuise := false
	for _, f := range fiches {
		depot, surGithub := strings.CutPrefix(f.Depot, "https://github.com/")
		if !surGithub {
			continue
		}
		code, d := 0, Depot{}
		if !quotaEpuise {
			code, d = interroger(client, base, depot, jeton)
			quotaEpuise = code == http.StatusForbidden || code == http.StatusTooManyRequests
		}
		apres := ""
		switch code {
		case http.StatusOK:
			apres = etatObserve(d, jour, seuil)
			if !strings.EqualFold(d.NomComplet, depot) {
				bilan.Deplaces = append(bilan.Deplaces, Deplacement{f.Nom, d.NomComplet})
			}
		case http.StatusNotFound:
			apres = "introuvable"
		default:
			bilan.NonVerifies = append(bilan.NonVerifies, f.Nom)
			continue
		}
		bilan.Verifies++
		if apres != f.Etat {
			bilan.Changements = append(bilan.Changements, Changement{f.Nom, f.Etat, apres})
		}
	}
	switch {
	case len(bilan.Changements) > 0:
		return bilan, 1
	case len(bilan.NonVerifies) > 0:
		return bilan, 3
	}
	return bilan, 0
}

func variable(nom, defaut string) string {
	return cmp.Or(os.Getenv(nom), defaut)
}

func principal(args []string) (any, int, error) {
	var fiches []Fiche
	switch {
	case len(args) == 3 && args[0] == "choisir":
		var besoin Besoin
		if err := errors.Join(lire(args[1], &fiches), lire(args[2], &besoin)); err != nil {
			return nil, 2, err
		}
		return choisir(fiches, besoin)
	case len(args) == 2 && args[0] == "veiller":
		jour, errJour := time.Parse(time.DateOnly, variable("AUJOURD_HUI", time.Now().UTC().Format(time.DateOnly)))
		seuil, errSeuil := strconv.Atoi(variable("SEUIL_JOURS", "180"))
		if err := errors.Join(lire(args[1], &fiches), errJour, errSeuil); err != nil {
			return nil, 2, err
		}
		bilan, code := veiller(fiches, variable("GITHUB_API", "https://api.github.com"), os.Getenv("GITHUB_TOKEN"), jour, seuil)
		return bilan, code, nil
	}
	return nil, 2, errors.New("usage : observatoire choisir CATALOGUE BESOIN | veiller CATALOGUE")
}

func main() {
	resultat, code, err := principal(os.Args[1:])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	encodeur := json.NewEncoder(os.Stdout)
	encodeur.SetIndent("", " ")
	if encodeur.Encode(resultat) != nil {
		code = 2
	}
	os.Exit(code)
}
