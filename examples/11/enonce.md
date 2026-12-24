# Contexte

Le support cherche dans 48 fragments de procédures et 60 pièces d'un catalogue. Certains tapent une référence, d'autres racontent leur problème. Vous écrivez un moteur qui sert les deux, puis vous le branchez sur une vraie base vectorielle.

# Objectifs

- Écrire une recherche exacte par similarité, qui servira de référence.
- Écrire BM25, puis fusionner les deux classements.
- Indexer les fragments dans Qdrant, avec un filtre.
- Tracer le rappel contre la latence, et choisir un réglage.

# Prérequis

- Mini-labs 1 et 2 du chapitre 11 terminés.
- Un langage parmi sept : Python, Node.js, Go, Rust, Java, C ou C++.
- Aucun modèle à installer : les vecteurs sont fournis. Les tests simulent Qdrant.

# Architecture de départ

- `examples/11/donnees/corpus.jsonl` : 108 fragments, avec `id`, `source`, `titre`, `equipe`, `texte`.
- `examples/11/donnees/corpus.f32` : leurs vecteurs, à la suite, en nombres de 4 octets, octet de poids faible en premier. La dimension se calcule.
- `questions.jsonl` et `questions.f32` : 60 questions jugées, et leurs vecteurs.
- Votre travail : `examples/11/travail/<langage>/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

| Commande | Effet |
|---------------|---------------|
| `recherche DOSSIER` | une requête JSON par ligne, une réponse JSON par ligne |
| `recherche DOSSIER indexer` | remplit Qdrant, puis affiche `{"indexes": 108}` |

| Champ de la requête | Sens |
|----------|-------------------|
| `mode` | `exacte`, `bm25`, `hybride` ou `qdrant` |
| `question` | texte, obligatoire pour `bm25` et `hybride` |
| `vecteur` | nombres, obligatoire pour les autres modes et `hybride` |
| `k` | de 1 à 100, 5 par défaut |
| `filtre` | facultatif, par exemple `{"equipe": "achats"}` |
| `ef` | facultatif, effort de recherche pour `qdrant` |

La réponse est `{"resultats": [{"id": …, "score": …}]}` ou `{"erreur": …}`. Une erreur n'arrête pas le programme.

**Règles.**

1. Les vecteurs ne sont pas supposés normalisés. Le score exact est le cosinus.
2. Un mot : minuscules, sans accent, « œ » devient « oe », suites de lettres et de chiffres.
3. BM25 porte sur le titre et le texte, avec $k_1 = 1{,}2$ et $b = 0{,}75$. Un mot répété dans la question compte une fois. Un fragment sans aucun mot commun n'apparaît pas.
4. Hybride : les 20 premiers de chaque liste, puis RRF avec $k = 60$ et des rangs comptés à partir de 1.
5. Le filtre s'applique **avant** de garder les premiers. La rareté des mots se calcule sur tout le corpus.
6. À score égal, l'identifiant le plus petit passe devant.
7. Erreurs, vérifiées dans cet ordre : `json`, `mode`, `k`, `question`, `vecteur`, et `qdrant` si la base ne répond pas.
8. Qdrant : adresse, clé et collection viennent de `QDRANT_URL`, `QDRANT_API_KEY` et `COLLECTION`. L'identifiant d'un point est un UUID calculé, pour que réindexer remplace.

# Travail demandé

## Découverte

**45 minutes : recherche exacte par similarité.**

1. Lisez les fragments et leurs vecteurs. Vérifiez la dimension : 1 024.
2. Normalisez au chargement, puis classez par produit scalaire.
3. Que se passe-t-il si vous oubliez l'ordre des octets ?

## Application

**45 minutes : BM25 et fusion des classements.**

1. Construisez l'index inversé.
2. Comparez votre score avec celui du mini-lab 1.
3. Fusionnez, puis comptez les bonnes réponses par genre de question.

**45 minutes : indexer dans Qdrant avec filtres.**

1. Créez la collection, l'index du filtre, puis envoyez les points par lots.
2. Interrogez avec et sans filtre. Comparez avec votre recherche exacte.
3. Indexez une seconde fois : combien de points ?

## Approfondissement

**45 minutes : courbe rappel contre latence.**

1. Lancez `mesures/index.py` sur les 100 000 phrases préparées par le formateur.
2. Placez chaque réglage sur un graphique : rappel en abscisse, latence en ordonnée.
3. Choisissez un réglage pour deux cas : un moteur interne, une détection de fraude. Justifiez.

# Critères de réussite

- Les 16 tests communs passent.
- Les 20 références arrivent en tête avec BM25.
- Qdrant et la recherche exacte donnent les mêmes réponses sur le corpus.
- Votre courbe porte au moins six points, et votre choix s'appuie dessus.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 11 --langage python3
```

# Durée par étape

| Étape | Durée |
|--------|------|
| Découverte | 45 min |
| Application, BM25 et fusion | 45 min |
| Application, Qdrant | 45 min |
| Approfondissement | 45 min |

# Indices

::: {.indice titre="1, des scores exacts absurdes ou infinis"}
Deux causes fréquentes : l'ordre des octets, et une dimension fausse. La dimension vaut taille du fichier / 4 / nombre de fragments.
:::

::: {.indice titre="2, l'ordre change d'une exécution à l'autre"}
Vous parcourez une table de hachage. Triez par score décroissant, *puis* par identifiant.
:::

::: {.indice titre="3, Qdrant refuse la seconde indexation"}
Créer une collection qui existe rend le code 409. Pour cette seule requête, ce n'est pas une erreur.
:::
