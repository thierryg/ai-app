# Règles permanentes du dépôt

Cursus de Master en français : « Développement de workflows d'applications intégrant des IA ».
`PROMPT.md` est le cahier des charges complet. `SUIVI.md` donne l'état d'avancement. **Lire les deux avant de travailler.**

## Méthode

- Un chapitre à la fois (`PROMPT.md`, section 12). Les chapitres s'enchaînent sans validation intermédiaire, à la demande du commanditaire (23 décembre 2026). Un chapitre n'est quitté que s'il est « terminé » au sens de la section 11.
- Ordre dans un chapitre : objectifs, vérification, exemples, workflows et atelier testés, cours, slides, PDF.
- Mettre à jour `SUIVI.md` à chaque étape. Aucun commit avant validation, puis un commit par phase.
- Aucun appel payant ni publication sans accord.

## Exactitude

- Ne jamais inventer une référence, une URL, une mesure ou une sortie de programme. Exécuter, ouvrir, vérifier.
- Revérifier sur la source officielle les technologies d'un chapitre avant de le rédiger, puis mettre à jour `docs/inventaire/technologies.yaml`.
- Signaler dans le chapitre et dans `SUIVI.md` ce qui n'a pas pu être vérifié ou exécuté.

## Pédagogie

- Expliquer comme en face à face, avec « vous » : question, intuition, exemple à la main, mécanisme, code, exécution, panne, passage à l'échelle, à retenir.
- Par chapitre : 6 exemples exécutables, 3 mini-labs, 1 atelier, 1 workflow expliqué nœud par nœud, 1 incident, 1 étude de cas, 5 diagrammes, 1 section « Référence technique ».
- Phrases courtes, aucun terme employé avant d'être défini, aucune formule promotionnelle.
- Redessiner les schémas d'autrui, ne pas les copier.

## Sources uniques

| Donnée | Fichier |
|---|---|
| Titre, version et date du cursus | `docs/cursus.yaml` |
| Chapitres, durées, objectifs | `docs/syllabus/programme.yaml` (les `.md` voisins et `README.md` sont générés) |
| Technologies | `docs/inventaire/technologies.yaml` |
| Bibliographie | `docs/bibliography/references.bib` |

Un titre ou une durée modifié dans `programme.yaml` doit l'être aussi dans le tableau de `PROMPT.md` : `make check` compare les deux.

## Commandes

```bash
make images            # une fois, ou après modification de docker/
make syllabus          # après modification d'un fichier YAML
make chapitre N=01     # PDF d'un chapitre
make complet           # un seul PDF avec tous les documents des chapitres rédigés
python3 scripts/conteneur.py ia python3 examples/04/…   # PyTorch et petit modèle réel, sans réseau
make modele            # serveur Ollama et modèle des TP, `make modele-arret` ensuite
examples/05/workflows/moteur/moteur.sh   # llama.cpp : preparer, servir, outil, arreter
make -j4 check         # tous les contrôles, en parallèle
python3 scripts/tester_exemples.py --chapitre 01 --langage rust
```

Le dépôt est sur SSHFS : Docker ne peut pas le monter avec `-v`. Passer par `scripts/conteneur.py`.

## Écrire le Markdown

- Partir de `templates/markdown/`. Les titres de premier niveau y sont obligatoires et ordonnés.
- Code : bloc vide avec `{include="chemin/depuis/la/racine.py" lignes="8-16"}`. Ne jamais recopier du code testé.
- Diagramme : `![Légende](diagrams/nom.puml){#fig:nom width=80%}`, formats `.puml`, `.mmd`, `.dot`.
- Renvois : `[](#fig:nom)` et `[](#tbl:nom)`. Étiquette de tableau : `: Légende {#tbl:nom}`.
- Tableau d'acteurs tiré de l'inventaire : `<!-- acteurs FAMILLE : Légende -->`.
- Citation : `[@vaswani2017attention]`. Glossaire : `glossaire.yaml`, inséré par `<!-- glossaire -->`.
- Encadrés : `attention`, `question`, `arret`, `reponse`, `retenir`, `minilab`, `panne`, `incident`, `cas`, `indice`. Exemple : `::: {.minilab titre="…"}`.
- Photos : ligne dans `images/CREDITS.md` avec auteur, licence et source.

## Slides

- Une idée par slide, 5 puces et 15 lignes de code au plus, notes de formateur (`::: notes`) sur chacune.
- Le pied de page rappelle **le chapitre, la formation et le numéro de page** sur toutes les slides. Il est automatique et contrôlé à chaque génération.
- Relire les PDF en image avant de déclarer un chapitre terminé.

## Code des ateliers

- **Six langages pour la solution de chaque atelier : `c`, `cpp23`, `golang`, `rust`, `nodejs`, `python3`** (règle du commanditaire, 24 décembre 2026 ; exceptions dans `PROMPT.md`, « Langages »). Java reste là où il existe. Versions encore à porter : `docs/langages.yaml`, contrôlé par `make check`.
- `examples/NN/solution/<langage>/Makefile` avec les cibles `construire` et `executer`.
- Les tests de `examples/NN/tests/` sont communs à tous les langages. Le faux serveur LLM est fourni par `LLM_BASE_URL`.
- Un dossier de tests qui a besoin de PyTorch contient un fichier `.image-ia` : il est testé dans l'image `ia`. Un fichier `.image-agents` fait de même avec l'image `agents` ; son contenu nomme l'environnement (`langgraph`, `pydantic`, `crewai`). De même `.image-durable`, avec `temporal` ou `dbos`, `.image-mlops` (scikit-learn, MLflow, DVC, Evidently), `.image-adaptation` (PEFT, TRL), `.image-navigateur` (Playwright, Chromium) et `.image-voix` (Whisper, Piper, Pillow).
- C et C++ : `-Wall -Wextra`, AddressSanitizer et UBSan.
