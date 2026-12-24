// Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle.
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net/http"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"
)

const (
	k1         = 1.2
	b          = 0.75
	rrf        = 60
	profondeur = 20
)

// Les erreurs annoncées au client. Tout le reste arrête le programme.
var (
	errJSON     = errors.New("json")
	errMode     = errors.New("mode")
	errK        = errors.New("k")
	errQuestion = errors.New("question")
	errVecteur  = errors.New("vecteur")
	errQdrant   = errors.New("qdrant")
)

// La bibliothèque standard de Go ne décompose pas les accents : une table suffit au français.
var sansAccent = strings.NewReplacer("à", "a", "â", "a", "ä", "a", "á", "a", "ã", "a", "å", "a", "ç", "c", "é", "e", "è", "e", "ê", "e", "ë", "e",
	"í", "i", "ì", "i", "î", "i", "ï", "i", "ñ", "n", "ó", "o", "ò", "o", "ô", "o", "ö", "o", "õ", "o", "ú", "u", "ù", "u", "û", "u", "ü", "u",
	"ý", "y", "ÿ", "y", "œ", "oe", "æ", "ae")

// mots : minuscules, sans accents, suites de lettres et de chiffres. La même fonction pour le corpus et la question.
func mots(texte string) []string {
	texte = strings.Map(func(r rune) rune {
		if r >= 0x300 && r <= 0x36f { // Accent écrit à part : on le retire sans couper le mot.
			return -1
		}
		return r
	}, strings.ToLower(texte))
	return strings.FieldsFunc(sansAccent.Replace(texte), func(r rune) bool {
		return !(r >= 'a' && r <= 'z' || r >= '0' && r <= '9')
	})
}

func normaliser(v []float64) ([]float64, error) {
	var somme float64
	for _, x := range v {
		somme += x * x
	}
	longueur := math.Sqrt(somme)
	if longueur == 0 || math.IsInf(longueur, 0) || math.IsNaN(longueur) {
		return nil, errVecteur
	}
	resultat := make([]float64, len(v))
	for i, x := range v {
		resultat[i] = x / longueur
	}
	return resultat, nil
}

type fragment struct {
	ID     string `json:"id"`
	Source string `json:"source"`
	Titre  string `json:"titre"`
	Equipe string `json:"equipe"`
	Texte  string `json:"texte"`
}

type resultat struct {
	ID    string  `json:"id"`
	Score float64 `json:"score"`
}

type moteur struct {
	fragments []fragment
	vecteurs  [][]float64
	dimension int
	normes    []float64
	index     map[string]map[int]float64 // mot : fragment : occurrences
}

func charger(dossier string) (*moteur, error) {
	texte, err := os.ReadFile(filepath.Join(dossier, "corpus.jsonl"))
	if err != nil {
		return nil, err
	}
	m := &moteur{index: map[string]map[int]float64{}}
	lecteur := json.NewDecoder(bytes.NewReader(texte))
	for {
		var f fragment
		if err := lecteur.Decode(&f); err == io.EOF {
			break
		} else if err != nil {
			return nil, err
		}
		m.fragments = append(m.fragments, f)
	}
	octets, err := os.ReadFile(filepath.Join(dossier, "corpus.f32"))
	if err != nil {
		return nil, err
	}
	n := len(m.fragments)
	m.dimension = len(octets) / 4 / n
	var total float64
	tailles := make([]float64, n)
	for i, f := range m.fragments {
		v := make([]float64, m.dimension)
		for j := range v {
			v[j] = float64(math.Float32frombits(binary.LittleEndian.Uint32(octets[4*(i*m.dimension+j):])))
		}
		if v, err = normaliser(v); err != nil {
			return nil, fmt.Errorf("vecteur nul pour %s", f.ID)
		}
		m.vecteurs = append(m.vecteurs, v)
		for _, mot := range mots(f.Titre + "\n" + f.Texte) {
			if m.index[mot] == nil {
				m.index[mot] = map[int]float64{}
			}
			m.index[mot][i]++
			tailles[i]++
			total++
		}
	}
	for _, t := range tailles {
		m.normes = append(m.normes, k1*(1-b+b*t/(total/float64(n))))
	}
	return m, nil
}

// classer : à score égal, l'identifiant décide. Une « map » de Go se parcourt dans un ordre aléatoire.
func (m *moteur) classer(notes map[int]float64, k int) []int {
	ordre := make([]int, 0, len(notes))
	for i := range notes {
		ordre = append(ordre, i)
	}
	slices.SortFunc(ordre, func(x, y int) int {
		return cmp.Or(cmp.Compare(notes[y], notes[x]), cmp.Compare(m.fragments[x].ID, m.fragments[y].ID))
	})
	return ordre[:min(k, len(ordre))]
}

