// Ingestion documentaire rejouable. La sortie est une fonction de l'entrée : mêmes octets, même résultat.
//
//	./ingerer dossier <sortie> <entrée>...
//	./ingerer messages <sortie>              un message JSON par ligne sur l'entrée standard
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"html"
	"io/fs"
	"log"
	"maps"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

const (
	chaine  = "1" // À changer dès qu'une règle change : le lignage indique alors ce qui est à refaire.
	motsMin = 20
	seuil   = 0.8
)

var (
	motsMax = 120
	secrets = []*regexp.Regexp{regexp.MustCompile(`(?i)(mot de passe|password|api[_ -]?key|jeton|token)\s*[:=]\s*\S{8,}`),
		regexp.MustCompile(`-----BEGIN [A-Z ]*PRIVATE KEY-----`)}
)

type refus struct{ motif, detail string }

func (r refus) Error() string { return r.motif }

func empreinte(octets []byte) string {
	h := sha256.Sum256(octets)
	return hex.EncodeToString(h[:])
}

// --- Des octets au texte propre ---

// Les 32 codes que Windows-1252 ajoute à Latin-1. Cinq ne sont pas attribués.
var cp1252 = [32]rune{0x20AC, 0xFFFD, 0x201A, 0x0192, 0x201E, 0x2026, 0x2020, 0x2021, 0x02C6, 0x2030, 0x0160, 0x2039, 0x0152, 0xFFFD, 0x017D, 0xFFFD,
	0xFFFD, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2013, 0x2014, 0x02DC, 0x2122, 0x0161, 0x203A, 0x0153, 0xFFFD, 0x017E, 0x0178}

func depuis1252(octets []byte) string {
	var b strings.Builder
	for _, o := range octets {
		if o >= 0x80 && o < 0xA0 {
			b.WriteRune(cp1252[o-0x80])
		} else {
			b.WriteRune(rune(o))
		}
	}
	return b.String()
}

func vers1252(texte string) ([]byte, bool) {
	var octets []byte
	for _, r := range texte {
		if r < 0x80 || r >= 0xA0 && r <= 0xFF {
			octets = append(octets, byte(r))
		} else if i := slices.Index(cp1252[:], r); i >= 0 && r != utf8.RuneError {
			octets = append(octets, byte(0x80+i))
		} else {
			return nil, false
		}
	}
	return octets, true
}

// UTF-8 d'abord : un texte Windows-1252 accentué n'y est presque jamais valide.
func decoder(octets []byte) (string, []string) {
	if !utf8.Valid(octets) { // string(octets) ne vérifie rien : l'erreur n'apparaîtrait que bien plus loin.
		return depuis1252(octets), []string{"windows-1252"}
	}
	texte := strings.TrimPrefix(string(octets), "\ufeff")
	// « Ã© » : du UTF-8 lu une fois de trop en Windows-1252. On refait le chemin à l'envers.
	if repare, ok := vers1252(texte); ok && utf8.Valid(repare) && string(repare) != texte {
		return string(repare), []string{"double-encodage"}
	}
	return texte, []string{}
}

type regle struct {
	motif *regexp.Regexp
	par   string
}

var (
	meta       = regexp.MustCompile(`<meta name="(date|equipe)" content="([^"]*)"`)
	reglesHTML = fabriquerRegles()
)

