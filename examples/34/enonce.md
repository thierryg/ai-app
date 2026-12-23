# Contexte

Votre entreprise utilise une dizaine de projets liés à l'IA, choisis au fil des mois. Personne ne sait lesquels sont encore maintenus. On vous demande un outil pour choisir les prochains et surveiller les actuels.

# Objectifs

- Lire un catalogue daté et en critiquer le contenu.
- Écarter puis classer des candidats, avec une raison pour chaque écart.
- Comparer le catalogue à l'état réel, sans conclure à tort.
- Mesurer la solidité d'un choix et préparer un plan de sortie.

# Prérequis

- Mini-labs 1 et 3 du chapitre 34.
- Appel d'une API HTTP avec délai (chapitres 01 et 02).

# Architecture de départ

Travaillez dans `examples/34/travail/<langage>/`, avec un `Makefile` à trois cibles : `construire`, `commande`, `executer`. Les données se trouvent dans `examples/34/donnees` :

- `catalogue.json` : les fiches, avec `nom`, `couche`, `etat`, `type_licence`, `depot` ;
- `besoin-exemple.json` : un besoin, avec des notes **fictives** à remplacer par les vôtres.

# Contrat d'entrée et de sortie

**`observatoire choisir CATALOGUE BESOIN`** affiche un objet JSON :

```json
{"retenus": [{"nom": "LangGraph", "note": 410}],
 "ecartes": [{"nom": "AutoGen", "raison": "état : archivé"}]}
```

**`observatoire veiller CATALOGUE`** affiche :

```json
{"changements": [{"nom": "MetaGPT", "avant": "actif", "apres": "peu actif"}],
 "deplaces": [], "non_verifies": [], "verifies": 10}
```

| Code de sortie | Sens |
|------|--------------|
| 0 | au moins un retenu, ou aucun changement |
| 1 | aucun retenu, ou au moins un changement |
| 2 | mauvais usage, fichier absent ou illisible |
| 3 | aucun changement, mais au moins un projet non vérifié |

| Variable | Défaut | Rôle |
|--------|--------|------------|
| `GITHUB_API` | `https://api.github.com` | adresse de la forge |
| `GITHUB_TOKEN` | vide | jeton facultatif, à ne jamais afficher |
| `SEUIL_JOURS` | 180 | au-delà, le projet est « peu actif » |
| `AUJOURD_HUI` | date du jour | date de référence |

**Règles de `choisir`.**

1. Seule la couche demandée est examinée.
2. Un état « archivé », « arrêté » ou « introuvable » écarte. Puis la licence, si elle doit être libre. Puis la première note absente, par ordre alphabétique.
3. La note est la moyenne pondérée, en centièmes, arrondie au plus proche.
4. Tri par note décroissante, puis par nom.

**Règles de `veiller`.**

1. Seuls les dépôts hébergés sur `github.com` sont interrogés, l'un après l'autre.
2. Un code 404 donne « introuvable ». Une redirection est suivie et signalée dans `deplaces`.
3. Un code 403 ou 429 arrête les demandes : tous les suivants sont « non vérifiés ».
4. Une panne concerne un seul projet : on continue avec le suivant.

# Travail demandé

## Découverte

**45 minutes.** Lire avant d'écrire.

1. Comptez les fiches par couche, puis par état.
2. Choisissez cinq fiches et ouvrez leur source officielle. Une information a-t-elle changé depuis la date du relevé ?
3. Trouvez une fiche dont la couche vous semble discutable. Défendez votre avis en trois phrases.

## Application

**45 minutes : `choisir`.**

1. Écrivez l'élimination, avec une raison lisible.
2. Ajoutez la note. Vérifiez un cas à la main.
3. Ajoutez le tri et les codes de sortie.

**45 minutes : `veiller`.**

1. Interrogez un seul dépôt et affichez les champs utiles.
2. Calculez l'état observé, puis comparez-le au catalogue.
3. Traitez le quota, la panne et la redirection. Testez-les avec la fausse forge des tests.

## Approfondissement

**45 minutes.** Choisissez un besoin réel de votre entourage.

1. Fixez les poids, puis essayez deux candidats au moins une fois chacun avant de les noter.
2. Faites varier chaque poids de deux points. Le choix tient-il ?
3. Rédigez un plan de sortie d'une page : ce qu'il faut exporter, remplacer et retester, et en combien de temps.

# Critères de réussite

- Les tests communs passent.
- Aucun projet n'est déclaré mort à cause d'un quota ou d'une panne.
- Chaque candidat écarté l'est avec une raison compréhensible par un non-technicien.
- Votre plan de sortie nomme un remplaçant et une durée.

# Commande de test

```bash
SOLUTION=$PWD/examples/34/travail/python3 \
  python3 -m unittest discover -s examples/34/tests -v
```

Les tests démarrent leur propre forge. Aucun accès à Internet n'est nécessaire.

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte | 45 min |
| Application : choisir | 45 min |
| Application : veiller | 45 min |
| Approfondissement | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Séparez trois fonctions : demander à la forge, interpréter la réponse, comparer au catalogue. Seule la première a besoin du réseau.
:::

::: {.indice titre="deuxième niveau"}
Pour arrondir sans surprise, restez en nombres entiers : `(200 × somme + total) / (2 × total)`, en division entière.
:::

::: {.indice titre="troisième niveau"}
Un seul booléen, « quota épuisé », suffit à cesser les demandes. Vérifiez-le *avant* l'appel, et non après.
:::
