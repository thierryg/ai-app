// Le service de prévision : une demande par ligne, une réponse par ligne, puis un bilan.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"os"
	"slices"
	"sort"
)

const (
	seuil, horizon, fenetre                 = 90.0, 7, 8
	plancher, assez, psiAlerte, refusAlerte = 1e-4, 200, 0.25, 0.05
	projection                              = 5
)

var (
	roles = []string{"base", "journaux", "sauvegardes", "fichiers"}
	noms  = []string{"utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection", "role_base", "role_journaux", "role_sauvegardes", "role_fichiers"}
)

// refus : la demande ne respecte pas le contrat. Mieux vaut le dire que prévoir faux.
type refus string

func (r refus) Error() string { return string(r) }

type mesure struct{ jour, utilise, ecrit float64 }

type demande struct {
	disque, role string
	capacite     float64
	m            []mesure
}

func nombre(objet map[string]any, cle string, entier bool) (float64, error) {
	v, ok := objet[cle].(float64)
	if !ok || (entier && v != math.Trunc(v)) {
		return 0, refus("champ")
	}
	return v, nil
}

// lire va du texte à une demande vérifiée. Le premier défaut trouvé est annoncé.
func lire(ligne []byte) (demande, error) {
	var d demande
	var objet map[string]any
	if json.Unmarshal(ligne, &objet) != nil || objet == nil {
		return d, refus("json")
	}
	mesures, liste := objet["mesures"].([]any)
	d.disque, _ = objet["disque"].(string)
	role, texte := objet["role"].(string)
	d.role = role
	var err error
	if d.capacite, err = nombre(objet, "capacite_gio", false); err != nil || !liste || !texte || d.disque == "" {
		return d, refus("champ")
	}
	for _, brut := range mesures {
		o, ok := brut.(map[string]any)
		jour, e1 := nombre(o, "jour", true)
		utilise, e2 := nombre(o, "utilise_pct", false)
		ecrit, e3 := nombre(o, "ecrit_gio", false)
		if !ok || e1 != nil || e2 != nil || e3 != nil {
			return d, refus("champ")
		}
		d.m = append(d.m, mesure{jour, utilise, ecrit})
	}
	if !slices.Contains(roles, d.role) {
		return d, refus("role")
	}
	if len(d.m) < fenetre {
		return d, refus("historique")
	}
	d.m = d.m[len(d.m)-fenetre:]
	for i := 1; i < fenetre; i++ {
		if d.m[i].jour != d.m[i-1].jour+1 {
			return d, refus("trou")
		}
	}
	if d.capacite <= 0 || slices.ContainsFunc(d.m, func(x mesure) bool { return x.utilise < 0 || x.utilise > 100 || x.ecrit < 0 }) {
		return d, refus("valeur")
	}
	if !slices.ContainsFunc(d.m, func(x mesure) bool { return x.utilise > 1 }) {
		return d, refus("unite")
	}
	return d, nil
}

func variables(d demande) []float64 {
	hausse, ecrit := math.Inf(-1), 0.0
	for i := 1; i < fenetre; i++ {
		hausse = max(hausse, d.m[i].utilise-d.m[i-1].utilise)
		ecrit += d.m[i].ecrit
	}
	ecrit = ecrit / (fenetre - 1) * 100 / d.capacite
	dernier := d.m[fenetre-1].utilise
	x := []float64{dernier, dernier - d.m[fenetre-2].utilise, (dernier - d.m[0].utilise) / (fenetre - 1), hausse, ecrit, dernier + horizon*ecrit}
	for _, r := range roles {
		if r == d.role {
			x = append(x, 1)
		} else {
			x = append(x, 0)
		}
	}
	return x
}

type arbre struct {
	Variable, Gauche, Droite []int
	Seuil, Valeur            []float64
}

type modele struct {
	Format             int
	Version            string
	Variables          []string
	Depart, Pas, Seuil float64
	Arbres             []arbre
	Reference          map[string]struct{ Bornes, Parts []float64 }
}

func (m modele) probabilite(x []float64) float64 {
	somme := m.Depart
	for _, a := range m.Arbres {
		n := 0
		for a.Variable[n] >= 0 {
			if float64(float32(x[a.Variable[n]])) <= a.Seuil[n] { // scikit-learn compare des nombres de 32 bits.
				n = a.Gauche[n]
			} else {
				n = a.Droite[n]
			}
		}
		somme += m.Pas * a.Valeur[n]
	}
	if somme >= 0 {
		return 1 / (1 + math.Exp(-somme))
	}
	return math.Exp(somme) / (1 + math.Exp(somme))
}