// Les expressions régulières de Go s'exécutent en temps linéaire. En échange, elles n'ont pas de renvoi « \1 » :
// il faut une règle par balise.
func fabriquerRegles() []regle {
	regles := []regle{{regexp.MustCompile(`(?s)<!--.*?-->`), ""}}
	for _, balise := range strings.Fields("script style nav header footer aside form noscript template head") {
		regles = append(regles, regle{regexp.MustCompile(`(?is)<` + balise + `\b.*?</` + balise + `\s*>`), ""})
	}
	regles = append(regles, regle{regexp.MustCompile(`[\s\p{Z}]+`), " "})
	for n := 1; n <= 6; n++ {
		regles = append(regles, regle{regexp.MustCompile(fmt.Sprintf(`(?i)<h%d\b[^>]*>(.*?)</h%d>`, n, n)), "\n\n" + strings.Repeat("#", n) + " $1\n\n"})
	}
	for _, r := range [][2]string{{`(?i)<li\b[^>]*>`, "\n- "}, {`(?i)<tr\b[^>]*>`, "\n|"}, {`(?i)<t[dh]\b[^>]*>`, " "}, {`(?i)</t[dh]>`, " |"},
		{`(?i)</?(p|div|ul|ol|table|br|section|main|article|pre)\b[^>]*>`, "\n\n"}, {`<[^>]+>`, ""}} {
		regles = append(regles, regle{regexp.MustCompile(r[0]), r[1]})
	}
	return regles
}

// Assez pour des pages simples et connues. Une page quelconque demande un vrai analyseur.
func extraireHTML(source string) (string, map[string]string) {
	metas := map[string]string{}
	for _, m := range meta.FindAllStringSubmatch(source, -1) {
		metas[m[1]] = html.UnescapeString(m[2])
	}
	for _, r := range reglesHTML {
		source = r.motif.ReplaceAllString(source, r.par)
	}
	lignes := strings.Split(html.UnescapeString(source), "\n")
	for i, l := range lignes {
		lignes[i] = strings.TrimSpace(espaces.ReplaceAllString(l, " "))
	}
	return strings.Join(lignes, "\n"), metas
}

// La normalisation complète est dans golang.org/x/text, hors de la bibliothèque standard. Cette table compose les lettres
// latines courantes : assez pour le français, pas pour le vietnamien.
var compositions = map[rune][2][]rune{
	0x300: {[]rune("AEIOUaeiou"), []rune("ÀÈÌÒÙàèìòù")}, 0x301: {[]rune("AEIOUYaeiouy"), []rune("ÁÉÍÓÚÝáéíóúý")},
	0x302: {[]rune("AEIOUaeiou"), []rune("ÂÊÎÔÛâêîôû")}, 0x303: {[]rune("ANOano"), []rune("ÃÑÕãñõ")},
	0x308: {[]rune("AEIOUYaeiouy"), []rune("ÄËÏÖÜŸäëïöüÿ")}, 0x30A: {[]rune("Aa"), []rune("Åå")}, 0x327: {[]rune("Cc"), []rune("Çç")}}

func composer(texte string) string {
	var lettres []rune
	for _, r := range texte {
		if table, accent := compositions[r]; accent && len(lettres) > 0 {
			if i := slices.Index(table[0], lettres[len(lettres)-1]); i >= 0 {
				lettres[len(lettres)-1] = table[1][i]
				continue
			}
		}
		lettres = append(lettres, r)
	}
	return string(lettres)
}

var (
	espaces      = regexp.MustCompile(` {2,}`)
	finDeLigne   = regexp.MustCompile(`(?m)[ \t]+$`)
	vides        = regexp.MustCompile(`\n{3,}`)
	remplacement = strings.NewReplacer("\r\n", "\n", "\r", "\n", "\u200b", "", "\u200c", "", "\u200d", "", "\u2060", "", "\ufeff", "", "\u00ad", "",
		"\u00a0", " ", "\u202f", " ", "\u2009", " ")
)

func normaliser(texte string) string {
	texte = finDeLigne.ReplaceAllString(remplacement.Replace(composer(texte)), "")
	return strings.Trim(vides.ReplaceAllString(texte, "\n\n"), "\n")
}

