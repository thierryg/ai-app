# Barème

| Partie | Points |
|------------|------|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | B | A confond les références voisines. C aide un peu, à grand prix. D est un index, pas une famille. |
| 2 | C | A décrit IVF, B la quantification, D BM25. |
| 3 | A | B, C et D n'ont pas de lien avec les étages. |
| 4 | D | A et C changent les distances, pas le parcours. B : l'étage 0 contient tous les points. |
| 5 | B | On divise par 1 et par 1. |
| 6 | A | B est anecdotique. C et D sont faux. |
| 7 | C | A et D se contournent. B laisse des pages presque vides. |
| 8 | D | A, B et C ne changent rien : les vecteurs sont bons, puisque l'exact réussit. |
| 9 | B | A et C supposent un défaut de l'index. D donnerait une erreur, pas une mauvaise réponse. |
| 10 | A | B et C ajoutent des réglages inutiles à cette taille. D prendrait plus d'une heure par question sur notre poste. |

# Questions ouvertes

**11.** 0,25 point par élément. Lexicale : références et noms exacts ; ignore les synonymes. Dense : comprend la reformulation ; confond les codes, ou rend toujours un résultat. Reranking : le plus précis ; lent, donc réservé à peu de candidats.

**12.** Avec `ef = 1` : on visite P (6), on voit Q (4) et R (5), on garde Q. Q n'a pas d'autre voisin. Réponse : Q, fausse (0,75 point). Avec `ef = 2` : on garde Q et R. On visite Q, puis R, qui mène à S (1). Réponse : S (0,75 point).

**13.** X : 1/61 + 1/62 = 0,0325. Z : 1/63 + 1/61 = 0,0323. Y : 1/62 = 0,0161 (1 point). Ordre : X, Z, Y (0,5 point).

**14.** 0,75 point chacune, deux parmi : le score par genre de question, car une moyenne peut cacher une chute ; le nombre et l'origine des questions ; la latence ; le respect des droits ; la comparaison sur les mêmes fragments.

# Exercice de code

**15.** Une solution :

```python
import math

def chercher(question, fragments, equipes, k):
    def cosinus(v):
        return math.sumprod(question, v) / (math.hypot(*question) * math.hypot(*v))
    permis = [f for f in fragments if f["equipe"] in equipes and any(f["vecteur"])]
    permis.sort(key=lambda f: (-cosinus(f["vecteur"]), f["id"]))
    return [f["id"] for f in permis[:k]]
```

| Critère | Points |
|--------------|---|
| Cosinus correct, sans supposer la normalisation | 1,5 |
| Filtre avant de garder les `k` premiers | 1 |
| Ordre stable à égalité | 0,75 |
| Vecteur nul sans erreur | 0,75 |

# Diagnostic

**16.** Un point par plainte : 0,5 pour la cause, 0,5 pour le remède.

a) Le modèle confond deux références : l'exact se trompe comme l'index. Remettre BM25, puis fusionner. Augmenter `ef` ne sert à rien.

b) L'index : l'exact réussit. Augmenter `ef`, par exemple à 100, puis mesurer le rappel. `m` ensuite, si besoin.

c) Le filtre est appliqué après la recherche. Avec 1 % de la base, il ne reste presque rien des dix premiers. Filtrer dans la requête, avec un index sur l'équipe.

# Conception

**17.** Éléments attendus, 0,5 point chacun :

- BM25 ou recherche exacte pour les cotes, vecteurs pour les thèmes, fusion des rangs ;
- un modèle multilingue, **testé** en breton, langue peu dotée ;
- une base justifiée : pgvector, puisque PostgreSQL est là ; Qdrant est accepté si le choix est argumenté ;
- mémoire : 3 millions × 1 024 × 4 octets ≈ 12,3 Go, plus 0,5 Go de liens environ ; ou 4,6 Go avec 384 nombres ;
- droits portés par le compte, filtre dans la requête ;
- preuve : un jeu de questions par genre (cote, titre, thème) et par langue, passé sur l'ancien et le nouveau moteur.
