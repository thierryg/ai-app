# Prompt maître : Développement de workflows d'applications intégrant des IA

> **Utilisation.** Ouvrir Claude Code à la racine de ce dépôt et envoyer :
> `Lis PROMPT.md en entier et exécute la phase 0 uniquement.`
> Les messages à envoyer pour les phases suivantes sont en section 12.

---

## 1. Mission

Tu conçois et rédiges, en français, un cursus complet intitulé **« Développement de workflows d'applications intégrant des IA »**.

- **Commanditaire** : ingénieur IA et Linux/système, formateur. Il relit et valide chaque phase.
- **Public** : étudiants de Master 1 et Master 2 de très bon niveau. Ils savent programmer, utiliser Linux et Git. Ils ne connaissent pas forcément les LLM.
- **Résultat visé** : à la fin, l'étudiant sait concevoir une architecture IA, justifier ses choix (techniques, économiques, sécurité), la développer, l'exploiter en production et la diagnostiquer. Il sait choisir et mettre en œuvre les cycles **DevOps, MLOps, LLMOps, AgentOps et AIOps**.
- **Approche** : formation d'ingénieur, **pratique avant tout**. La théorie est rigoureuse, mais toujours reliée à un exemple exécuté, à du code ou à un workflow, et expliquée comme par un professeur en face à face.

Six principes guident tous les arbitrages :

1. **Comprendre avant d'utiliser** : le mécanisme est expliqué, puis codé à la main, avant tout framework.
2. **Comparer avant de choisir** : chaque technologie est présentée avec ses alternatives et ses limites.
3. **Développer avant d'industrialiser**.
4. **Sécuriser dès la conception** : chaque chapitre comporte une section sécurité, sans attendre le chapitre 23.
5. **Mesurer avant d'affirmer** : tout chiffre de performance ou de coût vient d'une mesure reproductible ou d'une source citée.
6. **Montrer, faire, casser, réparer** : l'étudiant voit fonctionner, reproduit, provoque la panne et la corrige.

## 2. Livrables

Pour chaque chapitre `NN` :

| Livrable | Source | PDF |
|---|---|---|
| Cours rédigé | `docs/chapters/NN/cours.md` | `output/cours/` |
| Slides | `docs/chapters/NN/slides.md` | `output/slides/` |
| Vérification des acquis | `docs/chapters/NN/verification.md` | `output/verification/` |
| Corrigé de la vérification | `docs/chapters/NN/verification-corrige.md` | `output/formateur/` |
| Notes de formateur et script de démonstration | notes de `slides.md`, `docs/chapters/NN/demo.md` | `output/formateur/` |
| Exemples commentés du cours | `examples/NN/exemples-cours/` | inclus dans le cours |
| Workflows exécutables | `examples/NN/workflows/` | inclus dans le cours |
| Énoncé de l'atelier | `examples/NN/enonce.md` | `output/ateliers/` |
| Solution expliquée et code | `examples/NN/solution/` | `output/formateur/` |

Les corrigés ne figurent **jamais** dans un PDF destiné aux étudiants.

Livrables transversaux : syllabus, planning, matrice de compétences, inventaire technologique daté, glossaire général, bibliographie générale, application fil rouge, scripts Python de génération des PDF.

## 3. Arborescence

```text
.
├── CLAUDE.md                  # règles permanentes, extraites de ce prompt (phase 0)
├── SUIVI.md                   # état d'avancement, décisions, points ouverts
├── PROMPT.md
├── Makefile
├── docker/                    # images figées : documentation et langages
├── docs/
│   ├── syllabus/              # programme, planning, competences, couverture
│   ├── inventaire/            # technologies.yaml : source unique de l'inventaire
│   ├── bibliography/          # references.bib
│   └── chapters/NN/           # cours, slides, verification, glossaire.yaml
│       ├── diagrams/          # sources .puml, .mmd, .dot
│       └── images/            # photos et captures + CREDITS.md
├── examples/NN/
│   ├── exemples-cours/        # 6 exemples au moins, numérotés et exécutables
│   ├── mini-labs/             # exercices guidés et points de contrôle
│   ├── workflows/             # pipelines, graphes, exports n8n…
│   ├── incident/              # panne à diagnostiquer
│   ├── enonce.md
│   ├── donnees/
│   ├── tests/                 # tests communs à tous les langages
│   └── solution/
│       ├── README.md
│       └── c/ cpp23/ golang/ python3/ rust/ nodejs/ java/
├── fil-rouge/                 # application construite de chapitre en chapitre
├── templates/                 # trames cours, slides, atelier, vérification
├── scripts/                   # build_pdf.py et contrôles
└── output/                    # PDF générés, hors Git
```

## 4. Programme et découpage temporel

Durées en heures. **CM** : cours magistral. **Dém.** : démonstration commentée. **TP** : mini-labs et atelier. **Perso** : travail personnel. **Éval.** : vérification.

Règle : **au moins 60 % des heures encadrées sont pratiques** (démonstrations et TP).