// Sépare les métadonnées placées entre deux lignes « --- ».
func entete(texte string, metas map[string]string) string {
	reste, commence := strings.CutPrefix(texte, "---\n")
	bloc, corps, fini := strings.Cut("\n"+reste, "\n---\n")
	if !commence || !fini {
		return texte
	}
	for ligne := range strings.SplitSeq(bloc, "\n") {
		if nom, valeur, ok := strings.Cut(ligne, ":"); ok {
			metas[nom] = strings.TrimLeftFunc(valeur, unicode.IsSpace)
		}
	}
	return strings.Trim(corps, "\n")
}

func controler(texte string) error {
	if n := strings.Count(texte, "\ufffd"); n > 0 {
		return refus{"illisible", fmt.Sprintf("%d caractères perdus", n)}
	}
	if n := len(strings.Fields(texte)); n < motsMin {
		return refus{"trop_court", fmt.Sprintf("%d mots", n)}
	}
	for _, motif := range secrets {
		if ou := motif.FindStringIndex(texte); ou != nil { // Le détail donne la ligne, jamais la valeur.
			return refus{"secret", fmt.Sprintf("ligne %d", strings.Count(texte[:ou[0]], "\n")+1)}
		}
	}
	return nil
}

type document struct {
	Source      string   `json:"source"`
	Empreinte   string   `json:"empreinte"`
	Chaine      string   `json:"chaine"`
	Corrections []string `json:"corrections"`
	Titre       string   `json:"titre"`
	Date        string   `json:"date"`
	Equipe      string   `json:"equipe"`
	Mots        int      `json:"mots"`
	Fragments   int      `json:"fragments"`
	texte       string
}

var titrePrincipal = regexp.MustCompile(`(?m)^# (.+)$`)

func preparer(source string, octets []byte) (document, error) {
	if len(bytes.TrimSpace(octets)) == 0 {
		return document{}, refus{"vide", "0 octet utile"}
	}
	extension := strings.ToLower(filepath.Ext(source))
	if !slices.Contains([]string{".md", ".txt", ".html"}, extension) {
		return document{}, refus{"format", cmp.Or(extension, "sans extension") + " : extraction nécessaire"}
	}
	texte, corrections := decoder(octets)
	metas := map[string]string{}
	if extension == ".html" {
		texte, metas = extraireHTML(texte)
	}
	texte = entete(normaliser(texte), metas)
	if err := controler(texte); err != nil {
		return document{}, err
	}
	titre := source
	if m := titrePrincipal.FindStringSubmatch(texte); m != nil {
		titre = m[1]
	}
	return document{Source: source, Empreinte: empreinte(octets), Chaine: chaine, Corrections: corrections, Titre: titre,
		Date: metas["date"], Equipe: metas["equipe"], Mots: len(strings.Fields(texte)), texte: texte}, nil
}

// --- Doublons ---

func bardeaux(texte string) map[string]bool {
	mots := strings.FieldsFunc(strings.ToLower(texte), func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsNumber(r) })
	ensemble := map[string]bool{}
	for i := range max(1, len(mots)-4) {
		ensemble[strings.Join(mots[i:min(i+5, len(mots))], " ")] = true
	}
	return ensemble
}

func ressemblance(a, b map[string]bool) float64 {
	communs := 0
	for m := range a {
		if b[m] {
			communs++
		}
	}
	return float64(communs) / float64(len(a)+len(b)-communs)
}

type ecarte struct {
	Source    string `json:"source"`
	Empreinte string `json:"empreinte"`
	Motif     string `json:"motif"`
	Detail    string `json:"detail"`
}

// Garde le plus récent de chaque groupe ; à date égale, le nom le plus court, puis l'ordre alphabétique.
func separerDoublons(documents []document) (gardes []document, refuses []ecarte) {
	slices.SortFunc(documents, func(a, b document) int {
		return cmp.Or(cmp.Compare(b.Date, a.Date), cmp.Compare(len(a.Source), len(b.Source)), cmp.Compare(a.Source, b.Source))
	})
	var ensembles []map[string]bool
suivant:
	for _, d := range documents {
		ensemble := bardeaux(d.texte)
		for i, autre := range gardes {
			if r := ressemblance(ensemble, ensembles[i]); r >= seuil {
				motif := "quasi_doublon"
				if d.texte == autre.texte {
					motif = "doublon"
				}
				refuses = append(refuses, ecarte{d.Source, d.Empreinte, motif, fmt.Sprintf("%s à %d %%", autre.Source, int(r*100))})
				continue suivant
			}
		}
		gardes, ensembles = append(gardes, d), append(ensembles, ensemble)
	}
	return gardes, refuses
}

