# Contexte

Le service du chapitre 11 trouve des passages. Les collègues, eux, veulent une réponse. Vous écrivez l'assistant qui lit les passages, répond, prouve ce qu'il dit, et se tait quand il ne sait pas. Vous partez d'une version naïve, puis vous l'améliorez en cinq étapes. **À chaque étape, vous mesurez.**

# Objectifs

- Écrire un RAG naïf et en mesurer les résultats.
- Vérifier par programme chaque citation du modèle.
- Réécrire et décomposer une question.
- Corriger une recherche qui échoue, une fois, puis renoncer proprement.
- Dire, chiffres en main, quelle étape vaut son coût.

# Prérequis

- Mini-labs du chapitre 12 terminés.
- Un langage au choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js et Python.
- Pour les mesures : l'image `cursus-ia/recherche:1`, les modèles du chapitre 11, le moteur du chapitre 5. Les tests n'ont besoin de rien : ils simulent le modèle et la recherche.

# Architecture de départ

- `examples/12/donnees/naif.jsonl` : 46 morceaux de 500 caractères, coupés sans regarder.
- `examples/12/donnees/structure.jsonl` : les 108 fragments du chapitre 11, avec titre et équipe.
- `examples/12/donnees/questions.jsonl` : 54 questions jugées, dont 14 sans réponse dans le corpus.
- `examples/12/workflows/assistant/recherche.py` : le service de recherche, avec un réglage par étape.
- `examples/12/mesures/etapes.py` : le banc de mesure. La variable `PROGRAMME` lui indique votre commande.
- Votre travail : `examples/12/travail/<langage>/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

Le programme lit une demande JSON par ligne, et écrit une réponse JSON par ligne.

| Champ de la demande | Sens |
|------|------------------|
| `question` | texte, obligatoire |
| `historique` | questions précédentes, facultatif |
| `etape` | de 0 à 5, 5 par défaut |

| Champ de la réponse | Sens |
|------|------------------|
| `statut` | `complet`, `partiel`, `absent` ou `erreur` |
| `reponse` | texte, vide si `absent` |
| `citations` | liste de `{"source", "titre", "extrait"}`, vérifiées |
| `annoncees` | nombre de citations proposées par le modèle |
| `passages` | identifiants transmis au modèle, dans l'ordre |
| `recherches` | recherches envoyées, dans l'ordre |

Variables d'environnement : `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `RECHERCHE_URL`, `JETON`.

| Étape | Ce qui s'ajoute | Réglage de la recherche |
|---|-----------------|---------|
| 0 | RAG naïf | `naif`, `dense` |
| 1 | découpage structuré | `structure`, `dense` |
| 2 | recherche hybride | `hybride` |
| 3 | reranking | `reclasser` |
| 4 | réécriture en une à trois recherches | identique |
| 5 | contrôle, une correction, puis « absent » | identique |

**Règles.**

1. Le modèle rend un objet : `citations` d'abord, puis `reponse`, puis `verdict` (`complet`, `partiel` ou `absent`).
2. Les passages sont numérotés à partir de 1. Ils vont dans le message de l'utilisateur, jamais dans la consigne.
3. Une citation est gardée si son extrait figure dans le passage annoncé, sans tenir compte de la casse, des espaces, des guillemets ni de la mise en forme. Trois caractères au moins. Le numéro est faux, mais l'extrait de dix caractères ou plus existe ailleurs ? On corrige la source.
4. Étape 4 : la question d'origine reste la première recherche, sauf s'il y a une conversation. Trois recherches au plus, sans doublon.
5. Plusieurs recherches : on prend un passage de chaque liste à tour de rôle, sans doublon. Cinq passages, plus deux par recherche supplémentaire.
6. Étape 5 : si le verdict n'est pas `complet`, ou si aucune citation n'est vraie, une seule nouvelle recherche. Identique à une ancienne ? On garde la réponse obtenue. Les listes déjà reçues ne sont pas redemandées. Sans aucune citation vraie à la fin, le statut est `absent`.
7. Une panne donne `erreur` pour cette ligne, et le programme continue.

# Travail demandé

## Découverte

**45 minutes : RAG naïf et première mesure.**

1. Démarrez le moteur et la recherche, comme indiqué dans le cours, à la section « Workflow complet ».
2. Écrivez l'étape 0 : chercher, composer, répondre, vérifier les citations.
3. Mesurez : `python3 examples/12/mesures/etapes.py 0 --detail`. Notez le tableau.
4. Prenez deux réponses fausses. Pour chacune, dites si la recherche ou la génération est en cause.

## Application

**45 minutes : étape 1, découpage et métadonnées.** Changez de découpage. Quelle question fausse devient juste, et pourquoi ?

**45 minutes : étape 2, recherche hybride.** Mesurez. Un genre de question recule-t-il ? Expliquez.

**45 minutes : étape 3, reranking.** Mesurez, et regardez la durée médiane.

**30 minutes : étape 4, réécriture de requêtes.** Écrivez la consigne et la fusion à tour de rôle.

## Approfondissement

**30 minutes : étape 5, contrôle correctif et agentique.**

1. Ajoutez la correction, une seule fois.
2. Comparez les étapes 3, 4 et 5 : justesse, silences, durée.
3. Décidez quelle étape vous mettriez en production, et pour quelles questions.

# Critères de réussite

- Les 21 tests communs passent.
- Votre tableau a une ligne par étape, et chaque ligne ne change qu'une chose.
- Aucune réponse affichée sans citation vérifiée à l'étape 5.
- Votre choix final s'appuie sur des chiffres, pas sur une impression.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 12 --langage python3
```

# Durée par étape

Quatre heures en tout, sur deux séances. Les pauses de calcul servent à lire les réponses fausses.

| Étape | Durée |
|--------------|-----|
| Découverte | 45 min |
| Application, étapes 1 à 3 | 2 h 15 |
| Application, étape 4 | 30 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="1, des citations justes sont refusées"}
Le modèle recopie souvent sans les étoiles du Markdown, ou avec une autre apostrophe. Lissez les deux textes de la même façon avant de comparer.
:::

::: {.indice titre="2, le modèle répond sans rien citer"}
Regardez l'ordre des champs du schéma. Un modèle écrit de gauche à droite : s'il répond d'abord, il cherche ensuite de quoi se justifier. Et s'il donne son verdict avant de répondre, il se prononce sans avoir lu.
:::

::: {.indice titre="3, l'étape 5 tourne sans fin"}
Une seule correction. Comptez les appels au modèle : deux dans le cas simple, quatre au plus.
:::
