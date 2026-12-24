# Contexte

Le service informatique veut trier ses messages en cinq catégories. Un premier prompt existe. Chacun propose « sa » formule, et personne ne sait laquelle est la bonne. Vous écrivez le banc d'essai qui tranchera, puis le prompt qui gagnera.

# Objectifs

- Mesurer un prompt sur des cas étiquetés.
- L'améliorer par familles d'erreurs.
- Bloquer automatiquement une régression.
- Reconnaître un surapprentissage.

# Prérequis

- Mini-labs du chapitre 07 terminés.
- Un langage au choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js, Python et Java.
- Le moteur du chapitre 05 pour les mesures réelles. Les tests s'en passent.

# Architecture de départ

- Les cas : `examples/07/donnees/mise-au-point.jsonl` et `test.jsonl`, 30 chacun.
- Le premier prompt : `examples/07/prompts/triage/v1/`.
- Votre travail : `examples/07/travail/banc/` et `examples/07/travail/triage/`.
- Un `Makefile` avec les cibles `construire` et `executer`, comme dans `solution/`.

**Règle du jeu** : n'ouvrez pas `test.jsonl` avant la dernière étape. Ne lisez pas non plus `v2` à `v4`, ce sont les corrigés.

# Contrat d'entrée et de sortie

Une version de prompt est un **dossier** : `consigne.md`, `etiquettes.txt`, et `exemples.jsonl` si elle a des exemples.

| Commande | Sortie standard, une ligne de JSON |
|-------------|-----------|
| `banc evaluer DOSSIER cas.jsonl` | `version`, `reussis`, `total`, `hors_format`, `jetons`, `cas` |
| `banc comparer reference.json candidat.json` | `gagnes`, `perdus`, `p`, `decision` |

Chaque élément de `cas` contient `id`, `attendu`, `obtenu` (ou `null`) et `juste`.

| Variable | Rôle | Défaut |
|---------|-----------|------|
| `LLM_BASE_URL` | adresse, avec `/v1` | obligatoire pour `evaluer` |
| `LLM_MODEL`, `LLM_API_KEY` | modèle et clé | |
| `PARALLELE` | demandes simultanées | 4 |
| `ESSAIS`, `ATTENTE_MS` | reprises sur 429, 5xx et coupure | 3 et 500 |
| `SEUIL` | seuil de décision | 0.05 |

| Code | Sens |
|---|-------------|
| 0 | évaluation complète, ou candidat accepté |
| 1 | évaluation incomplète, aucun rapport |
| 2 | mauvais usage, rien n'est envoyé |
| 3 | candidat refusé : plus de cas perdus que gagnés |
| 4 | indécis |

**Règles.**

1. `{{etiquettes}}` est la seule variable. Une autre variable donne le code 2.
2. Les données vont entre `<message>` et `</message>`. Elles ne peuvent pas fermer la balise.
3. Une réponse est acceptée à la casse, aux accents, aux guillemets et au point final près. Une phrase est hors format.
4. L'empreinte vaut les 12 premiers caractères du SHA-256. On y ajoute, pour chaque fichier présent, dans l'ordre `consigne.md`, `exemples.jsonl`, `etiquettes.txt` : son nom, un retour à la ligne, sa taille en octets, un retour à la ligne, son contenu.
5. Les cas gardent l'ordre du fichier, même en parallèle.
6. `accepter` demande plus de gains que de pertes *et* $p$ inférieur ou égal au seuil.

# Travail demandé

## Découverte

**45 minutes : mesurer un prompt naïf sur 30 cas.**

1. Classez vous-même les dix premiers messages, sans regarder les réponses. Comparez avec votre voisin.
2. Écrivez `evaluer`. Mesurez `v1`.
3. Rangez les erreurs par *famille*. Donnez un nom à chacune.

## Application

**45 minutes : corriger par familles d'erreurs.**

1. Copiez `v1` dans `travail/triage/v2`. Ajoutez une règle pour la famille la plus nombreuse. Mesurez.
2. Recommencez, une modification à la fois. Notez le score, les réponses hors format et les jetons.
3. Ajoutez des exemples *inventés*, un par catégorie. Vérifiez qu'aucun ne figure dans les cas.

**45 minutes : versionner et bloquer les régressions.**

1. Ajoutez l'empreinte. Changez une espace, et constatez.
2. Écrivez `comparer`. Vérifiez à la main le résultat pour 3 gagnés et 1 perdu.
3. Retirez les exemples de votre meilleure version. Le banc doit la refuser.
4. Branchez votre version sur `workflows/publication/publier.py`. Publiez, puis revenez en arrière.

## Approfondissement

**45 minutes : optimiser, et contrôler le surapprentissage.**

1. Lancez `workflows/optimisation/optimiser.py 20`. Relevez le meilleur score et la moyenne.
2. Expliquez pourquoi la première méthode affiche un score plus flatteur.
3. Ouvrez enfin `test.jsonl`. Mesurez **une fois** votre dernière version, et comparez à `v1`.
4. L'écart entre mise au point et test vous surprend-il ? Que feriez-vous avec 300 cas ?

# Critères de réussite

- Les 19 tests communs passent.
- Votre dernière version bat `v1` sur le jeu de test, avec la décision `accepter`.
- Vous pouvez dire ce que chaque phrase de votre prompt corrige.
- Aucun exemple ne provient des cas de notation.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 07 --langage python3
```

# Durée par étape

| Étape | Durée |
|--------------------|------|
| Découverte | 45 min |
| Application, erreurs | 45 min |
| Application, régressions | 45 min |
| Approfondissement | 45 min |

# Indices

::: {.indice titre="1, le parallélisme mélange mes résultats"}
Réservez une case par cas avant de lancer les demandes. Chaque tâche écrit dans *sa* case. En Python, `map` d'un groupe de fils garde déjà l'ordre.
:::

::: {.indice titre="2, mon calcul de p donne l'infini ou zéro"}
Avec 2 000 cas, 2ⁿ dépasse la capacité d'un nombre à virgule. Additionnez des logarithmes. On passe d'un terme au suivant en ajoutant log(n − k) − log(k + 1).
:::

::: {.indice titre="3, mon prompt ne progresse plus"}
Lisez les messages mal classés à voix haute. Deux règles s'appliquent-elles en même temps ? Il manque peut-être un ordre de priorité. Parfois, c'est l'étiquette du cas qui est discutable : corrigez alors le cas, et notez-le.
:::