// --- Découpage ---

var (
	titre  = regexp.MustCompile(`^(#{1,6}) (.*)$`)
	rupture = regexp.MustCompile("^(#{1,6} |```)")
)

type bloc struct {
	titre      bool
	debut, fin int // Numéros de ligne, à partir de 1.
}

// Un tableau ou un bloc de code reste entier.
func blocs(lignes []string) (liste []bloc) {
	vide := func(i int) bool { return strings.TrimSpace(lignes[i]) == "" }
	for i := 0; i < len(lignes); {
		debut := i
		switch {
		case vide(i):
			i++
			continue
		case titre.MatchString(lignes[i]):
			i++
			liste = append(liste, bloc{true, debut + 1, i})
			continue
		case strings.HasPrefix(lignes[i], "```"):
			for i++; i < len(lignes) && !strings.HasPrefix(lignes[i], "```"); i++ {
			}
			i = min(i+1, len(lignes))
		default:
			for i < len(lignes) && !vide(i) && !rupture.MatchString(lignes[i]) {
				i++
			}
		}
		liste = append(liste, bloc{false, debut + 1, i})
	}
	return liste
}

type fragment struct {
	ID        string `json:"id"`
	Source    string `json:"source"`
	Empreinte string `json:"empreinte"`
	Chaine    string `json:"chaine"`
	Titre     string `json:"titre"`
	Debut     int    `json:"debut"`
	Fin       int    `json:"fin"`
	Mots      int    `json:"mots"`
	Date      string `json:"date"`
	Equipe    string `json:"equipe"`
	Texte     string `json:"texte"`
}

// Un fragment ne traverse jamais un titre, et regroupe des blocs entiers jusqu'à motsMax mots.
func decouper(d document) (fragments []fragment) {
	lignes, chemin, vus := strings.Split(d.texte, "\n"), [7]string{}, map[string]int{}
	var courant *fragment
	fermer := func() {
		if courant == nil {
			return
		}
		f := courant
		f.Titre = strings.Join(slices.DeleteFunc(slices.Clone(chemin[:]), func(t string) bool { return t == "" }), " > ")
		f.Texte = strings.Join(lignes[f.Debut-1:f.Fin], "\n")
		vus[f.Titre+"\x00"+f.Texte]++
		// Sans numéro de ligne : corriger une section ne change pas l'identité des autres.
		f.ID = empreinte([]byte(strings.Join([]string{d.Source, f.Titre, strconv.Itoa(vus[f.Titre+"\x00"+f.Texte]), f.Texte}, "\n")))[:16]
		fragments, courant = append(fragments, *f), nil
	}
	for _, b := range blocs(lignes) {
		if b.titre {
			fermer()
			m := titre.FindStringSubmatch(lignes[b.debut-1])
			chemin[len(m[1])] = strings.TrimSpace(m[2])
			clear(chemin[len(m[1])+1:])
			continue
		}
		mots := len(strings.Fields(strings.Join(lignes[b.debut-1:b.fin], " ")))
		if courant != nil && courant.Mots+mots > motsMax {
			fermer()
		}
		if courant == nil {
			courant = &fragment{Source: d.Source, Empreinte: d.Empreinte, Chaine: chaine, Debut: b.debut, Date: d.Date, Equipe: d.Equipe}
		}
		courant.Fin = b.fin
		courant.Mots += mots
	}
	fermer()
	return fragments
}

// --- Sorties ---