func charger(chemin string) (m modele, err error) {
	octets, err := os.ReadFile(chemin)
	if err != nil {
		return m, err
	}
	if err = json.Unmarshal(octets, &m); err != nil {
		return m, err
	}
	if m.Format != 1 || !slices.Equal(m.Variables, noms) {
		return m, errors.New("ce modèle attend d'autres variables que ce programme")
	}
	for _, a := range m.Arbres {
		taille := len(a.Variable)
		if taille == 0 || len(a.Gauche) != taille || len(a.Droite) != taille || len(a.Seuil) != taille || len(a.Valeur) != taille {
			return m, errors.New("arbre incomplet")
		}
		for n, v := range a.Variable {
			if v >= len(noms) || (v >= 0 && (a.Gauche[n] <= n || a.Gauche[n] >= taille || a.Droite[n] <= n || a.Droite[n] >= taille)) {
				return m, errors.New("arbre impossible")
			}
		}
	}
	return m, nil
}

func psi(attendu []float64, compte []int, total int) (ecart float64) {
	for i, part := range attendu {
		a, r := max(part, plancher), max(float64(compte[i])/float64(total), plancher)
		ecart += (r - a) * math.Log(r/a)
	}
	return ecart
}

type reponse struct {
	Disque      string  `json:"disque"`
	Probabilite float64 `json:"probabilite"`
	Alerte      bool    `json:"alerte"`
	Regle       bool    `json:"regle"`
	Version     string  `json:"version"`
}

type bilan struct {
	Lues      int                `json:"lues"`
	Acceptees int                `json:"acceptees"`
	Alertes   int                `json:"alertes"`
	Refus     map[string]int     `json:"refus"`
	Psi       map[string]float64 `json:"psi"`
	Etat      string             `json:"etat"`
	Version   string             `json:"version"`
}

func servir(m modele, entree io.Reader, sortie io.Writer) error {
	b := bilan{Refus: map[string]int{}, Psi: map[string]float64{}, Version: m.Version}
	comptes := map[string][]int{}
	for nom, r := range m.Reference {
		comptes[nom] = make([]int, len(r.Parts))
	}
	ecrire := json.NewEncoder(sortie) // Une ligne par objet, écrite aussitôt.
	lignes := bufio.NewReader(entree)
	for fin := false; !fin; {
		ligne, err := lignes.ReadBytes('\n')
		if err != nil && err != io.EOF {
			return err
		}
		fin = err == io.EOF
		if len(bytes.TrimSpace(ligne)) == 0 {
			continue
		}
		b.Lues++
		d, err := lire(ligne)
		if err != nil {
			b.Refus[err.Error()]++
			if err := ecrire.Encode(map[string]any{"refus": err.Error(), "ligne": b.Lues}); err != nil {
				return err
			}
			continue
		}
		x := variables(d)
		p := m.probabilite(x)
		b.Acceptees++
		if p >= m.Seuil {
			b.Alertes++
		}
		for nom, r := range m.Reference {
			comptes[nom][sort.SearchFloat64s(r.Bornes, x[slices.Index(noms, nom)])]++
		}
		if err := ecrire.Encode(reponse{d.disque, p, p >= m.Seuil, x[projection] >= seuil, m.Version}); err != nil {
			return err
		}
	}
	pire := 0.0
	if b.Acceptees > 0 {
		for nom, r := range m.Reference {
			b.Psi[nom] = psi(r.Parts, comptes[nom], b.Acceptees)
			pire = max(pire, b.Psi[nom])
		}
	}
	switch {
	case b.Lues == 0:
		b.Etat = "vide"
	case float64(b.Lues-b.Acceptees) > refusAlerte*float64(b.Lues):
		b.Etat = "contrat"
	case b.Acceptees < assez:
		b.Etat = "trop_peu"
	case pire >= psiAlerte:
		b.Etat = "derive"
	default:
		b.Etat = "stable"
	}
	return ecrire.Encode(map[string]bilan{"bilan": b})
}

func main() {
	chemin := os.Getenv("MODELE")
	if chemin == "" {
		chemin = "modele.json"
	}
	m, err := charger(chemin)
	if err != nil {
		fmt.Fprintln(os.Stderr, "modèle refusé :", err)
		os.Exit(2)
	}
	if err := servir(m, os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