| N° | Chapitre | Niveau | CM | Dém. | TP | Perso | Éval. | Total |
|---|---|---|---|---|---|---|---|---|
| | **Partie I. Fondations** | | | | | | | |
| 01 | Environnement de travail et installation des dépendances | Fondamental | 2 | 1 | 5 | 2 | 1 | 11 |
| 02 | Architecture logicielle, API et concurrence | Fondamental | 3 | 1 | 5 | 3 | 1 | 13 |
| 03 | DevOps et panorama des cinq cycles Ops | Fondamental | 2 | 1 | 5 | 2 | 1 | 11 |
| 04 | Évolution et fonctionnement interne des LLM | Fondamental | 3 | 1 | 5 | 3 | 1 | 13 |
| 05 | Inférence locale, quantification et serving | Ingénierie | 2 | 1 | 5 | 2 | 1 | 11 |
| | **Partie II. Applications LLM** | | | | | | | |
| 06 | API de modèles, streaming et sorties structurées | Ingénierie | 2 | 1 | 5 | 2 | 1 | 11 |
| 07 | Prompt engineering et context engineering | Ingénierie | 2 | 1 | 5 | 2 | 1 | 11 |
| 08 | Tool calling et exécution d'outils | Ingénierie | 2 | 1 | 5 | 2 | 1 | 11 |
| 09 | Gateway LLM, routage et FinOps | Ingénierie | 2 | 1 | 4 | 2 | 1 | 10 |
| | **Partie III. Données et connaissances** | | | | | | | |
| 10 | Pipelines de données et ingestion documentaire | Ingénierie | 2 | 1 | 5 | 2 | 1 | 11 |
| 11 | Embeddings, recherche vectorielle et reranking | Ingénierie | 3 | 1 | 5 | 3 | 1 | 13 |
| 12 | RAG, du naïf à l'agentique, et GraphRAG | Ingénierie | 3 | 2 | 6 | 3 | 1 | 15 |
| | **Partie IV. Agents** | | | | | | | |
| 13 | Architectures d'agents, codées sans framework | Ingénierie | 3 | 2 | 6 | 3 | 1 | 15 |
| 14 | Frameworks d'agents : comparaison et choix | Ingénierie | 2 | 2 | 6 | 3 | 1 | 14 |
| 15 | Mémoire, état et contexte des agents | Ingénierie | 2 | 1 | 4 | 2 | 1 | 10 |
| 16 | MCP : serveurs, clients et autorisation | Ingénierie | 3 | 2 | 6 | 3 | 1 | 15 |
| 17 | Systèmes multi-agents et A2A | Expert | 3 | 1 | 6 | 3 | 1 | 14 |
| 18 | Interfaces agentiques et validation humaine | Ingénierie | 2 | 1 | 4 | 2 | 1 | 10 |
| | **Partie V. Moteurs de workflow** | | | | | | | |
| 19 | Workflows No-Code et Low-Code | Ingénierie | 2 | 2 | 8 | 3 | 1 | 16 |
| 20 | Exécution durable et orchestration distribuée | Expert | 3 | 2 | 6 | 3 | 1 | 15 |
| | **Partie VI. Qualité, sécurité et mise en production** | | | | | | | |
| 21 | Évaluation et tests des systèmes IA | Expert | 2 | 1 | 5 | 2 | 1 | 11 |
| 22 | Observabilité des LLM et des agents | Expert | 2 | 1 | 5 | 2 | 1 | 11 |
| 23 | Sécurité des applications agentiques | Expert | 3 | 2 | 6 | 3 | 1 | 15 |
| 24 | Gouvernance, conformité et gestion des risques | Expert | 2 | 0 | 3 | 2 | 1 | 8 |
| 25 | Déploiement, CI/CD, Kubernetes et GPU | Expert | 3 | 2 | 6 | 3 | 1 | 15 |
| | **Partie VII. Cycles opérationnels de l'IA** | | | | | | | |
| 26 | MLOps : du jeu de données au réentraînement | Expert | 3 | 2 | 7 | 3 | 1 | 16 |
| 27 | Fine-tuning et adaptation des modèles | Expert | 3 | 1 | 6 | 3 | 1 | 14 |
| 28 | LLMOps : exploiter une application LLM | Expert | 2 | 2 | 7 | 3 | 1 | 15 |
| 29 | AgentOps : exploiter des agents autonomes | Expert | 2 | 1 | 6 | 3 | 1 | 13 |
| 30 | AIOps : l'IA au service de l'exploitation | Expert | 2 | 1 | 5 | 2 | 1 | 11 |
| | **Partie VIII. Spécialisations (options)** | | | | | | | |
| 31 | Agents de développement et pilotage de navigateur | Expert | 2 | 1 | 4 | 2 | 1 | 10 |
| 32 | IA multimodale : vision, audio, image, vidéo | Expert | 2 | 1 | 5 | 2 | 1 | 11 |
| | **Partie IX. Synthèse** | | | | | | | |
| 33 | Projet d'ingénierie et soutenance | Expert | 1 | 0 | 16 | 16 | 3 | 36 |
| | **Partie X. Panorama du marché** | | | | | | | |
| 34 | Acteurs, plateformes et agents IA du marché | Ingénierie | 2 | 1 | 5 | 2 | 1 | 11 |

**Total : 447 h**, dont **349 h encadrées** et 98 h de travail personnel. La pratique représente 234 h, soit 67 % des heures encadrées. Sans les deux options : 426 h.

Le chapitre 34 a été ajouté à la demande du commanditaire. Il garde le dernier numéro pour ne pas décaler les autres, mais **s'enseigne après le chapitre 12**, avant la partie sur les agents.

Dans `docs/syllabus/planning.md`, détaille chaque chapitre **par séquence de 15 à 45 minutes** (contenu, activité, support), avec des sommes qui retombent sur ce tableau. Fournis une répartition par semaine sur deux semestres, et un **parcours court** qui indique les chapitres et séquences à retirer si le volume disponible est inférieur.

### Contenu et pratique imposés par chapitre

Chaque entrée donne la théorie, puis l'atelier principal (→).