// Un lecteur voit l'ancien fichier ou le nouveau, jamais une moitié.
func ecrire(chemin string, contenu []byte) error {
	if err := os.WriteFile(chemin+".tmp", contenu, 0o644); err != nil {
		return err
	}
	return os.Rename(chemin+".tmp", chemin)
}

func ecrireLignes[T any](chemin string, elements []T) error {
	var tampon bytes.Buffer
	sortie := json.NewEncoder(&tampon) // Encode ajoute lui-même le retour à la ligne.
	sortie.SetEscapeHTML(false)
	for _, e := range elements {
		if err := sortie.Encode(e); err != nil {
			return err
		}
	}
	return ecrire(chemin, tampon.Bytes())
}

type bilan struct {
	Documents   int `json:"documents"`
	Fragments   int `json:"fragments"`
	Quarantaine int `json:"quarantaine"`
	refuses     map[string]bool
}

// Recalcule toute la sortie à partir de {source: octets}.
func ingerer(entrees map[string][]byte, sortie string) (bilan, error) {
	var documents []document
	var quarantaine []ecarte
	for _, source := range slices.Sorted(maps.Keys(entrees)) { // L'ordre de parcours d'une map change à chaque exécution.
		d, err := preparer(source, entrees[source])
		var r refus
		if errors.As(err, &r) {
			quarantaine = append(quarantaine, ecarte{source, empreinte(entrees[source]), r.motif, r.detail})
		} else {
			documents = append(documents, d)
		}
	}
	gardes, refuses := separerDoublons(documents)
	quarantaine = append(quarantaine, refuses...)
	slices.SortFunc(gardes, func(a, b document) int { return cmp.Compare(a.Source, b.Source) })
	slices.SortFunc(quarantaine, func(a, b ecarte) int { return cmp.Compare(a.Source, b.Source) })

	textes := filepath.Join(sortie, "textes")
	if err := os.MkdirAll(textes, 0o755); err != nil {
		return bilan{}, err
	}
	var fragments []fragment
	attendus := map[string]bool{}
	for i, d := range gardes {
		nouveaux := decouper(d)
		fragments = append(fragments, nouveaux...)
		gardes[i].Fragments = len(nouveaux)
		attendus[d.Source] = true
		if err := ecrire(filepath.Join(textes, d.Source), []byte(d.texte)); err != nil {
			return bilan{}, err
		}
	}
	presents, err := os.ReadDir(textes)
	for _, f := range presents {
		if !attendus[f.Name()] {
			err = errors.Join(err, os.Remove(filepath.Join(textes, f.Name())))
		}
	}
	err = errors.Join(err, ecrireLignes(filepath.Join(sortie, "documents.jsonl"), gardes),
		ecrireLignes(filepath.Join(sortie, "quarantaine.jsonl"), quarantaine), ecrireLignes(filepath.Join(sortie, "fragments.jsonl"), fragments))
	b := bilan{len(gardes), len(fragments), len(quarantaine), map[string]bool{}}
	for _, q := range quarantaine {
		b.refuses[q.Source] = true
	}
	return b, err
}

// --- Au fil de l'eau ---

type message struct {
	ID      *string `json:"id"`
	Source  string  `json:"source"`
	Version *int64  `json:"version"`
	Action  string  `json:"action"`
	Contenu *string `json:"contenu"`
}

type depose struct {
	Version int64  `json:"version"`
	Action  string `json:"action"`
	Contenu []byte `json:"contenu"` // encoding/json écrit un []byte en base64.
}

