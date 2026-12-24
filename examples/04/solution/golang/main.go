// Tokeniseur BPE, tête d'attention et échantillonneur, sans bibliothèque de calcul.
package main

import (
	"cmp"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"slices"
)

type paire [2]int // Un tableau de taille fixe se compare avec ==, et peut servir de clé.

var errDimensions = errors.New("dimensions incompatibles")

func octets(texte string) []int {
	ids := make([]int, len(texte)) // len compte des octets, et texte[i] rend un octet : exactement ce qu'il faut.
	for i := range len(texte) {
		ids[i] = int(texte[i])
	}
	return ids
}

func fusionner(ids []int, p paire, nouveau int) []int {
	sortie := make([]int, 0, len(ids))
	for i := 0; i < len(ids); i++ {
		if i+1 < len(ids) && (paire{ids[i], ids[i+1]}) == p {
			sortie = append(sortie, nouveau)
			i++
		} else {
			sortie = append(sortie, ids[i])
		}
	}
	return sortie
}

func entrainer(texte string, nombre int) []paire {
	ids, fusions := octets(texte), []paire{}
	for len(fusions) < nombre {
		vues := map[paire]int{}
		for i := range len(ids) - 1 {
			vues[paire{ids[i], ids[i+1]}]++
		}
		var meilleure paire
		record := 1
		for p, n := range vues { // L'ordre d'une map change à chaque parcours : l'égalité se tranche explicitement.
			if n > record || n == record && n > 1 && slices.Compare(p[:], meilleure[:]) < 0 {
				meilleure, record = p, n
			}
		}
		if record < 2 {
			break
		}
		ids = fusionner(ids, meilleure, 256+len(fusions))
		fusions = append(fusions, meilleure)
	}
	return fusions
}

func encoder(texte string, fusions []paire) []int {
	ids := octets(texte)
	for rang, p := range fusions { // Dans l'ordre de l'apprentissage.
		ids = fusionner(ids, p, 256+rang)
	}
	return ids
}

func decoder(jetons []int, fusions []paire) ([]int, error) {
	table := make([][]int, 256, 256+len(fusions))
	for o := range table {
		table[o] = []int{o}
	}
	connu := func(j int) bool { return j >= 0 && j < len(table) }
	for _, f := range fusions {
		if !connu(f[0]) || !connu(f[1]) {
			return nil, errors.New("fusion inconnue")
		}
		table = append(table, slices.Concat(table[f[0]], table[f[1]])) // Concat recopie : aucune tranche partagée.
	}
	sortie := []int{}
	for _, j := range jetons {
		if !connu(j) {
			return nil, errors.New("jeton inconnu")
		}
		sortie = append(sortie, table[j]...)
	}
	return sortie, nil
}

func softmax(scores []float64) []float64 {
	if len(scores) == 0 {
		return scores
	}
	haut, somme, p := slices.Max(scores), 0.0, make([]float64, len(scores))
	for i, s := range scores {
		p[i] = math.Exp(s - haut) // Sans cette soustraction, exp(1000) déborde.
		somme += p[i]
	}
	for i := range p {
		p[i] /= somme
	}
	return p
}

func rectangulaire(m [][]float64, largeur int) bool {
	return !slices.ContainsFunc(m, func(l []float64) bool { return len(l) != largeur })
}

func attention(q, k, v [][]float64, masque bool) (poids, sortie [][]float64, err error) {
	if len(k) == 0 || len(k[0]) == 0 || len(k) != len(v) || !rectangulaire(q, len(k[0])) || !rectangulaire(k, len(k[0])) || !rectangulaire(v, len(v[0])) {
		return nil, nil, errDimensions
	}
	racine := math.Sqrt(float64(len(k[0])))
	for i, requete := range q {
		scores := make([]float64, len(k))
		for j, cle := range k {
			for c := range cle {
				scores[j] += requete[c] * cle[c]
			}
			scores[j] /= racine
			if masque && j > i {
				scores[j] = math.Inf(-1)
			}
		}
		p, melange := softmax(scores), make([]float64, len(v[0]))
		for j, ligne := range v {
			for c, x := range ligne {
				melange[c] += p[j] * x
			}
		}
		poids, sortie = append(poids, p), append(sortie, melange)
	}
	return poids, sortie, nil
}

func distribution(scores []float64, temperature float64, topK int, topP float64) []float64 {
	ordre := make([]int, len(scores))
	for i := range ordre {
		ordre[i] = i
	}
	slices.SortStableFunc(ordre, func(a, b int) int { return cmp.Compare(scores[b], scores[a]) })
	if temperature == 0 { // Choix glouton. En Go, diviser un flottant par zéro ne lève rien : on obtiendrait NaN.
		ordre, temperature = ordre[:min(1, len(ordre))], 1
	}
	if topK > 0 {
		ordre = ordre[:min(topK, len(ordre))]
	}
	gardes := make([]float64, len(ordre))
	for i, rang := range ordre {
		gardes[i] = scores[rang] / temperature
	}
	p, garde, total := softmax(gardes), 0, 0.0
	for ; garde < len(p) && total < topP; garde++ { // Le plus petit groupe qui atteint top_p.
		total += p[garde]
	}
	resultat := make([]float64, len(scores))
	for i, rang := range ordre[:garde] {
		resultat[rang] = p[i] / total
	}
	return resultat
}

func tirer(probabilites []float64, hasard float64) (int, error) {
	total := 0.0
	for i, p := range probabilites {
		if total += p; hasard < total {
			return i, nil
		}
	}
	for i, p := range slices.Backward(probabilites) { // Les arrondis peuvent laisser un total de 0,9999.
		if p > 0 {
			return i, nil
		}
	}
	return 0, errors.New("aucune probabilité positive")
}

type demande struct {
	Commande     string
	Texte        string
	Nombre       int
	Fusions      []paire
	Jetons       []int
	Q, K, V      [][]float64
	Masque       bool
	Scores       []float64
	Temperature  float64
	TopK         int     `json:"top_k"`
	TopP         float64 `json:"top_p"`
	Probabilites []float64
	Hasard       float64
}

func traiter(d demande) (map[string]any, error) {
	switch d.Commande {
	case "entrainer":
		return map[string]any{"fusions": entrainer(d.Texte, d.Nombre)}, nil
	case "encoder":
		return map[string]any{"jetons": encoder(d.Texte, d.Fusions)}, nil
	case "decoder":
		o, err := decoder(d.Jetons, d.Fusions)
		return map[string]any{"octets": o}, err
	case "attention":
		poids, sortie, err := attention(d.Q, d.K, d.V, d.Masque)
		return map[string]any{"poids": poids, "sortie": sortie}, err
	case "distribution":
		return map[string]any{"probabilites": distribution(d.Scores, d.Temperature, d.TopK, d.TopP)}, nil
	case "tirer":
		jeton, err := tirer(d.Probabilites, d.Hasard)
		return map[string]any{"jeton": jeton}, err
	}
	return nil, errors.New("commande inconnue")
}

func main() {
	var d demande
	err := json.NewDecoder(os.Stdin).Decode(&d)
	var resultat map[string]any
	if err == nil {
		resultat, err = traiter(d)
	}
	if err == nil {
		err = json.NewEncoder(os.Stdout).Encode(resultat)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, "entrée invalide :", err)
		os.Exit(1)
	}
}
