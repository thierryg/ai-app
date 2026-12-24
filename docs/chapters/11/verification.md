Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quelle famille de recherche retrouve le mieux une référence comme « KB-4522-B » ? *(objectif : connaître)*

- A. dense
- B. lexicale
- C. interaction tardive
- D. par quartiers

**2.** Que fait un cross-encodeur ? *(objectif : connaître)*

- A. il range les vecteurs par quartiers
- B. il compresse les vecteurs
- C. il lit la question et le texte ensemble
- D. il compte les mots rares

**3.** Dans HNSW, à quoi servent les étages supérieurs ? *(objectif : expliquer)*

- A. à approcher vite la bonne région
- B. à garder les vecteurs supprimés
- C. à stocker les filtres
- D. à trier les réponses

**4.** Avec `ef = 1`, une recherche HNSW rend parfois un mauvais voisin. Pourquoi ? *(objectif : expliquer)*

- A. les vecteurs sont arrondis
- B. l'étage 0 est incomplet
- C. la question n'est pas normalisée
- D. elle s'arrête dès que plus aucun voisin ne rapproche

**5.** Tous les vecteurs ont une longueur de 1. Le produit scalaire et le cosinus : *(objectif : développer)*

- A. donnent des ordres opposés
- B. donnent le même nombre
- C. sont sans rapport
- D. diffèrent d'un facteur 2

**6.** Pourquoi RRF utilise-t-il les rangs ? *(objectif : développer)*

- A. les scores des deux recherches n'ont pas la même échelle
- B. les rangs prennent moins de place
- C. les scores sont secrets
- D. pour ignorer la première réponse

**7.** Où placer le filtre des droits ? *(objectif : développer)*

- A. dans la page web
- B. après la recherche, sur les dix premiers
- C. dans la requête envoyée à l'index, d'après le jeton
- D. dans la consigne du modèle

**8.** La recherche exacte trouve la bonne réponse, l'index approché non. On ajuste d'abord : *(objectif : diagnostiquer)*

- A. le modèle d'embedding
- B. le découpage
- C. le reranker
- D. `ef`

**9.** La recherche exacte ne trouve pas non plus. Que conclure ? *(objectif : diagnostiquer)*

- A. l'index est mal réglé
- B. l'index n'est pas en cause
- C. il faut augmenter `m`
- D. la base est en panne

**10.** 8 000 fragments, un seul programme Python. Premier choix raisonnable : *(objectif : concevoir)*

- A. une recherche exacte en mémoire
- B. un cluster Milvus
- C. IVF avec 4 000 quartiers
- D. un reranker sur les 8 000

# Questions ouvertes

**11.** Citez une force et une limite de chacune des trois approches : lexicale, dense, reranking. *(1,5 point, objectif : connaître)*

**12.** Voici un graphe d'un seul étage, avec la distance de chaque point à la question : P 6, Q 4, R 5, S 1. Liens : P–Q, P–R, R–S. On part de P. Déroulez la recherche avec `ef = 1`, puis `ef = 2`. *(1,5 point, objectif : expliquer)*

**13.** Liste par le sens : X, Y, Z. Liste par les mots : Z, X. Calculez les scores RRF avec k = 60 et donnez l'ordre final. *(1,5 point, objectif : développer)*

**14.** Un collègue annonce : « Notre MRR est passé de 0,75 à 0,86, on met en service. » Quelles deux vérifications demandez-vous avant ? *(1,5 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `chercher(question, fragments, equipes, k)`. `fragments` est une liste de `{"id", "equipe", "vecteur"}`, dont les vecteurs ne sont **pas** normalisés. La fonction rend les `k` meilleurs identifiants selon le cosinus, parmi les équipes permises. À score égal, l'identifiant le plus petit passe devant. Un vecteur nul est ignoré. *(4 points, objectif : développer)*

# Diagnostic

**16.** Trois plaintes, trois relevés. Pour chacune, nommez la cause et le premier remède. *(3 points, objectif : diagnostiquer)*

```text
a) question « pièce SD-4630-C »   index : SD-4631-C en tête   exact : SD-4631-C en tête   BM25 : SD-4630-C en tête
b) question « congé parental »    index : absent des 10       exact : 1er                 réglages : m = 16, ef = 10
c) Léa, équipe paie (1 % de la base) : 0 réponse sur presque toutes ses questions ; Tom, administrateur : 10 réponses
```

# Conception

**17.** Une bibliothèque nationale veut une recherche sur 3 millions de notices, en français et en breton. On cherche par cote (« 8-Z-12045 »), par titre et par thème. Un tiers des notices est réservé au personnel. PostgreSQL est déjà en place. Proposez : familles de recherche, base et raison du choix, mémoire estimée, gestion des droits, façon de prouver que c'est mieux qu'avant. *(3 points, objectif : concevoir)*