var nomSur = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]*$`)

func valider(ligne []byte) (m message, contenu []byte, err error) {
	if err = json.Unmarshal(ligne, &m); err != nil {
		return
	}
	if m.ID == nil || m.Version == nil || !nomSur.MatchString(m.Source) || m.Action != "depot" && m.Action != "suppression" {
		return m, nil, errors.New("message invalide")
	}
	if m.Action == "depot" {
		if m.Contenu == nil {
			return m, nil, errors.New("contenu absent")
		}
		contenu, err = base64.StdEncoding.Strict().DecodeString(*m.Contenu)
	}
	return
}

// Chaque message met à jour le dépôt, puis tout est recalculé. Rejouer un message ne change rien.
func suivre(sortie string) error {
	if err := os.MkdirAll(sortie, 0o755); err != nil {
		return err
	}
	chemin, depot := filepath.Join(sortie, "depot.json"), map[string]depose{}
	if octets, err := os.ReadFile(chemin); err == nil {
		if err := json.Unmarshal(octets, &depot); err != nil {
			return err
		}
	} else if !errors.Is(err, fs.ErrNotExist) {
		return err
	}
	recalculer := func() (bilan, error) {
		entrees := map[string][]byte{}
		for source, d := range depot {
			if d.Action == "depot" {
				entrees[source] = d.Contenu
			}
		}
		return ingerer(entrees, sortie)
	}
	if _, err := recalculer(); err != nil { // Répare une sortie laissée incomplète par un arrêt brutal.
		return err
	}
	entree := bufio.NewReader(os.Stdin)
	for {
		ligne, fin := entree.ReadBytes('\n')
		if len(ligne) == 0 && fin != nil {
			return nil
		}
		m, contenu, err := valider(ligne)
		if err != nil {
			fmt.Println(`{"id": null, "resultat": "invalide"}`)
			continue
		}
		connu, present := depot[m.Source]
		resultat := "ancien"
		if present && *m.Version == connu.Version {
			resultat = "deja_vu"
		} else if !present || *m.Version > connu.Version {
			// Une suppression laisse une trace : sans elle, un vieux dépôt en retard ferait revivre le document.
			depot[m.Source] = depose{*m.Version, m.Action, contenu}
			octets, err := json.Marshal(depot) // Les clés d'une map sont triées à l'écriture.
			if err := errors.Join(err, ecrire(chemin, octets)); err != nil {
				return err
			}
			b, err := recalculer()
			if err != nil {
				return err
			}
			switch {
			case m.Action == "suppression":
				resultat = "supprime"
			case b.refuses[m.Source]:
				resultat = "quarantaine"
			default:
				resultat = "ingere"
			}
		}
		id, _ := json.Marshal(*m.ID)
		fmt.Printf("{\"id\": %s, \"resultat\": %q}\n", id, resultat)
	}
}

func lireDossiers(dossiers []string) (map[string][]byte, error) {
	var chemins []string
	for _, dossier := range dossiers {
		fichiers, err := os.ReadDir(dossier)
		if err != nil {
			return nil, err
		}
		for _, f := range fichiers {
			if f.Type().IsRegular() {
				chemins = append(chemins, filepath.Join(dossier, f.Name()))
			}
		}
	}
	slices.Sort(chemins)
	entrees := map[string][]byte{}
	for _, c := range chemins {
		octets, err := os.ReadFile(c)
		if err != nil {
			return nil, err
		}
		entrees[filepath.Base(c)] = octets
	}
	return entrees, nil
}

func main() {
	log.SetFlags(0)
	if n, err := strconv.Atoi(os.Getenv("MOTS_MAX")); err == nil {
		motsMax = n
	}
	a := os.Args[1:]
	switch {
	case len(a) >= 3 && a[0] == "dossier":
		entrees, err := lireDossiers(a[2:])
		if err != nil {
			log.Fatal(err)
		}
		b, err := ingerer(entrees, a[1])
		if err != nil {
			log.Fatal(err)
		}
		json.NewEncoder(os.Stdout).Encode(b)
	case len(a) == 2 && a[0] == "messages":
		if err := suivre(a[1]); err != nil {
			log.Fatal(err)
		}
	default:
		log.Fatal("Usage : ingerer dossier <sortie> <entrée>... | ingerer messages <sortie>")
	}
}
