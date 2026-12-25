# Contexte

Vous avez monté une plateforme pièce par pièce, un chapitre après l'autre. Cette fois, personne ne vous dit quelle pièce prendre. Un service réel vous est confié, du premier entretien jusqu'à la panne devant le jury.

**Le sujet par défaut** : l'assistant de support du fil rouge, pour une équipe de votre choix. Il répond à partir de documents, propose des actions, et n'en exécute aucune sans accord.

**Votre propre sujet** est meilleur, s'il remplit quatre conditions : une vraie personne en a besoin ; des données que vous avez le droit d'utiliser ; au moins une action à approuver ; il tient sur votre poste.

# Objectifs

- Défendre une architecture par des mesures.
- Livrer une plateforme qui démarre depuis un clone neuf.
- Rétablir un service que l'on vient de casser devant vous.
- Écrire un dossier qu'une autre équipe pourrait reprendre.

# Prérequis

- Les chapitres 25, 28, 29 et 30.
- Un plan de travail validé par le formateur **avant** la première ligne de code.
- Docker et Compose. Aucune clé payante n'est nécessaire.

# Architecture de départ

| Élément | Ce que vous en faites |
|---|------|
| `dossier/` | huit modèles à remplir ; `dossier/exemple/` montre trois documents réels |
| `workflows/recette/` | votre recette part de celle-ci |
| `solution/` | le juge, en six langages ; vous écrivez le vôtre à l'étape 5 |
| `grille.md` | la note, connue dès le premier jour |
| `fil-rouge/` | les pièces des chapitres précédents, à reprendre, à remplacer ou à refuser |

Reprendre une pièce ne coûte pas de points. Ne pas savoir l'expliquer, si.

# Contrat d'entrée et de sortie

Le **juge** lit un dossier JSON sur l'entrée standard, et rend une ligne JSON par exigence, menace et décision, puis le verdict. Ses champs et ses états sont dans la « Référence technique » du cours. Codes de sortie : 0 recevable, 1 sinon, 2 si le dossier est mal rempli.

# Travail demandé

## Découverte

| Étape | Durée | Ce que vous rendez |
|--|--|-------|
| 1. Cadrage du besoin et des critères de réussite | 45 min | `1-cahier-des-charges.md` : cinq à huit exigences, toutes acceptées par `01_exigence.py` |
| 2. Dossier d'architecture, première version | 45 min | le schéma, le tableau « s'il tombe », trois décisions |
| 3. Analyse de menace | 45 min | huit menaces au moins, une parade testable pour chaque risque de 15 ou plus |
| 4. Analyse de coûts | 45 min | le coût d'une demande réussie, et le volume qui ferait changer d'avis |

## Application

| Étape | Durée | Ce que vous rendez | Chapitres |
|--|--|------|--|
| 5. Socle technique et pipeline | 45 min | le dépôt, le juge, un pipeline qui refuse une exigence sans preuve | 03 |
| 6. Chaîne de données | 45 min | des documents contrôlés, une version, une quarantaine | 10, 26 |
| 7. Recherche et RAG | 45 min | des réponses avec leur source, et « je ne sais pas » | 10, 11 |
| 8. Agent et outils | 45 min | une boucle avec un budget, des outils décrits | 08, 13 |
| 9. Serveur MCP | 45 min | les mêmes outils, pour un autre client | 16 |
| 10. Interface et approbation | 45 min | une personne voit l'action exacte, et décide | 18 |
| 11. Revue intermédiaire avec le formateur | 45 min | les écarts avec le plan, et **une exigence abandonnée ou corrigée** | |
| 12. Workflow durable | 45 min | un travail qui survit à un arrêt brutal | 20 |
| 13. Évaluation automatisée | 45 min | trente questions relues, un seuil dans le pipeline | 21, 28 |
| 14. Observabilité | 45 min | une question suivie de bout en bout, une alerte | 22 |
| 15. Durcissement | 45 min | vos menaces, transformées en tests | 23 |
| 16. Politiques et identités | 45 min | qui peut quoi, et le journal qui le prouve | 24 |
| 17. Déploiement | 30 min | depuis un clone neuf, sans geste manuel | 25 |
| 18. Tests de charge | 30 min | la mesure, avec le nombre de personnes | 28 |
| 19. Correction des défauts | 30 min | un test qui échouait, puis qui passe, pour chaque défaut | |
| 20. Documentation d'exploitation | 30 min | `6-exploitation.md`, suivie à la lettre par une autre équipe | 29 |

## Approfondissement

| Étape | Durée | Ce que vous rendez |
|--|--|-------|
| 21. Incident surprise | 30 min | un service rétabli : `surprise.py verifier` rend 0 |
| 22. Retour d'expérience | 30 min | `7-retour-d-experience.md`, avec la source de chaque fait |
| 23. Préparation de la démonstration | 30 min | un enregistrement de secours, une machine redémarrée |
| 24. Répétition de la soutenance | 30 min | dix questions posées par une personne hors du projet |

# Critères de réussite

| Critère | Seuil |
|---|---|
| Clone neuf | démarre avec une commande |
| Recette | verdict `recevable`, ou `à compléter` avec les raisons écrites |
| Juge | 29 tests communs sur 29 |
| Incident surprise | service rétabli, cause exacte |
| Dossier | les huit documents, relus par une autre équipe |

# Commande de test

```bash
SOLUTION=examples/33/solution/python3 python3 -m unittest discover -s examples/33/tests
python3 scripts/tester_exemples.py --chapitre 33 --langage rust
cd examples/33/workflows/recette && python3 passer.py
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte : étapes 1 à 4 | 3 h |
| Application : étapes 5 à 16 | 9 h |
| Application : étapes 17 à 20 | 2 h |
| Approfondissement : étapes 21 à 24 | 2 h |

Le travail personnel, 16 heures, se place entre les séances. `06_planning.py` montre quelles étapes peuvent avancer en parallèle dans une équipe.

# Indices

::: {.indice titre="Par où commencer quand tout manque ?"}
Par le chemin le plus court qui traverse tout : une question, un modèle factice, une réponse enregistrée. Une heure. Ensuite seulement, remplacez chaque morceau.
:::

::: {.indice titre="Nous n'aurons jamais le temps"}
C'est exact, et c'est prévu. Abandonnez une exigence non bloquante à la revue intermédiaire, par écrit, avec la raison. Le jury note le choix.
:::

::: {.indice titre="La recette est verte du premier coup"}
Méfiez-vous d'elle. Cassez une pièce exprès : la recette doit devenir rouge. Sinon, elle ne mesure rien.
:::

::: {.indice titre="L'incident surprise : par où regarder ?"}
Mesurez le temps avant l'erreur. Tout de suite : quelqu'un a refusé. Après un nombre rond de secondes : quelqu'un s'est tu.
:::