func (m *moteur) permis(filtre map[string]string) map[int]bool {
	resultat := map[int]bool{}
	for i, f := range m.fragments {
		champs := map[string]string{"id": f.ID, "source": f.Source, "titre": f.Titre, "equipe": f.Equipe, "texte": f.Texte}
		garde := true
		for champ, valeur := range filtre {
			garde = garde && champs[champ] == valeur
		}
		if garde {
			resultat[i] = true
		}
	}
	return resultat
}

func (m *moteur) valider(vecteur []float64) ([]float64, error) {
	if len(vecteur) != m.dimension {
		return nil, errVecteur
	}
	return normaliser(vecteur)
}

func (m *moteur) exacte(vecteur []float64, permis map[int]bool) (map[int]float64, error) {
	q, err := m.valider(vecteur)
	if err != nil {
		return nil, err
	}
	notes := map[int]float64{}
	for i := range permis {
		var somme float64
		for j, x := range q {
			somme += x * m.vecteurs[i][j]
		}
		notes[i] = somme
	}
	return notes, nil
}

func (m *moteur) bm25(question string, permis map[int]bool) map[int]float64 {
	notes, vus, n := map[int]float64{}, map[string]bool{}, float64(len(m.fragments))
	for _, mot := range mots(question) {
		if vus[mot] {
			continue
		}
		vus[mot] = true
		presents := m.index[mot]
		p := float64(len(presents))
		rarete := math.Log(1 + (n-p+0.5)/(p+0.5))
		for i, f := range presents {
			if permis[i] {
				notes[i] += rarete * f * (k1 + 1) / (f + m.normes[i])
			}
		}
	}
	return notes
}

func (m *moteur) hybride(question string, vecteur []float64, permis map[int]bool) (map[int]float64, error) {
	sens, err := m.exacte(vecteur, permis)
	if err != nil {
		return nil, err
	}
	notes := map[int]float64{}
	for _, liste := range []map[int]float64{sens, m.bm25(question, permis)} {
		for rang, i := range m.classer(liste, profondeur) {
			notes[i] += 1 / float64(rrf+rang+1)
		}
	}
	return notes, nil
}

// --- Qdrant, par son API HTTP ---

var client = &http.Client{Timeout: 30 * time.Second}

type objet = map[string]any

func collection() string { return "/collections/" + cmp.Or(os.Getenv("COLLECTION"), "fragments") }

func qdrant(methode, chemin string, corps, resultat any) error {
	envoi, err := json.Marshal(corps)
	if err != nil {
		return err
	}
	requete, err := http.NewRequest(methode, os.Getenv("QDRANT_URL")+chemin, bytes.NewReader(envoi))
	if err != nil {
		return errQdrant
	}
	requete.Header.Set("Content-Type", "application/json")
	requete.Header.Set("api-key", os.Getenv("QDRANT_API_KEY"))
	reponse, err := client.Do(requete)
	if err != nil {
		return errQdrant
	}
	defer reponse.Body.Close()
	if methode == http.MethodPut && reponse.StatusCode == http.StatusConflict { // La collection existe déjà.
		return nil
	}
	if reponse.StatusCode != http.StatusOK || json.NewDecoder(reponse.Body).Decode(resultat) != nil {
		return errQdrant
	}
	return nil
}

// numero : Qdrant veut un UUID. On le tire de l'identifiant : réindexer remplace, sans jamais ajouter.
func numero(identifiant string) string {
	somme := sha256.Sum256([]byte(identifiant))
	h := hex.EncodeToString(somme[:])
	return strings.Join([]string{h[:8], h[8:12], h[12:16], h[16:20], h[20:32]}, "-")
}

func (m *moteur) indexer() (int, error) {
	var ignore any
	err := qdrant("PUT", collection(), objet{"vectors": objet{"size": m.dimension, "distance": "Cosine"}}, &ignore)
	if err != nil {
		return 0, err
	}
	// L'index du filtre avant les points : le graphe en tient alors compte.
	if err := qdrant("PUT", collection()+"/index?wait=true", objet{"field_name": "equipe", "field_schema": "keyword"}, &ignore); err != nil {
		return 0, err
	}
	var points []objet
	for i, f := range m.fragments {
		points = append(points, objet{"id": numero(f.ID), "vector": m.vecteurs[i], "payload": f})
	}
	for lot := range slices.Chunk(points, 64) {
		if err := qdrant("PUT", collection()+"/points?wait=true", objet{"points": lot}, &ignore); err != nil {
			return 0, err
		}
	}
	return len(points), nil
}