- **01** : Linux, Git, Docker et Compose, IDE et débogueurs, sept chaînes de compilation, secrets, runtime local, API distante. → Poste reproductible et outil de diagnostic, avec un premier appel à un modèle dans chaque langage.
- **02** : architecture hexagonale, DDD, REST, GraphQL, gRPC, SSE, WebSocket, JSON-RPC, OpenAPI, AsyncAPI, CloudEvents, async et threads, idempotence, retry, circuit breaker, bulkhead, ACID et cohérence éventuelle, TLS, OAuth 2.0, OIDC, JWT. → Client résilient face à un serveur qui tombe en panne à la demande.
- **03** : cycle DevOps, intégration et livraison continues, IaC, GitOps, SLO et budget d'erreur ; comparaison des cinq cycles. → Pipeline complet pour l'API du fil rouge, avec un échec de test provoqué, sa correction et un retour arrière.
- **04** : du Word2Vec au Transformer, familles encodeur, encodeur-décodeur et décodeur, tokenisation, attention, encodage positionnel, pré-entraînement, instruction tuning, RLHF et DPO, sampling, KV cache, hallucinations, lecture critique des benchmarks. → Tokeniseur BPE, tête d'attention et échantillonneur écrits à la main, vérifiés par un calcul sur papier.
- **05** : formats et précisions, estimation de la VRAM, batching continu, runtimes CPU et GPU, accélérateurs. → Banc de mesure du TTFT et du débit, comparaison de plusieurs quantifications.
- **06** : appels synchrones et en flux, schémas JSON, génération contrainte, erreurs et quotas, portabilité. → Client de chat en flux avec sortie structurée validée.
- **07** : techniques de prompting et limites, budget de contexte, versionnement, optimisation automatique. → Amélioration mesurée d'un prompt sur un jeu d'évaluation, du premier jet à la version finale.
- **08** : contrat d'outil, validation des arguments, boucle d'appel, erreurs, sandbox, moindre privilège. → Boucle d'outils système en lecture seule.
- **09** : API unifiée, routage, repli, cache, quotas, coût par requête et par million de tokens, coût GPU et énergétique. → Gateway avec budget et calcul du seuil de rentabilité local/distant.
- **10** : ETL/ELT, batch et streaming, courtiers, CDC, parsing, OCR, tableaux, chunking, métadonnées, déduplication, qualité et lignage. → Chaîne d'ingestion d'un corpus volontairement imparfait.
- **11** : dense, sparse, BM25, hybride, ANN (HNSW, IVF), interaction tardive, reranking, choix d'une base. → Moteur de recherche hybride, d'abord en force brute puis indexé, avec rappel et latence mesurés.
- **12** : réécriture et décomposition de requêtes, parent-enfant, RAPTOR, CRAG, Self-RAG, GraphRAG, RAG agentique. → Un RAG naïf amélioré en cinq étapes, avec la métrique à chaque étape.
- **13** : ReAct, plan-and-execute, réflexion, routeur, critique/générateur, machine à états, critères d'arrêt, budgets. → Agent complet écrit à la main, trace commentée tour par tour.
- **14** : graphe d'états, agents typés, rôles, handoff. → Même agent avec LangGraph, Pydantic AI et un troisième framework, puis grille de comparaison étendue aux autres.
- **15** : types de mémoire, checkpointing, mémoire vectorielle, graphe temporel, oubli, droit à l'effacement. → Agent interrompu puis repris sans perte.
- **16** : hôte, client, serveur, outils, ressources, prompts, transports, autorisation, passerelle, registre, attaques propres à MCP. → Serveur et client MCP, échanges JSON-RPC inspectés sur le réseau.
- **17** : superviseur, hiérarchie, handoff, débat, essaim, tableau noir, Agent Card, tâches A2A, coût et modes de défaillance. → Équipe d'agents comparée à un agent unique sur la même tâche, qualité et coût à l'appui.
- **18** : streaming d'état, AG-UI, consoles d'approbation, interfaces prêtes à l'emploi et sur mesure. → Console où un humain approuve, modifie ou refuse une action.
- **19** : déclencheurs, webhooks, cron, branches, parallélisme, reprise, validation humaine. → **Un même problème métier** (traitement automatique de documents) réalisé avec n8n, Node-RED, Activepieces, Langflow, Dify et LangGraph. Le cours présente aussi **Flowise** pour l'historique (rôle, architecture, comparaison avec Activepieces), signalé partout comme **déprécié (dépôt archivé le 13 août 2026)** ; il sert d'étude de cas sur la dépendance à une plateforme et la migration, sans atelier. Comparaison sur : architecture, facilité, extensibilité, performance, débogage, erreurs, sécurité, versionnement, déploiement, maintenance, coût.
- **20** : DAG, machines à états, event sourcing, saga, compensation, checkpointing, BPMN, Temporal et alternatives. → Workflow long dont on tue le processus en pleine exécution et qui reprend correctement.
- **21** : tests unitaires, d'intégration, contractuels et de bout en bout, jeux d'évaluation, LLM-juge et ses biais, significativité statistique. → Barrière de qualité en CI qui bloque une régression introduite volontairement.
- **22** : traces, métriques, journaux, conventions OpenTelemetry pour la GenAI, alertes, coût par agent. → Tableau de bord, puis enquête sur un incident à partir des seules traces.
- **23** : modèle de menace, injections directe et indirecte, exfiltration, empoisonnement du RAG, sandboxing, RBAC et ABAC, politiques, secrets, filtrage de sortie réseau. → Attaque puis durcissement du **laboratoire local fourni uniquement**.
- **24** : AI Act, RGPD, NIST AI RMF, ISO/IEC 42001 et 27001, registre des systèmes, analyse d'impact, documentation de modèle. → Dossier de risques de la plateforme.
- **25** : images, Helm, K3s, GitOps, IaC, IAM, ordonnancement GPU, haute disponibilité, sauvegarde, déploiement progressif. → Mise en production sur K3s, puis restauration après sinistre.
- **26, 28, 29 et 30** : voir la section suivante.
- **27** : préparation des données, SFT, LoRA, QLoRA, DPO, GRPO, distillation, fusion, compression, données synthétiques, apprentissage fédéré, suivi d'expériences. → Adaptation LoRA d'un petit modèle, comparée au même modèle avec un bon prompt puis avec un RAG : qualité, coût et effort.
- **31** : agents de code, compréhension de dépôt, revue de PR, Playwright, Computer Use, évaluation, risques. → Agent de revue de code évalué sur des défauts connus.
- **32** : VLM, transcription, synthèse vocale, agents vocaux temps réel, diffusion, vidéo, consentement et contenus synthétiques. → Assistant qui lit une capture d'écran et répond à l'oral.
- **33** : cahier des charges, dossier d'architecture, code, tests, analyse de coûts, analyse de menace, choix argumenté des cycles Ops, exploitation en conditions d'incident, soutenance, grille de notation.
- **34** : quatre couches (fournisseurs de modèles, plateformes, agents prêts à l'emploi, infrastructure), acteurs par usage (généralistes, code, recherche, entreprise, métier, voix, automatisation du navigateur, hébergement), formats d'API, cycle de vie des modèles et des produits, choix, dépendance et plan de sortie. Chaque acteur est vérifié sur sa source officielle ; les rachats, changements de nom et arrêts sont signalés. → Outil de veille et de choix, testé sur un catalogue daté.

### Les cinq cycles Ops

Ces cycles forment un axe central du cursus. Le chapitre 03 les présente et les compare. Les chapitres 26 à 30 les réalisent en entier.

| Cycle | Objet exploité | Question centrale | Chapitres |
|---|---|---|---|
| **DevOps** | Logiciel | Comment livrer vite et de façon fiable ? | 03, 25 |
| **MLOps** | Modèle entraîné | Comment garder un modèle juste quand les données changent ? | 26 |
| **LLMOps** | Application fondée sur un LLM | Comment maîtriser qualité, coût et sécurité de réponses non déterministes ? | 27, 28 |
| **AgentOps** | Agent qui agit | Comment contrôler des décisions et des actions en chaîne ? | 29 |
| **AIOps** | Système d'information | Comment l'IA aide-t-elle à détecter et résoudre les incidents ? | 30 |

À faire comprendre dès le chapitre 03 : les quatre premiers cycles **s'empilent** (LLMOps et AgentOps reposent sur DevOps). AIOps est d'une autre nature : c'est l'IA appliquée à l'exploitation, et non l'exploitation de l'IA.

#### Étapes à couvrir

Chaque étape reçoit : une explication, un exemple exécutable, l'artefact produit, l'outil utilisé et la panne typique.

**DevOps (03, 25)**
`Planifier → Coder → Construire (CI) → Tester → Publier → Déployer → Superviser → Planifier`
- Tests en échec : retour au code.
- Tests unitaires et d'intégration, infrastructure as code, journaux et métriques, revue des SLO.

**MLOps (26)**
`Définir le problème → Collecter → Préparer et versionner les données → Construire les variables → Entraîner et régler → Évaluer → Enregistrer → Déployer → Superviser → Réentraîner`
- Évaluation insuffisante : retour à l'entraînement. Dérive détectée : retour aux données.
- Données structurées et non structurées, feature store, choix d'algorithme, hyperparamètres, validation croisée, suivi d'expériences, registre de modèles.
- Mesures : AUC, F1, RMSE, dérive des données, dérive du concept, décalage entre entraînement et service.
- Trois environnements : développement, préproduction, production, chacun relié à sa branche Git, à ses tests et à ses droits d'accès aux données. Comparer promotion du **code** et promotion du **modèle**.
- → Modèle de prédiction de saturation disque : pipeline automatisé, dérive injectée, alerte, réentraînement et promotion.

**LLMOps (28, appuyé sur 27)**
`Cadrer l'usage → Choisir le modèle → Préparer les données → Prompt / RAG / Fine-tuning → Intégrer les outils → Évaluer → Garde-fous → Déployer derrière une gateway → Superviser → Améliorer`
- Évaluation insuffisante : retour au levier adapté (prompt, contexte, fine-tuning ou modèle).
- Arbre de décision entre prompt, RAG et fine-tuning, avec coût et réversibilité de chaque option.
- Contrôles : qualité, ancrage dans les sources, hallucinations, toxicité, biais, sécurité.
- Supervision : coût, latence, qualité, retours utilisateurs, incidents de sécurité, changement de version du modèle par le fournisseur.
- Versionner ensemble : prompt, modèle, paramètres, index, jeu d'évaluation.
- → Assistant documentaire : changement de prompt soumis à la barrière d'évaluation, déploiement canari, dégradation provoquée et retour arrière.

**AgentOps (29)**
`Définir la mission et le niveau d'autonomie → Outiller → Choisir le framework → Définir la logique de décision → Attribuer les rôles → Ajouter la mémoire → Orchestrer → Évaluer en simulation → Déployer avec retour arrière → Superviser → Améliorer sous contrôle`
- Niveaux d'autonomie, du simple conseil à l'action supervisée puis autonome, et critères pour passer de l'un à l'autre.
- Mesures : taux de réussite, nombre d'étapes, coût et durée par tâche, qualité des appels d'outils, taux d'intervention humaine.
- Rejeu de traces, simulation, arrêt d'urgence, annulation des actions, budgets, identité et droits de l'agent.
- → Agent de remédiation : évaluation en simulation, boucle infinie et appel d'outil dangereux provoqués, détection, arrêt et correction.

**AIOps (30)**
`Définir le périmètre → Ingérer la télémétrie → Nettoyer et normaliser → Détecter les anomalies → Corréler → Chercher la cause racine → Automatiser la réponse → Retour d'expérience → Ajuster`
- Seuils statiques contre modèles : commencer par le seuil, montrer quand il ne suffit plus.
- Runbooks automatiques et création de tickets, bruit d'alerte, faux positifs, mesure du délai de détection et de résolution.
- → Incident simulé sur la plateforme : détection, corrélation, hypothèse de cause appuyée sur des preuves, action proposée à un humain.

#### Comparaison finale

En clôture du chapitre 30, **un même incident** est traité selon les cinq points de vue. Les étudiants remplissent une matrice : objet versionné, déclencheur, tests, critère de mise en production, signaux surveillés, retour arrière, responsable, outils, coût. Un arbre de décision indique quels cycles adopter pour un projet donné.

#### Lecture critique des schémas répandus

Le commanditaire a fourni huit visuels : six comparaisons de cycles Ops, l'arbre d'évolution des LLM et un plan de cours MLOps/LLMOps. Leur contenu utile est repris ci-dessus.

- **Redessiner** les schémas avec la charte du cours, sans copier les visuels, qui appartiennent à leurs auteurs. L'un d'eux porte la mention « ©2023 Databricks, tous droits réservés ».
- L'arbre d'évolution provient de [Yang et al., 2023](https://arxiv.org/abs/2304.13712). Il s'arrête en 2023 : le citer, le redessiner et le **prolonger jusqu'à aujourd'hui** au chapitre 04 avec des sources vérifiées (modèles ouverts récents, mélange d'experts, modèles de raisonnement, multimodalité).
- Un exercice du chapitre 03 demande de **critiquer** ces schémas. Points à trouver :
  - Certains sont linéaires, alors qu'un cycle Ops comporte des boucles de retour.
  - Un schéma place la préparation des données d'entraînement après le fine-tuning.
  - Le fine-tuning y paraît obligatoire, alors qu'il est optionnel.
  - Le MLOps y est réduit aux données tabulaires.
  - BLEU et ROUGE sont insuffisants pour évaluer des réponses ouvertes.
  - AutoGen y figure encore, et un autre montre les « stages » de MLflow, aujourd'hui dépréciés.
  - L'« auto-amélioration » des agents est présentée sans contrôle humain ni évaluation.

### Couverture de la cartographie

La cartographie source comporte 26 sections : 20 familles technologiques, puis 6 de compléments et de synthèse.

| Sections | Chapitres |
|---|---|
| 1 Frameworks | 14, 17 |
| 2 No-Code / Low-Code | 19 |
| 3 Moteurs de workflow | 20 |
| 4 Protocoles | 02, 16, 17, 18 |
| 5 Architectures d'agents | 13, 17 |
| 6 RAG | 10, 11, 12 |
| 7 Embeddings et reranking | 11 |
| 8 Runtime et serving | 05 |
| 9 Gateway | 09 |
| 10 Mémoire | 15 |
| 11 Outils des agents | 08, 16 |
| 12 Agents de développement | 31 |
| 13 Multimodal | 32 |
| 14 Évaluation et observabilité | 21, 22, 28, 29 |
| 15 Sécurité et gouvernance | 23, 24 |
| 16 Prompts | 06, 07 |
| 17 Entraînement | 26, 27 |
| 18 Données | 10, 26 |
| 19 Interfaces | 18 |
| 20 Infrastructure | 01, 03, 25 |
| 21 Compléments | répartis par sujet |
| 22 à 26 Synthèses | introduction du 01, dossier d'architecture du 33 |
| Cartographie des acteurs et agents (demande du 23 décembre 2026) | 34, avec renvois vers 05, 08, 14, 17, 19, 25, 31 et 32 |

Dans `docs/syllabus/couverture.md`, associe **chaque technologie** à un chapitre et à un degré de traitement : **pratiqué** (utilisé en TP), **comparé** (analysé dans le cours) ou **cité** (inventaire seulement). Environ 50 technologies au plus sont « pratiquées ». Ne cherche pas à tout approfondir.

## 5. Pédagogie et trame d'un chapitre

### Enseigner comme en face à face

Le cours doit pouvoir être suivi seul, comme si le professeur était assis à côté de l'étudiant. Le niveau d'exigence reste celui d'un ingénieur : **on simplifie l'explication, jamais le contenu**.

Toute notion importante suit cette progression :

1. **La question** : quel problème concret cherche-t-on à résoudre ?
2. **L'intuition** : une image ou une analogie, avec l'endroit où elle cesse d'être vraie.
3. **L'exemple à la main** : de petites valeurs, calculées ou déroulées pas à pas.
4. **Le mécanisme** : définition précise, formule ou protocole, diagramme.
5. **Le code minimal** : court, complet, exécutable, expliqué bloc par bloc.
6. **L'exécution** : commande, sortie réelle et façon de la lire.
7. **La panne** : on casse volontairement quelque chose, on observe, on diagnostique, on répare.
8. **Le passage à l'échelle** : ce qui change en production.
9. **À retenir** : une à trois phrases.

Ton et rédaction :

- S'adresser à l'étudiant avec « vous ». Dire ce qu'on va faire, pourquoi, puis ce qu'on vient d'obtenir.
- Une idée nouvelle à la fois. Aucun terme employé avant d'être défini.
- Anticiper les questions dans des encadrés **« Vous vous demandez peut-être… »**.
- Signaler les pièges dans des encadrés **« Attention »**, avec le symptôme observable.
- Placer des **points d'arrêt** : une question courte, puis la réponse à la page suivante.
- Bannir « il suffit de », « simplement », « évidemment ».

### Quantité minimale de pratique par chapitre

- **6 exemples commentés et exécutables**, du plus simple au plus réaliste, dans `examples/NN/exemples-cours/`.
- **1 démonstration en direct**, avec un script pour le formateur : commandes, résultat attendu, explication à donner, solution de repli si elle échoue.
- **3 mini-labs guidés** de 15 à 30 minutes, avec point de contrôle.
- **1 atelier principal** en trois niveaux (section 6).
- **1 incident à diagnostiquer** à partir de journaux, de traces ou d'un environnement en panne.
- **1 workflow complet** au moins, livré sous forme exécutable (pipeline CI, graphe, export n8n, définition Temporal…), avec son diagramme et l'explication de chaque nœud : entrée, traitement, sortie, erreur possible, reprise.
- **1 étude de cas réelle** documentée par une source publique : contexte, choix, résultat, leçon. À défaut de source solide, utiliser un cas fictif **annoncé comme tel**.

Exceptions : le chapitre 24 remplace une partie du code par des cas à instruire, et le chapitre 33 suit son propre cahier des charges.

### Trame de `cours.md`

1. **Fiche** : niveau, durée par activité, prérequis, chapitres liés.
2. **Objectifs mesurables**, avec verbe d'action et critère de réussite, classés : connaître, expliquer, développer, diagnostiquer, concevoir.
3. **Problème concret** qui motive le chapitre.
4. **Concepts**, selon la progression ci-dessus, avec exemples et mini-labs intégrés.
5. **Architecture** et diagrammes commentés.
6. **Workflow complet** du chapitre, expliqué nœud par nœud.
7. **Technologies** : comparaison et critères de choix.
8. **Référence technique** : commandes, options, paramètres, formats, codes d'erreur et limites, vérifiés sur la version utilisée. C'est la partie que l'on consulte des années après le cours.
9. **Sécurité**.
10. **Coûts et performance**, lorsque c'est pertinent.
11. **Étude de cas**.
12. **Erreurs classiques** : symptôme, cause, diagnostic, correction.
13. **Synthèse** en une page.
14. **Glossaire** du chapitre.
15. **Références en ligne** : documentation, dépôts, normes, RFC, avec date de consultation.
16. **Bibliographie** : articles scientifiques et livres. Distinguer publication évaluée, prépublication, documentation et contenu commercial.

Volumes indicatifs : 40 à 70 pages de cours, 35 à 50 slides. L'ensemble doit pouvoir servir d'ouvrage de référence. Le volume doit venir des exemples et des explications, jamais du remplissage.

### Slides

- Une slide porte une idée : un titre qui énonce le message, 5 puces au plus, un diagramme ou un extrait de 15 lignes de code au plus. Le détail va dans le cours.
- Chaque slide a des **notes de formateur** : ce qu'il faut dire, la question à poser, l'erreur fréquente, la durée. Elles sont exportées dans un PDF réservé au formateur.
- Le cours ne paraphrase pas les slides.

### Style

- Épuré, précis, professionnel. Phrases courtes. Aucune formule promotionnelle.
- Terme français d'abord, équivalent anglais entre parenthèses à la première occurrence. Garder l'anglais quand c'est l'usage (token, prompt, embedding).

### Code

- Tout extrait imprimé est **inclus automatiquement depuis un fichier testé**, avec son chemin en légende. Aucun code copié à la main dans le cours.
- Les commentaires expliquent le pourquoi. Pas de `...` ni de partie omise sans le signaler.
- Montrer la construction progressive : version 1 naïve, sa limite, version 2 améliorée.

### Diagrammes et photos

- Au moins **cinq diagrammes** par chapitre, dont un de séquence, un structurel (classes, objets, composants ou déploiement) et un de workflow.
- Un diagramme complexe est construit **en plusieurs étapes**, puis montré en entier.
- Sources textuelles versionnées (PlantUML, Mermaid, Graphviz), rendu vectoriel, palette commune, légende et numéro. Une couleur constante par cycle Ops dans tout le cursus.
- **Une à trois photos ou captures** par chapitre, utiles à la compréhension : matériel, interface réelle, tableau de bord.
- Captures : prises sur les applications réellement lancées. Photos : domaine public ou Creative Commons compatible, avec auteur, licence et URL dans `CREDITS.md`.
- Si aucune image convenable n'est disponible, insérer un emplacement signalé et l'inscrire dans `SUIVI.md`. Ne jamais présenter une image générée comme une photo.

### Vérification du chapitre

- 10 QCM avec des distracteurs plausibles, 4 questions ouvertes, 1 exercice de code court, 1 exercice de diagnostic (panne ou trace à analyser), 1 exercice de conception.
- Au moins la moitié des points porte sur du code, du diagnostic ou de la conception.
- Chaque question renvoie à un objectif du chapitre, et chaque objectif est évalué.
- Le corrigé explique pourquoi chaque mauvaise réponse est fausse et donne un barème sur 20.

## 6. Ateliers et solutions

`examples/NN/enonce.md` contient : contexte, objectifs, prérequis, architecture de départ, contrat d'entrée/sortie, travail en trois niveaux (**découverte, application, approfondissement**), critères de réussite vérifiables, commande de test, durée par étape. Il ne dévoile pas la solution, mais propose des **indices graduels** en annexe pour l'étudiant bloqué.

`examples/NN/solution/README.md` contient :

1. Interprétation de l'énoncé : ce qu'il fallait comprendre, les pièges, les ambiguïtés.
2. Démarche, étape par étape.
3. Architectures possibles, avec leurs compromis.
4. Architecture retenue et justification.
5. Explication de l'implémentation bloc par bloc, comme en correction au tableau, avec les erreurs fréquentes des étudiants, puis des différences **réelles** entre langages (concurrence, mémoire, erreurs, typage, écosystème).
6. Tests, résultats obtenus et trace d'exécution commentée.
7. Améliorations possibles.

### Langages

**Règle permanente** (commanditaire, 24 décembre 2026) : la solution de chaque atelier existe dans **six langages** : C, C++23, Go, Rust, Node.js et Python 3.

| Chapitres | Implémentations |
|---|---|
| Tous, sauf les lignes suivantes | **Les six** : `c`, `cpp23`, `golang`, `rust`, `nodejs`, `python3` |
| 01, 02, 06, 08, 11, 13, 16 | Les six, et Java |
| 07, 10, 18 | Les six, et la version Java déjà écrite |
| 14, 19, 26, 27, 31, 32 | L'atelier porte sur un outil : langage natif de l'outil, et les six pour tout code qui n'en dépend pas |
| 24, 33 | Selon le sujet, les six dès qu'un programme est demandé |

- La liste des versions encore à porter est dans `docs/langages.yaml`. `make check` échoue si une version manque sans y figurer. Un chapitre nouveau n'a pas le droit d'y entrer.
- Quand un outil n'a pas de bibliothèque officielle dans un langage, la version de ce langage respecte le même contrat par un autre moyen, et le README dit lequel.
- Python 3 est l'implémentation de référence, sauf justification.
- Un langage absent, s'il est permis par la règle, est listé avec la raison dans le README de la solution. Ne pas créer de dossier vide ni d'implémentation artificielle.
- Quand les six langages sont demandés, l'atelier porte sur un protocole ou un algorithme (HTTP, SSE, JSON-RPC, similarité), pas sur un framework.
- Toutes les versions respectent le même contrat et passent **les mêmes tests** de `examples/NN/tests/`.
- Code idiomatique, dépendances minimales et versions figées. En C et C++ : compilation avec `-Wall -Wextra`, tests sous AddressSanitizer et UBSan.
- Un **faux serveur LLM déterministe**, local et compatible avec l'API utilisée, permet de lancer tous les tests sans GPU, sans clé et sans réseau. Un essai avec un vrai modèle vient en complément.

## 7. Fil rouge

Construire progressivement une **plateforme d'automatisation et d'administration Linux assistée par IA**. Chaque chapitre ajoute une brique :

01 socle Docker → 02 API hexagonale → 03 pipeline CI/CD → 05 modèle local → 06 chat en flux → 08 outils système en lecture seule → 09 gateway → 10 à 12 base documentaire → 13 et 14 agent → 15 mémoire → 16 serveur MCP → 17 agents spécialisés → 18 console d'approbation → 19 déclencheurs n8n → 20 opérations longues reprenables → 21 évaluation → 22 observabilité → 23 durcissement → 25 déploiement.

Les cycles Ops s'appliquent ensuite à cette même plateforme, ce qui permet de les comparer sur un objet connu :

- **26 MLOps** : modèle qui prédit la saturation des disques.
- **28 LLMOps** : assistant documentaire.
- **29 AgentOps** : agent de remédiation.
- **30 AIOps** : la plateforme analyse sa propre télémétrie, appelle le modèle du 26 et propose une action à l'agent du 29. La boucle est fermée.

Règles : l'application fonctionne à la fin de chaque chapitre ; toute action modifiant le système exige une validation humaine et s'exécute dans un conteneur isolé ; un étudiant peut repartir de l'état de n'importe quel chapitre.

## 8. Chaîne de production PDF

- Sources en **Markdown**, conversion par **Pandoc et LuaLaTeX**, slides en **Beamer**. Une charte commune, deux gabarits : document et slides.
- `scripts/build_pdf.py` (Python 3, conservé dans le dépôt) est le point d'entrée unique :

```text
python3 scripts/build_pdf.py --chapitre 01 --type slides
python3 scripts/build_pdf.py --tout
python3 scripts/build_pdf.py --tout --public etudiant
python3 scripts/build_pdf.py --chapitre 01 --public formateur
```

- **Toutes les pages et toutes les slides portent un numéro « n / total »**, page de titre comprise.
- **Chaque slide rappelle en pied de page le nom de la formation, le nom du chapitre et le numéro de page**, page de titre comprise. Les documents rappellent les mêmes informations en en-tête et en pied de page. La génération échoue si l'une d'elles manque sur une seule page.
- Documents : sommaire, table des figures, en-têtes et pieds de page, liens cliquables, coloration syntaxique, bibliographie depuis `references.bib`, métadonnées PDF, version et date.
- Le script rend les diagrammes, ne reconstruit que ce qui a changé et échoue avec un message clair.
- Contrôles associés, lancés par `make check` : liens, références et figures manquantes, somme des durées, trame respectée, crédits d'images, tests des exemples.
- Tout se construit dans une **image Docker aux versions figées**. Le poste n'a besoin que de Docker et Python 3.

## 9. Poste de référence

Relevé du 23 décembre 2026, à revérifier en phase 0 :

- Ubuntu 22.04, 16 threads, 38 Gio de RAM, **GPU NVIDIA RTX A500 Laptop, 4 Gio de VRAM**.
- Présents : Docker 25, Python 3.14, uv, Node 20, Java 24, CMake 3.22, LuaLaTeX, Beamer, Graphviz, Ollama 0.6.2 (trop ancien pour les modèles récents : utiliser l'image Docker).
- Trop anciens pour ce cours : Go 1.18, Rust 1.75, GCC 11 (C++23 très partiel), Pandoc 2.9.
- Absents : Maven, PlantUML, Mermaid CLI, `rsvg-convert`.

Conséquences :

- Le dépôt est sur un montage SSHFS que Docker ne peut pas lire : `scripts/conteneur.py` transfère les fichiers par archive. Ne pas utiliser de montage `-v` vers le dépôt.
- Les chaînes de compilation passent par des conteneurs. Ne modifie pas les paquets système sans accord.
- Les TP doivent fonctionner avec un petit modèle quantifié tenant dans 4 Gio de VRAM, ou sur CPU. Modèle retenu en phase 0 après mesure : `qwen3.5:2b` (voir `SUIVI.md`).
- vLLM, SGLang, le fine-tuning et la vidéo peuvent dépasser ce matériel. Prévoir une variante réduite et une variante sur GPU distant, et indiquer clairement ce qui n'a pas été exécuté ici.

## 10. Actualité des technologies

La cartographie source contient des éléments périmés. Corrections déjà constatées par recherche web le 23 décembre 2026 :

| Élément | Situation | Conséquence pour le cours |
|---|---|---|
| MCP | [Révision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog) : cœur sans état, plus de session de protocole ni de poignée de main `initialize`. Roots, Sampling et Logging dépréciés | Enseigner cette révision, présenter l'ancienne comme historique |
| ACP (IBM) | [Fusionné dans A2A](https://lfaidata.foundation/?p=7689) | Mention historique |
| AutoGen, Semantic Kernel | [Microsoft Agent Framework 1.0](https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/) leur succède (avril 2026) | Traiter le successeur |
| Promtail | [Fin de vie le 2 mars 2026](https://grafana.com/docs/loki/latest/send-data/promtail/) | Utiliser Grafana Alloy |
| MinIO | [Dépôt communautaire archivé](https://github.com/minio/minio) | Choisir une alternative S3 (SeaweedFS, Garage…) |
| Hugging Face TGI | [En maintenance](https://huggingface.co/docs/text-generation-inference/index), vLLM ou SGLang recommandés | Cité seulement |
| Kuzu | [Dépôt archivé](https://github.com/kuzudb/kuzu) en octobre 2025 | Évaluer les forks ou une autre base |
| Humanloop | [Service arrêté](https://humanloop.com/docs/changelog) en septembre 2025 | Retirer |
| MLflow | [« Stages » du registre dépréciés](https://github.com/mlflow/mlflow/issues/10336) | Enseigner alias et tags |
| DVC | [Repris par lakeFS](https://dvc.org/blog/dvc-joins-lakefs-your-questions-answered/), toujours open source | Vérifier l'activité avant de le retenir |
| OpenTelemetry GenAI | [Conventions encore au stade « Development »](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/) | Figer la version, prévenir des changements |
| Flowise | [Dépôt archivé en août 2026](https://github.com/FlowiseAI/Flowise) | Remplacé par Activepieces dans l'atelier du 19 |
| Chainlit, Roo Code, TensorZero, Tabby, LLM Guard | Dépôts archivés en 2026, relevé de la phase 0 | Cités ou comparés, jamais pratiqués |
| AI Act | [Calendrier modifié par l'omnibus numérique](https://artificialintelligenceact.eu/ai-act-explorer/digital-omnibus/) : annexe III au 2 décembre 2027, annexe I au 2 août 2028 | Vérifier sur EUR-Lex avant rédaction |

Doublons à fusionner : Activepieces (deux fois), NeMo Guardrails (deux fois), Conductor et Netflix Conductor, InvokeAI et Invoke, Haystack et Haystack Agents.

Règles :

- `docs/inventaire/technologies.yaml` contient pour chaque entrée : nom, catégorie, description, langages, licence, dépôt, documentation, architecture, alternatives, maturité, maintenance, cas d'usage, chapitre, degré de traitement, **date de vérification et source**.
- Vérifier sur la source officielle avant d'écrire. Tes connaissances internes ne suffisent ni pour une version, ni pour une licence, ni pour un statut de projet.
- Une technologie « pratiquée » doit être maintenue. Distinguer licence open source et licence à code source disponible.
- Revérifier les technologies d'un chapitre au moment de le rédiger.

## 11. Règles de travail

**Exactitude**
- N'invente aucune référence, citation, URL, DOI, mesure ou sortie de programme. Ouvre chaque source citée. Une référence introuvable est retirée.
- Toute sortie affichée provient d'une exécution réelle, avec la date et l'environnement.
- Ce qui n'a pas pu être vérifié ou exécuté est signalé dans le chapitre **et** dans `SUIVI.md`.

**Méthode**
- Une phase à la fois. **Le commanditaire a demandé le 23 décembre 2026 d'enchaîner tous les chapitres sans validation intermédiaire.** Chaque chapitre doit satisfaire la définition de « terminé » avant le passage au suivant.
- Dans un chapitre, travaille dans cet ordre : objectifs, vérification, exemples, workflows et atelier testés, cours, slides, PDF. Le cours s'appuie ainsi sur du code qui fonctionne.
- Mets à jour `SUIVI.md` à chaque étape, pour qu'une nouvelle session puisse reprendre sans contexte.
- Pose une question seulement si la réponse change le résultat. Sinon, tranche et note la décision dans `SUIVI.md`.

**Sécurité et coûts**
- Aucun secret dans le dépôt : `.env.example` et variables d'environnement.
- Aucun appel payant, achat ou publication en ligne sans accord explicite.
- Aucun commit avant validation de la phase, puis un commit par phase validée.

**Définition de « terminé » pour un chapitre**
- [ ] Tous les livrables de la section 2 existent et respectent la trame.
- [ ] Chaque objectif est enseigné, pratiqué ou évalué, et la vérification les couvre tous.
- [ ] Le minimum de pratique de la section 5 est atteint : exemples, mini-labs, workflow, incident, étude de cas.
- [ ] Chaque extrait de code et chaque workflow a été exécuté, et sa sortie est expliquée.
- [ ] Une relecture « étudiant seul » a été faite : aucun terme non défini, aucune étape sautée, commandes rejouées dans un environnement neuf.
- [ ] Toutes les implémentations compilent et passent les tests communs.
- [ ] `make check` passe et les PDF se construisent depuis un clone neuf.
- [ ] Les PDF ont été **convertis en images et relus visuellement** : numérotation, débordements, lisibilité des diagrammes, code non tronqué.
- [ ] Aucun corrigé dans les PDF étudiants.
- [ ] Les durées sont réalistes et conformes au planning.
- [ ] `SUIVI.md` est à jour, limites comprises.

## 12. Phases et messages à envoyer

### Phase 0 : socle
Produire `CLAUDE.md`, `SUIVI.md`, le syllabus complet, la matrice de compétences, le planning, l'inventaire vérifié, la couverture, les gabarits, les images Docker, `build_pdf.py`, les contrôles et le faux serveur LLM. Prouver la chaîne avec un **court document de démonstration** (cours et slides) contenant code, tableau, formule, diagramme, photo et bibliographie. Ne rédiger aucun chapitre.

> `Lis PROMPT.md en entier et exécute la phase 0 uniquement.`

### Phase 1 : chapitre pilote
Réaliser intégralement le chapitre 01, dans les sept langages. Il fixe le niveau d'exigence. Après relecture, reporter les corrections dans les gabarits et `CLAUDE.md`.

> `Phase 0 validée. Lis CLAUDE.md, SUIVI.md et PROMPT.md, puis exécute la phase 1.`

### Phases 2 à 32 : un chapitre par phase
Suivre l'ordre du programme, de préférence avec une session neuve par chapitre. Si un chapitre est trop long pour une session, le découper dans `SUIVI.md` : d'abord les exemples et l'atelier testés, puis le cours et les slides.

> `Chapitre <NN-1> validé. Lis CLAUDE.md, SUIVI.md et PROMPT.md, puis réalise le chapitre <NN>.`

En cas de corrections :

> `Corrections sur le chapitre <NN> : <liste>. Applique-les, et reporte dans CLAUDE.md celles qui valent pour tous les chapitres.`

### Phase 33 : projet et assemblage
Réaliser le chapitre 33, le glossaire et la bibliographie générale, la relecture de cohérence d'ensemble, la vérification finale des liens et versions, puis la construction complète depuis un clone neuf.

> `Chapitre 32 validé. Lis CLAUDE.md, SUIVI.md et PROMPT.md, puis exécute la phase 33.`