func (m *moteur) chercherQdrant(r requete, k int) ([]resultat, error) {
	q, err := m.valider(r.Vecteur)
	if err != nil {
		return nil, err
	}
	corps := objet{"query": q, "limit": k, "with_payload": []string{"id"}}
	if len(r.Filtre) > 0 {
		var conditions []objet
		for champ, valeur := range r.Filtre {
			conditions = append(conditions, objet{"key": champ, "match": objet{"value": valeur}})
		}
		corps["filter"] = objet{"must": conditions}
	}
	if r.Ef != nil {
		corps["params"] = objet{"hnsw_ef": *r.Ef}
	}
	var recu struct {
		Result struct {
			Points []struct {
				Score   float64
				Payload struct{ ID string }
			}
		}
	}
	if err := qdrant("POST", collection()+"/points/query", corps, &recu); err != nil {
		return nil, err
	}
	trouves := []resultat{}
	for _, p := range recu.Result.Points {
		trouves = append(trouves, resultat{p.Payload.ID, p.Score})
	}
	return trouves, nil
}

// --- Une requête par ligne ---

type requete struct {
	Mode     string
	K        *int
	Question *string
	Vecteur  []float64
	Filtre   map[string]string
	Ef       *int
}

// Le décodeur de Go dit quel champ a le mauvais type : on le traduit en erreur du contrat.
func decoder(ligne []byte) (r requete, err error) {
	var type_ *json.UnmarshalTypeError
	if err = json.Unmarshal(ligne, &r); errors.As(err, &type_) {
		champ, _, _ := strings.Cut(strings.ToLower(type_.Field), ".")
		if e, connu := map[string]error{"mode": errMode, "k": errK, "question": errQuestion, "vecteur": errVecteur}[champ]; connu {
			return r, e
		}
	}
	if err != nil {
		return r, errJSON
	}
	return r, nil
}

func (m *moteur) repondre(ligne []byte) ([]resultat, error) {
	r, err := decoder(ligne)
	if err != nil {
		return nil, err
	}
	k := 5
	if r.K != nil {
		k = *r.K
	}
	switch {
	case !slices.Contains([]string{"exacte", "bm25", "hybride", "qdrant"}, r.Mode):
		return nil, errMode
	case k < 1 || k > 100:
		return nil, errK
	case (r.Mode == "bm25" || r.Mode == "hybride") && r.Question == nil:
		return nil, errQuestion
	case r.Mode == "qdrant":
		return m.chercherQdrant(r, k)
	}
	permis := m.permis(r.Filtre)
	var notes map[int]float64
	switch r.Mode {
	case "exacte":
		notes, err = m.exacte(r.Vecteur, permis)
	case "bm25":
		notes = m.bm25(*r.Question, permis)
	default:
		notes, err = m.hybride(*r.Question, r.Vecteur, permis)
	}
	if err != nil {
		return nil, err
	}
	trouves := []resultat{} // Jamais « nil » : il deviendrait « null » en JSON.
	for _, i := range m.classer(notes, k) {
		trouves = append(trouves, resultat{m.fragments[i].ID, notes[i]})
	}
	return trouves, nil
}

func arreter(err error) {
	fmt.Fprintln(os.Stderr, "Erreur :", err)
	os.Exit(1)
}

func main() {
	if len(os.Args) != 2 && !(len(os.Args) == 3 && os.Args[2] == "indexer") {
		arreter(errors.New("usage : recherche DOSSIER [indexer]"))
	}
	m, err := charger(os.Args[1])
	if err != nil {
		arreter(err)
	}
	sortie := json.NewEncoder(os.Stdout)
	if len(os.Args) == 3 {
		n, err := m.indexer()
		if err != nil {
			arreter(err)
		}
		sortie.Encode(objet{"indexes": n})
		return
	}
	entree := bufio.NewScanner(os.Stdin)
	entree.Buffer(nil, 16<<20) // Un vecteur de 1 024 nombres dépasse la ligne par défaut de 64 Kio dans certains formats.
	for entree.Scan() {
		if trouves, err := m.repondre(entree.Bytes()); err != nil {
			sortie.Encode(objet{"erreur": err.Error()})
		} else {
			sortie.Encode(objet{"resultats": trouves})
		}
	}
	if err := entree.Err(); err != nil {
		arreter(err)
	}
}
