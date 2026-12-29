<!-- Fichier généré par scripts/generer_syllabus.py : ne pas modifier à la main. -->

# Développement de workflows d'applications intégrant des IA

Cursus de Master, par Thierry GAYET (<Thierry.gayet@labworks.fr>). Version 0.1.

**34 chapitres, 447 h dont 349 h encadrées, 495 technologies recensées.** Chapitres rédigés : 34 sur 34.

## Sommaire

- [Démarrage rapide](#démarrage-rapide)
- [Vue d'ensemble](#vue-densemble)
- [Table des matières détaillée](#table-des-matières-détaillée)
  - [Partie I. Fondations](#partie-1)
  - [Partie II. Applications LLM](#partie-2)
  - [Partie III. Données et connaissances](#partie-3)
  - [Partie IV. Agents](#partie-4)
  - [Partie V. Moteurs de workflow](#partie-5)
  - [Partie VI. Qualité, sécurité et mise en production](#partie-6)
  - [Partie VII. Cycles opérationnels de l'IA](#partie-7)
  - [Partie VIII. Spécialisations (options)](#partie-8)
  - [Partie IX. Synthèse](#partie-9)
  - [Partie X. Panorama du marché](#partie-10)
- [Organisation du dépôt](#organisation-du-dépôt)
- [Documents de référence](#documents-de-référence)

## Démarrage rapide

Prérequis : Git, Docker, Python 3.11 ou plus récent.

```bash
make images                    # construit les deux images Docker, une seule fois
make chapitre N=01             # produit les PDF du chapitre 01 dans output/
make -j4 check                 # lance tous les contrôles
```

## Vue d'ensemble

| N° | Chapitre | Niveau | Total | Pratique | État |
|---|---|---|---|---|---|
| 01 | [Environnement de travail et installation des dépendances](#chapitre-01) | Fondamental | 11 h | 6 h | rédigé |
| 02 | [Architecture logicielle, API et concurrence](#chapitre-02) | Fondamental | 13 h | 6 h | rédigé |
| 03 | [DevOps et panorama des cinq cycles Ops](#chapitre-03) | Fondamental | 11 h | 6 h | rédigé |
| 04 | [Évolution et fonctionnement interne des LLM](#chapitre-04) | Fondamental | 13 h | 6 h | rédigé |
| 05 | [Inférence locale, quantification et serving](#chapitre-05) | Ingénierie | 11 h | 6 h | rédigé |
| 06 | [API de modèles, streaming et sorties structurées](#chapitre-06) | Ingénierie | 11 h | 6 h | rédigé |
| 07 | [Prompt engineering et context engineering](#chapitre-07) | Ingénierie | 11 h | 6 h | rédigé |
| 08 | [Tool calling et exécution d'outils](#chapitre-08) | Ingénierie | 11 h | 6 h | rédigé |
| 09 | [Gateway LLM, routage et FinOps](#chapitre-09) | Ingénierie | 10 h | 5 h | rédigé |
| 10 | [Pipelines de données et ingestion documentaire](#chapitre-10) | Ingénierie | 11 h | 6 h | rédigé |
| 11 | [Embeddings, recherche vectorielle et reranking](#chapitre-11) | Ingénierie | 13 h | 6 h | rédigé |
| 12 | [RAG, du naïf à l'agentique, et GraphRAG](#chapitre-12) | Ingénierie | 15 h | 8 h | rédigé |
| 13 | [Architectures d'agents, codées sans framework](#chapitre-13) | Ingénierie | 15 h | 8 h | rédigé |
| 14 | [Frameworks d'agents : comparaison et choix](#chapitre-14) | Ingénierie | 14 h | 8 h | rédigé |
| 15 | [Mémoire, état et contexte des agents](#chapitre-15) | Ingénierie | 10 h | 5 h | rédigé |
| 16 | [MCP : serveurs, clients et autorisation](#chapitre-16) | Ingénierie | 15 h | 8 h | rédigé |
| 17 | [Systèmes multi-agents et A2A](#chapitre-17) | Expert | 14 h | 7 h | rédigé |
| 18 | [Interfaces agentiques et validation humaine](#chapitre-18) | Ingénierie | 10 h | 5 h | rédigé |
| 19 | [Workflows No-Code et Low-Code](#chapitre-19) | Ingénierie | 16 h | 10 h | rédigé |
| 20 | [Exécution durable et orchestration distribuée](#chapitre-20) | Expert | 15 h | 8 h | rédigé |
| 21 | [Évaluation et tests des systèmes IA](#chapitre-21) | Expert | 11 h | 6 h | rédigé |
| 22 | [Observabilité des LLM et des agents](#chapitre-22) | Expert | 11 h | 6 h | rédigé |
| 23 | [Sécurité des applications agentiques](#chapitre-23) | Expert | 15 h | 8 h | rédigé |
| 24 | [Gouvernance, conformité et gestion des risques](#chapitre-24) | Expert | 8 h | 3 h | rédigé |
| 25 | [Déploiement, CI/CD, Kubernetes et GPU](#chapitre-25) | Expert | 15 h | 8 h | rédigé |
| 26 | [MLOps : du jeu de données au réentraînement](#chapitre-26) | Expert | 16 h | 9 h | rédigé |
| 27 | [Fine-tuning et adaptation des modèles](#chapitre-27) | Expert | 14 h | 7 h | rédigé |
| 28 | [LLMOps : exploiter une application LLM](#chapitre-28) | Expert | 15 h | 9 h | rédigé |
| 29 | [AgentOps : exploiter des agents autonomes](#chapitre-29) | Expert | 13 h | 7 h | rédigé |
| 30 | [AIOps : l'IA au service de l'exploitation](#chapitre-30) | Expert | 11 h | 6 h | rédigé |
| 31 | [Agents de développement et pilotage de navigateur](#chapitre-31) | Expert | 10 h | 5 h | rédigé |
| 32 | [IA multimodale : vision, audio, image, vidéo](#chapitre-32) | Expert | 11 h | 6 h | rédigé |
| 33 | [Projet d'ingénierie et soutenance](#chapitre-33) | Expert | 36 h | 16 h | rédigé |
| 34 | [Acteurs, plateformes et agents IA du marché](#chapitre-34) | Ingénierie | 11 h | 6 h | rédigé |

## Table des matières détaillée

<a id="partie-1"></a>

### Partie I. Fondations

<a id="chapitre-01"></a>

#### Chapitre 01. Environnement de travail et installation des dépendances

Fondamental · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : aucun

Prérequis : Terminal Linux, Git, un langage de programmation.

- **01.1 Cours**
  - 01.1.1 Carte de l'écosystème : à quelle question répond chaque famille d'outils (45 min)
  - 01.1.2 Linux, processus, réseau et conteneurs : ce qu'il faut maîtriser (45 min)
  - 01.1.3 Dépendances figées, secrets et reproductibilité (30 min)
- **01.2 Démonstrations**
  - 01.2.1 Du clone au premier appel d'un modèle, en direct (30 min)
  - 01.2.2 Débogage pas à pas d'un même programme dans deux langages (30 min)
- **01.3 Pratique**
  - 01.3.1 Mini-lab : Construire et inspecter une image Docker (30 min)
  - 01.3.2 Mini-lab : Composer deux services et leur réseau (30 min)
  - 01.3.3 Mini-lab : Appeler un modèle avec curl et lire la réponse JSON (30 min)
  - 01.3.4 Découverte : lancer le poste et compiler les sept programmes minimaux (45 min)
  - 01.3.5 Application : écrire l'appel au modèle dans un premier langage (45 min)
  - 01.3.6 Application : écrire l'outil de diagnostic et ses tests (45 min)
  - 01.3.7 Approfondissement : porter l'appel dans un second langage et comparer (45 min)
  - 01.3.8 Incident : Un conteneur redémarre en boucle : port occupé et secret absent (30 min)
- **01.4 Vérification**
  - 01.4.1 QCM (15 min)
  - 01.4.2 Questions ouvertes (15 min)
  - 01.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un incident dû à une dépendance non figée
- **Documents** : [cours](docs/chapters/01/cours.md), [slides](docs/chapters/01/slides.md), [atelier](examples/01/enonce.md), [solution](examples/01/solution/README.md), [vérification](docs/chapters/01/verification.md), [démonstration](docs/chapters/01/demo.md)

<a id="chapitre-02"></a>

#### Chapitre 02. Architecture logicielle, API et concurrence

Fondamental · 13 h (cours 3, démonstration 1, pratique 5, personnel 3, vérification 1) · Chapitres requis : [01](#chapitre-01)

Prérequis : Chapitre 01, bases de HTTP.

- **02.1 Cours**
  - 02.1.1 Architecture hexagonale et frontières du domaine (45 min)
  - 02.1.2 REST, GraphQL, gRPC, SSE, WebSocket et JSON-RPC : choisir selon l'échange (45 min)
  - 02.1.3 Concurrence : threads, boucle d'événements, annulation et délais (45 min)
  - 02.1.4 Résilience, cohérence des données et sécurité des échanges (45 min)
- **02.2 Démonstrations**
  - 02.2.1 Une API qui diffuse un flux SSE, observée octet par octet (30 min)
  - 02.2.2 Le circuit breaker s'ouvre puis se referme (30 min)
- **02.3 Pratique**
  - 02.3.1 Mini-lab : Rendre une opération idempotente (30 min)
  - 02.3.2 Mini-lab : Lire un flux SSE sans bibliothèque (30 min)
  - 02.3.3 Mini-lab : Valider un jeton JWT et refuser les jetons falsifiés (30 min)
  - 02.3.4 Découverte : appeler un service sain et mesurer sa latence (45 min)
  - 02.3.5 Application : ajouter délai, reprise et attente exponentielle (45 min)
  - 02.3.6 Application : ajouter circuit breaker et limitation de concurrence (45 min)
  - 02.3.7 Approfondissement : comparer deux modèles de concurrence sous charge (45 min)
  - 02.3.8 Incident : Un service lent épuise les connexions de tous les autres (30 min)
- **02.4 Vérification**
  - 02.4.1 QCM (15 min)
  - 02.4.2 Questions ouvertes (15 min)
  - 02.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une panne en cascade documentée publiquement
- **Documents** : [cours](docs/chapters/02/cours.md), [slides](docs/chapters/02/slides.md), [atelier](examples/02/enonce.md), [solution](examples/02/solution/README.md), [vérification](docs/chapters/02/verification.md), [démonstration](docs/chapters/02/demo.md)

<a id="chapitre-03"></a>

#### Chapitre 03. DevOps et panorama des cinq cycles Ops

Fondamental · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [01](#chapitre-01), [02](#chapitre-02)

Prérequis : Git, Docker, tests unitaires.

- **03.1 Cours**
  - 03.1.1 DevOps : du commit à la production, puis retour (45 min)
  - 03.1.2 SLO, budget d'erreur, infrastructure as code et GitOps (45 min)
  - 03.1.3 DevOps, MLOps, LLMOps, AgentOps et AIOps : panorama et empilement (30 min)
- **03.2 Démonstrations**
  - 03.2.1 Un commit traverse le pipeline jusqu'au déploiement (30 min)
  - 03.2.2 Un test échoue, puis retour arrière en production simulée (30 min)
- **03.3 Pratique**
  - 03.3.1 Mini-lab : Écrire un premier pipeline de tests (30 min)
  - 03.3.2 Mini-lab : Construire et signer une image dans le pipeline (30 min)
  - 03.3.3 Mini-lab : Critiquer trois schémas Ops publiés en ligne (30 min)
  - 03.3.4 Découverte : exécuter le pipeline fourni et lire chaque étape (45 min)
  - 03.3.5 Application : ajouter tests d'intégration et analyse statique (45 min)
  - 03.3.6 Application : publier et déployer automatiquement (45 min)
  - 03.3.7 Approfondissement : déploiement progressif et retour arrière automatique (45 min)
  - 03.3.8 Incident : Le pipeline passe sur un poste et échoue sur le serveur (30 min)
- **03.4 Vérification**
  - 03.4.1 QCM (15 min)
  - 03.4.2 Questions ouvertes (15 min)
  - 03.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Le parcours DevOps d'une organisation et ses mesures
- **Documents** : [cours](docs/chapters/03/cours.md), [slides](docs/chapters/03/slides.md), [atelier](examples/03/enonce.md), [solution](examples/03/solution/README.md), [vérification](docs/chapters/03/verification.md), [démonstration](docs/chapters/03/demo.md)

<a id="chapitre-04"></a>

#### Chapitre 04. Évolution et fonctionnement interne des LLM

Fondamental · 13 h (cours 3, démonstration 1, pratique 5, personnel 3, vérification 1) · Chapitres requis : [01](#chapitre-01)

Prérequis : Algèbre linéaire, probabilités, Python.

- **04.1 Cours**
  - 04.1.1 Des vecteurs de mots au Transformer : l'arbre d'évolution, prolongé jusqu'à aujourd'hui (45 min)
  - 04.1.2 Tokenisation, embeddings et positions (45 min)
  - 04.1.3 L'attention calculée à la main, puis le bloc Transformer (45 min)
  - 04.1.4 Entraînement, alignement, génération et hallucinations (45 min)
- **04.2 Démonstrations**
  - 04.2.1 Visualiser jetons et poids d'attention d'un petit modèle (30 min)
  - 04.2.2 Faire varier température, top-k et top-p (30 min)
- **04.3 Pratique**
  - 04.3.1 Mini-lab : Tokeniser le même texte dans trois langues (30 min)
  - 04.3.2 Mini-lab : Calculer une attention à trois jetons sur papier, puis vérifier (30 min)
  - 04.3.3 Mini-lab : Mesurer l'effet du KV cache (30 min)
  - 04.3.4 Découverte : explorer un tokeniseur existant (45 min)
  - 04.3.5 Application : coder BPE et l'entraîner sur un petit corpus (45 min)
  - 04.3.6 Application : coder une tête d'attention masquée (45 min)
  - 04.3.7 Approfondissement : assembler un mini-GPT et l'échantillonner (45 min)
  - 04.3.8 Incident : Un modèle répète la même phrase sans fin (30 min)
- **04.4 Vérification**
  - 04.4.1 QCM (15 min)
  - 04.4.2 Questions ouvertes (15 min)
  - 04.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un benchmark dont les résultats étaient contaminés
- **Documents** : [cours](docs/chapters/04/cours.md), [slides](docs/chapters/04/slides.md), [atelier](examples/04/enonce.md), [solution](examples/04/solution/README.md), [vérification](docs/chapters/04/verification.md), [démonstration](docs/chapters/04/demo.md)

<a id="chapitre-05"></a>

#### Chapitre 05. Inférence locale, quantification et serving

Ingénierie · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [01](#chapitre-01), [04](#chapitre-04)

Prérequis : Chapitre 04, notions de GPU.

- **05.1 Cours**
  - 05.1.1 Anatomie d'une inférence : prefill, decode et KV cache (45 min)
  - 05.1.2 Quantification : ce qu'on gagne et ce qu'on perd (45 min)
  - 05.1.3 Batching continu et choix d'un moteur (30 min)
- **05.2 Démonstrations**
  - 05.2.1 Le même modèle sur CPU, sur GPU, puis réparti (30 min)
  - 05.2.2 Requêtes simultanées et saturation (30 min)
- **05.3 Pratique**
  - 05.3.1 Mini-lab : Estimer puis mesurer la VRAM (30 min)
  - 05.3.2 Mini-lab : Mesurer TTFT et débit (30 min)
  - 05.3.3 Mini-lab : Convertir et quantifier un modèle en GGUF (30 min)
  - 05.3.4 Découverte : lancer deux moteurs avec le même modèle (45 min)
  - 05.3.5 Application : écrire le banc de mesure (45 min)
  - 05.3.6 Application : comparer trois quantifications, vitesse et qualité (45 min)
  - 05.3.7 Approfondissement : tracer la courbe de charge et trouver le point de rupture (45 min)
  - 05.3.8 Incident : Mémoire GPU insuffisante quand le contexte grandit (30 min)
- **05.4 Vérification**
  - 05.4.1 QCM (15 min)
  - 05.4.2 Questions ouvertes (15 min)
  - 05.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Le dimensionnement d'un service d'inférence en entreprise
- **Documents** : [cours](docs/chapters/05/cours.md), [slides](docs/chapters/05/slides.md), [atelier](examples/05/enonce.md), [solution](examples/05/solution/README.md), [vérification](docs/chapters/05/verification.md), [démonstration](docs/chapters/05/demo.md)

<a id="partie-2"></a>

### Partie II. Applications LLM

<a id="chapitre-06"></a>

#### Chapitre 06. API de modèles, streaming et sorties structurées

Ingénierie · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [02](#chapitre-02), [04](#chapitre-04)

Prérequis : HTTP, SSE, JSON.

- **06.1 Cours**
  - 06.1.1 Anatomie d'une requête et d'une réponse, jeton par jeton (45 min)
  - 06.1.2 Sorties structurées et génération contrainte (45 min)
  - 06.1.3 Erreurs, quotas et différences entre fournisseurs (30 min)
- **06.2 Démonstrations**
  - 06.2.1 Observer un flux sur le réseau (30 min)
  - 06.2.2 Un même appel vers un modèle local et un modèle distant (30 min)
- **06.3 Pratique**
  - 06.3.1 Mini-lab : Tenir une conversation à plusieurs tours (30 min)
  - 06.3.2 Mini-lab : Valider une sortie avec un schéma JSON (30 min)
  - 06.3.3 Mini-lab : Gérer un code 429 correctement (30 min)
  - 06.3.4 Découverte : appel complet et affichage de la consommation (45 min)
  - 06.3.5 Application : lire le flux et afficher au fil de l'eau (45 min)
  - 06.3.6 Application : extraire des données structurées et les valider (45 min)
  - 06.3.7 Approfondissement : annuler, reprendre et changer de fournisseur (45 min)
  - 06.3.8 Incident : Des accents corrompus et des fragments JSON coupés dans le flux (30 min)
- **06.4 Vérification**
  - 06.4.1 QCM (15 min)
  - 06.4.2 Questions ouvertes (15 min)
  - 06.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : L'intégration d'une API de modèle dans un produit existant
- **Documents** : [cours](docs/chapters/06/cours.md), [slides](docs/chapters/06/slides.md), [atelier](examples/06/enonce.md), [solution](examples/06/solution/README.md), [vérification](docs/chapters/06/verification.md), [démonstration](docs/chapters/06/demo.md)

<a id="chapitre-07"></a>

#### Chapitre 07. Prompt engineering et context engineering

Ingénierie · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [06](#chapitre-06)

Prérequis : Chapitre 06.

- **07.1 Cours**
  - 07.1.1 Du prompt au contexte : instructions, exemples, données et outils (45 min)
  - 07.1.2 Techniques éprouvées, limites et idées reçues (45 min)
  - 07.1.3 Versionner, tester et optimiser automatiquement (30 min)
- **07.2 Démonstrations**
  - 07.2.1 Améliorer un prompt en mesurant à chaque essai (30 min)
  - 07.2.2 Le même contenu placé au début, au milieu et à la fin (30 min)
- **07.3 Pratique**
  - 07.3.1 Mini-lab : Zero-shot contre few-shot (30 min)
  - 07.3.2 Mini-lab : Séparer instructions et données non fiables (30 min)
  - 07.3.3 Mini-lab : Compresser un contexte trop long (30 min)
  - 07.3.4 Découverte : mesurer un prompt naïf sur 30 cas (45 min)
  - 07.3.5 Application : corriger par familles d'erreurs (45 min)
  - 07.3.6 Application : versionner et bloquer les régressions (45 min)
  - 07.3.7 Approfondissement : optimisation automatique et contrôle du surapprentissage (45 min)
  - 07.3.8 Incident : Une modification anodine fait chuter la qualité (30 min)
- **07.4 Vérification**
  - 07.4.1 QCM (15 min)
  - 07.4.2 Questions ouvertes (15 min)
  - 07.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : La gestion de prompts dans un produit en production
- **Documents** : [cours](docs/chapters/07/cours.md), [slides](docs/chapters/07/slides.md), [atelier](examples/07/enonce.md), [solution](examples/07/solution/README.md), [vérification](docs/chapters/07/verification.md), [démonstration](docs/chapters/07/demo.md)

<a id="chapitre-08"></a>

#### Chapitre 08. Tool calling et exécution d'outils

Ingénierie · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [06](#chapitre-06), [07](#chapitre-07)

Prérequis : Chapitres 06 et 07.

- **08.1 Cours**
  - 08.1.1 Le contrat d'outil et la boucle d'appel (45 min)
  - 08.1.2 Validation, erreurs utiles au modèle et idempotence (45 min)
  - 08.1.3 Isolation, droits et validation humaine (30 min)
- **08.2 Démonstrations**
  - 08.2.1 Suivre un appel d'outil message par message (30 min)
  - 08.2.2 Un argument malveillant bloqué par la validation (30 min)
- **08.3 Pratique**
  - 08.3.1 Mini-lab : Décrire un outil et observer le choix du modèle (30 min)
  - 08.3.2 Mini-lab : Renvoyer une erreur que le modèle sait exploiter (30 min)
  - 08.3.3 Mini-lab : Exécuter un outil dans un conteneur sans réseau (30 min)
  - 08.3.4 Découverte : un outil, un aller-retour (45 min)
  - 08.3.5 Application : boucle complète avec limite de tours (45 min)
  - 08.3.6 Application : outils système en lecture seule et validation (45 min)
  - 08.3.7 Approfondissement : appels parallèles et délais (45 min)
  - 08.3.8 Incident : L'agent appelle le même outil sans s'arrêter (30 min)
- **08.4 Vérification**
  - 08.4.1 QCM (15 min)
  - 08.4.2 Questions ouvertes (15 min)
  - 08.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un outil trop permissif et ses conséquences
- **Documents** : [cours](docs/chapters/08/cours.md), [slides](docs/chapters/08/slides.md), [atelier](examples/08/enonce.md), [solution](examples/08/solution/README.md), [vérification](docs/chapters/08/verification.md), [démonstration](docs/chapters/08/demo.md)

<a id="chapitre-09"></a>

#### Chapitre 09. Gateway LLM, routage et FinOps

Ingénierie · 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1) · Chapitres requis : [06](#chapitre-06)

Prérequis : Chapitre 06, notions de coût.

- **09.1 Cours**
  - 09.1.1 Pourquoi une gateway : routage, repli, cache et quotas (45 min)
  - 09.1.2 Coût par requête, coût d'un GPU et énergie (45 min)
  - 09.1.3 Router vers le bon modèle sans dégrader la qualité (30 min)
- **09.2 Démonstrations**
  - 09.2.1 Un fournisseur tombe, le service continue (30 min)
  - 09.2.2 Le tableau des coûts par équipe (30 min)
- **09.3 Pratique**
  - 09.3.1 Mini-lab : Calculer le coût d'une conversation (30 min)
  - 09.3.2 Mini-lab : Mesurer le gain d'un cache (30 min)
  - 09.3.3 Mini-lab : Fixer un budget et observer son dépassement (30 min)
  - 09.3.4 Découverte : placer la gateway devant deux modèles (45 min)
  - 09.3.5 Application : repli, quotas et clés par équipe (45 min)
  - 09.3.6 Approfondissement : routage par difficulté et calcul de rentabilité (30 min)
  - 09.3.7 Incident : La facture double sans hausse du trafic (30 min)
- **09.4 Vérification**
  - 09.4.1 QCM (15 min)
  - 09.4.2 Questions ouvertes (15 min)
  - 09.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une optimisation de coût publiée avec ses chiffres
- **Documents** : [cours](docs/chapters/09/cours.md), [slides](docs/chapters/09/slides.md), [atelier](examples/09/enonce.md), [solution](examples/09/solution/README.md), [vérification](docs/chapters/09/verification.md), [démonstration](docs/chapters/09/demo.md)

<a id="partie-3"></a>

### Partie III. Données et connaissances

<a id="chapitre-10"></a>

#### Chapitre 10. Pipelines de données et ingestion documentaire

Ingénierie · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [02](#chapitre-02)

Prérequis : Python, SQL.

- **10.1 Cours**
  - 10.1.1 Lots, flux, courtiers et capture de changements (45 min)
  - 10.1.2 Extraire texte, tableaux et images : parsing et OCR (45 min)
  - 10.1.3 Découpage, métadonnées, déduplication, qualité et lignage (30 min)
- **10.2 Démonstrations**
  - 10.2.1 Un PDF numérisé devient un document structuré (30 min)
  - 10.2.2 Le même corpus découpé de trois façons (30 min)
- **10.3 Pratique**
  - 10.3.1 Mini-lab : Extraire un tableau complexe (30 min)
  - 10.3.2 Mini-lab : Détecter les doublons et les quasi-doublons (30 min)
  - 10.3.3 Mini-lab : Rejouer un message sans créer de doublon (30 min)
  - 10.3.4 Découverte : ingérer dix documents propres (45 min)
  - 10.3.5 Application : traiter le corpus imparfait (45 min)
  - 10.3.6 Application : contrôles de qualité et quarantaine (45 min)
  - 10.3.7 Approfondissement : ingestion au fil de l'eau par messages (45 min)
  - 10.3.8 Incident : Des caractères illisibles apparaissent dans un tiers des fragments (30 min)
- **10.4 Vérification**
  - 10.4.1 QCM (15 min)
  - 10.4.2 Questions ouvertes (15 min)
  - 10.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une chaîne documentaire à grande échelle
- **Documents** : [cours](docs/chapters/10/cours.md), [slides](docs/chapters/10/slides.md), [atelier](examples/10/enonce.md), [solution](examples/10/solution/README.md), [vérification](docs/chapters/10/verification.md), [démonstration](docs/chapters/10/demo.md)

<a id="chapitre-11"></a>

#### Chapitre 11. Embeddings, recherche vectorielle et reranking

Ingénierie · 13 h (cours 3, démonstration 1, pratique 5, personnel 3, vérification 1) · Chapitres requis : [04](#chapitre-04), [10](#chapitre-10)

Prérequis : Chapitre 10, algèbre linéaire.

- **11.1 Cours**
  - 11.1.1 Représenter le sens : embeddings et similarités (45 min)
  - 11.1.2 BM25 et recherche creuse, calculés à la main (45 min)
  - 11.1.3 Index approchés : HNSW, IVF et leurs réglages (45 min)
  - 11.1.4 Fusion, interaction tardive et reranking (45 min)
- **11.2 Démonstrations**
  - 11.2.1 Naviguer dans un espace d'embeddings (30 min)
  - 11.2.2 Rappel et latence quand l'index change (30 min)
- **11.3 Pratique**
  - 11.3.1 Mini-lab : Calculer BM25 sur trois documents (30 min)
  - 11.3.2 Mini-lab : Comparer cosinus et produit scalaire (30 min)
  - 11.3.3 Mini-lab : Ajouter un reranker et mesurer son effet (30 min)
  - 11.3.4 Découverte : recherche exacte par similarité (45 min)
  - 11.3.5 Application : BM25 et fusion des classements (45 min)
  - 11.3.6 Application : indexer dans Qdrant avec filtres (45 min)
  - 11.3.7 Approfondissement : courbe rappel contre latence (45 min)
  - 11.3.8 Incident : Les recherches exactes de références produit ne trouvent rien (30 min)
- **11.4 Vérification**
  - 11.4.1 QCM (15 min)
  - 11.4.2 Questions ouvertes (15 min)
  - 11.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Le passage à la recherche hybride d'un site public
- **Documents** : [cours](docs/chapters/11/cours.md), [slides](docs/chapters/11/slides.md), [atelier](examples/11/enonce.md), [solution](examples/11/solution/README.md), [vérification](docs/chapters/11/verification.md), [démonstration](docs/chapters/11/demo.md)

<a id="chapitre-12"></a>

#### Chapitre 12. RAG, du naïf à l'agentique, et GraphRAG

Ingénierie · 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [07](#chapitre-07), [10](#chapitre-10), [11](#chapitre-11)

Prérequis : Chapitres 07, 10 et 11.

- **12.1 Cours**
  - 12.1.1 Le RAG naïf et ses modes d'échec (45 min)
  - 12.1.2 Améliorer la question et la récupération (45 min)
  - 12.1.3 RAPTOR, GraphRAG et connaissances structurées (45 min)
  - 12.1.4 CRAG, Self-RAG et RAG agentique (45 min)
- **12.2 Démonstrations**
  - 12.2.1 Une question suivie de bout en bout (45 min)
  - 12.2.2 Une réponse fausse, disséquée étape par étape (45 min)
  - 12.2.3 Vecteurs contre graphe sur une question multi-documents (30 min)
- **12.3 Pratique**
  - 12.3.1 Mini-lab : Imposer des citations et les vérifier (30 min)
  - 12.3.2 Mini-lab : Réécrire et décomposer une question (30 min)
  - 12.3.3 Mini-lab : Récupérer l'enfant, transmettre le parent (30 min)
  - 12.3.4 Découverte : RAG naïf et première mesure (45 min)
  - 12.3.5 Application : étape 1, découpage et métadonnées (45 min)
  - 12.3.6 Application : étape 2, recherche hybride (45 min)
  - 12.3.7 Application : étape 3, reranking (45 min)
  - 12.3.8 Application : étape 4, réécriture de requêtes (30 min)
  - 12.3.9 Approfondissement : étape 5, contrôle correctif et agentique (30 min)
  - 12.3.10 Incident : Le système répond avec assurance hors de son corpus (30 min)
- **12.4 Vérification**
  - 12.4.1 QCM (15 min)
  - 12.4.2 Questions ouvertes (15 min)
  - 12.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un assistant documentaire et ses leçons
- **Documents** : [cours](docs/chapters/12/cours.md), [slides](docs/chapters/12/slides.md), [atelier](examples/12/enonce.md), [solution](examples/12/solution/README.md), [vérification](docs/chapters/12/verification.md), [démonstration](docs/chapters/12/demo.md)

<a id="partie-4"></a>

### Partie IV. Agents

<a id="chapitre-13"></a>

#### Chapitre 13. Architectures d'agents, codées sans framework

Ingénierie · 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [08](#chapitre-08)

Prérequis : Chapitre 08.

- **13.1 Cours**
  - 13.1.1 Du script à l'agent : degrés d'autonomie (45 min)
  - 13.1.2 ReAct, planification et réflexion (45 min)
  - 13.1.3 L'agent comme machine à états (45 min)
  - 13.1.4 Budgets, arrêts et reprises (45 min)
- **13.2 Démonstrations**
  - 13.2.1 Un agent résout une tâche, trace commentée (45 min)
  - 13.2.2 La même tâche avec et sans planification (45 min)
  - 13.2.3 Un agent qui échoue, puis sa correction (30 min)
- **13.3 Pratique**
  - 13.3.1 Mini-lab : Écrire la boucle minimale (30 min)
  - 13.3.2 Mini-lab : Ajouter un budget de tours et de jetons (30 min)
  - 13.3.3 Mini-lab : Router vers le bon spécialiste (30 min)
  - 13.3.4 Découverte : agent à un outil (45 min)
  - 13.3.5 Application : boucle ReAct complète (45 min)
  - 13.3.6 Application : états explicites et journal (45 min)
  - 13.3.7 Application : planifier puis exécuter (45 min)
  - 13.3.8 Application : critiquer et corriger (30 min)
  - 13.3.9 Approfondissement : comparer les architectures sur dix tâches (30 min)
  - 13.3.10 Incident : L'agent annonce un succès alors que l'outil a échoué (30 min)
- **13.4 Vérification**
  - 13.4.1 QCM (15 min)
  - 13.4.2 Questions ouvertes (15 min)
  - 13.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un cas où un workflow fixe a battu l'agent
- **Documents** : [cours](docs/chapters/13/cours.md), [slides](docs/chapters/13/slides.md), [atelier](examples/13/enonce.md), [solution](examples/13/solution/README.md), [vérification](docs/chapters/13/verification.md), [démonstration](docs/chapters/13/demo.md)

<a id="chapitre-14"></a>

#### Chapitre 14. Frameworks d'agents : comparaison et choix

Ingénierie · 14 h (cours 2, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [13](#chapitre-13)

Prérequis : Chapitre 13.

- **14.1 Cours**
  - 14.1.1 Graphes d'états, agents typés et équipes de rôles (45 min)
  - 14.1.2 Ce que le framework fait à votre place (45 min)
  - 14.1.3 Critères de choix : contrôle, dépendances, tests et maintenance (30 min)
- **14.2 Démonstrations**
  - 14.2.1 Le graphe LangGraph s'exécute nœud par nœud (45 min)
  - 14.2.2 Pydantic AI refuse une sortie invalide (45 min)
  - 14.2.3 Une équipe CrewAI et ses échanges réels (30 min)
- **14.3 Pratique**
  - 14.3.1 Mini-lab : Dessiner puis coder un graphe à trois nœuds (30 min)
  - 14.3.2 Mini-lab : Injecter une dépendance et tester sans modèle (30 min)
  - 14.3.3 Mini-lab : Intercepter les requêtes d'un framework (30 min)
  - 14.3.4 Découverte : porter l'agent dans LangGraph (45 min)
  - 14.3.5 Application : branches, cycles et reprise (45 min)
  - 14.3.6 Application : même agent avec Pydantic AI (45 min)
  - 14.3.7 Application : même agent avec CrewAI (45 min)
  - 14.3.8 Application : tests communs et mesures (30 min)
  - 14.3.9 Approfondissement : grille étendue à deux autres frameworks (30 min)
  - 14.3.10 Incident : Une mise à jour mineure du framework change le comportement (30 min)
- **14.4 Vérification**
  - 14.4.1 QCM (15 min)
  - 14.4.2 Questions ouvertes (15 min)
  - 14.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une équipe qui a retiré son framework
- **Documents** : [cours](docs/chapters/14/cours.md), [slides](docs/chapters/14/slides.md), [atelier](examples/14/enonce.md), [solution](examples/14/solution/README.md), [vérification](docs/chapters/14/verification.md), [démonstration](docs/chapters/14/demo.md)

<a id="chapitre-15"></a>

#### Chapitre 15. Mémoire, état et contexte des agents

Ingénierie · 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1) · Chapitres requis : [13](#chapitre-13), [14](#chapitre-14)

Prérequis : Chapitre 13, SQL.

- **15.1 Cours**
  - 15.1.1 État, contexte et mémoire : trois choses distinctes (45 min)
  - 15.1.2 Mémoires épisodique, sémantique, procédurale et graphe temporel (45 min)
  - 15.1.3 Écrire, rappeler, oublier et effacer (30 min)
- **15.2 Démonstrations**
  - 15.2.1 Un agent tué en plein travail reprend sa tâche (30 min)
  - 15.2.2 Deux faits contradictoires dans la mémoire (30 min)
- **15.3 Pratique**
  - 15.3.1 Mini-lab : Résumer un historique sans perdre l'essentiel (30 min)
  - 15.3.2 Mini-lab : Enregistrer et restaurer un point de reprise (30 min)
  - 15.3.3 Mini-lab : Effacer toutes les traces d'un utilisateur (30 min)
  - 15.3.4 Découverte : persister une conversation (45 min)
  - 15.3.5 Application : reprise exacte après arrêt brutal (45 min)
  - 15.3.6 Approfondissement : rappel sélectif et oubli mesurés (30 min)
  - 15.3.7 Incident : L'agent mélange les souvenirs de deux utilisateurs (30 min)
- **15.4 Vérification**
  - 15.4.1 QCM (15 min)
  - 15.4.2 Questions ouvertes (15 min)
  - 15.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une mémoire d'agent en production
- **Documents** : [cours](docs/chapters/15/cours.md), [slides](docs/chapters/15/slides.md), [atelier](examples/15/enonce.md), [solution](examples/15/solution/README.md), [vérification](docs/chapters/15/verification.md), [démonstration](docs/chapters/15/demo.md)

<a id="chapitre-16"></a>

#### Chapitre 16. MCP : serveurs, clients et autorisation

Ingénierie · 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [02](#chapitre-02), [08](#chapitre-08)

Prérequis : Chapitres 02 et 08.

- **16.1 Cours**
  - 16.1.1 Pourquoi un protocole : le problème des intégrations multiples (45 min)
  - 16.1.2 Messages, transports et cœur sans état de la révision 2026-07-28 (45 min)
  - 16.1.3 Outils, ressources, prompts et demandes en cours d'appel (45 min)
  - 16.1.4 Autorisation, passerelle, registre et attaques propres à MCP (45 min)
- **16.2 Démonstrations**
  - 16.2.1 Un échange MCP capturé sur le réseau (45 min)
  - 16.2.2 Le même serveur utilisé par deux hôtes différents (45 min)
  - 16.2.3 Une description d'outil piégée (30 min)
- **16.3 Pratique**
  - 16.3.1 Mini-lab : Écrire un message JSON-RPC à la main (30 min)
  - 16.3.2 Mini-lab : Exposer une ressource en lecture seule (30 min)
  - 16.3.3 Mini-lab : Exiger un jeton et vérifier ses droits (30 min)
  - 16.3.4 Découverte : inspecter un serveur existant (45 min)
  - 16.3.5 Application : serveur minimal en entrée et sortie standard (45 min)
  - 16.3.6 Application : transport HTTP et en-têtes requis (45 min)
  - 16.3.7 Application : client et négociation de version (45 min)
  - 16.3.8 Application : autorisation et journal d'audit (30 min)
  - 16.3.9 Approfondissement : passerelle devant plusieurs serveurs (30 min)
  - 16.3.10 Incident : Un client ancien échoue face à un serveur récent (30 min)
- **16.4 Vérification**
  - 16.4.1 QCM (15 min)
  - 16.4.2 Questions ouvertes (15 min)
  - 16.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une faille publique touchant un serveur MCP
- **Documents** : [cours](docs/chapters/16/cours.md), [slides](docs/chapters/16/slides.md), [atelier](examples/16/enonce.md), [solution](examples/16/solution/README.md), [vérification](docs/chapters/16/verification.md), [démonstration](docs/chapters/16/demo.md)

<a id="chapitre-17"></a>

#### Chapitre 17. Systèmes multi-agents et A2A

Expert · 14 h (cours 3, démonstration 1, pratique 6, personnel 3, vérification 1) · Chapitres requis : [13](#chapitre-13), [16](#chapitre-16)

Prérequis : Chapitres 13 et 16.

- **17.1 Cours**
  - 17.1.1 Quand plusieurs agents valent mieux qu'un, et quand non (45 min)
  - 17.1.2 Superviseur, handoff, débat, essaim et tableau noir (45 min)
  - 17.1.3 A2A : découverte, tâches et messages (45 min)
  - 17.1.4 Coûts, conflits et modes de défaillance (45 min)
- **17.2 Démonstrations**
  - 17.2.1 Un superviseur délègue et rassemble (30 min)
  - 17.2.2 Deux agents de langages différents dialoguent en A2A (30 min)
- **17.3 Pratique**
  - 17.3.1 Mini-lab : Écrire une Agent Card (30 min)
  - 17.3.2 Mini-lab : Transmettre un contexte minimal et suffisant (30 min)
  - 17.3.3 Mini-lab : Résoudre un désaccord entre deux agents (30 min)
  - 17.3.4 Découverte : mesurer l'agent unique de référence (45 min)
  - 17.3.5 Application : ajouter superviseur et spécialistes (45 min)
  - 17.3.6 Application : exposer un agent en A2A (45 min)
  - 17.3.7 Application : exécuter en parallèle et fusionner (45 min)
  - 17.3.8 Application : gérer panne et annulation (30 min)
  - 17.3.9 Approfondissement : comparer qualité, durée et coût (30 min)
  - 17.3.10 Incident : Deux agents se renvoient la même tâche (30 min)
- **17.4 Vérification**
  - 17.4.1 QCM (15 min)
  - 17.4.2 Questions ouvertes (15 min)
  - 17.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un système multi-agents et son coût réel
- **Documents** : [cours](docs/chapters/17/cours.md), [slides](docs/chapters/17/slides.md), [atelier](examples/17/enonce.md), [solution](examples/17/solution/README.md), [vérification](docs/chapters/17/verification.md), [démonstration](docs/chapters/17/demo.md)

<a id="chapitre-18"></a>

#### Chapitre 18. Interfaces agentiques et validation humaine

Ingénierie · 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1) · Chapitres requis : [06](#chapitre-06), [13](#chapitre-13)

Prérequis : HTML et JavaScript de base.

- **18.1 Cours**
  - 18.1.1 Montrer ce que fait l'agent : états, étapes et incertitude (45 min)
  - 18.1.2 AG-UI et choix d'une interface (45 min)
  - 18.1.3 Validation humaine : quoi, quand, par qui (30 min)
- **18.2 Démonstrations**
  - 18.2.1 Une approbation suivie de l'interface à l'action (30 min)
  - 18.2.2 Une interface prête à l'emploi branchée sur la gateway (30 min)
- **18.3 Pratique**
  - 18.3.1 Mini-lab : Afficher un flux et l'annuler (30 min)
  - 18.3.2 Mini-lab : Présenter une action et ses conséquences (30 min)
  - 18.3.3 Mini-lab : Gérer l'expiration d'une demande (30 min)
  - 18.3.4 Découverte : afficher la progression de l'agent (45 min)
  - 18.3.5 Application : approuver, modifier ou refuser (45 min)
  - 18.3.6 Approfondissement : reprise après déconnexion et piste d'audit (30 min)
  - 18.3.7 Incident : Une action approuvée deux fois s'exécute deux fois (30 min)
- **18.4 Vérification**
  - 18.4.1 QCM (15 min)
  - 18.4.2 Questions ouvertes (15 min)
  - 18.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : La lassitude d'approbation et ses effets
- **Documents** : [cours](docs/chapters/18/cours.md), [slides](docs/chapters/18/slides.md), [atelier](examples/18/enonce.md), [solution](examples/18/solution/README.md), [vérification](docs/chapters/18/verification.md), [démonstration](docs/chapters/18/demo.md)

<a id="partie-5"></a>

### Partie V. Moteurs de workflow

<a id="chapitre-19"></a>

#### Chapitre 19. Workflows No-Code et Low-Code

Ingénierie · 16 h (cours 2, démonstration 2, pratique 8, personnel 3, vérification 1) · Chapitres requis : [08](#chapitre-08), [12](#chapitre-12)

Prérequis : Chapitres 08 et 12.

- **19.1 Cours**
  - 19.1.1 Workflows visuels : déclencheurs, données, branches et erreurs (45 min)
  - 19.1.2 Limites, versionnement et sécurité (45 min)
  - 19.1.3 Architectures hybrides (30 min)
- **19.2 Démonstrations**
  - 19.2.1 Construire un workflow n8n en direct (45 min)
  - 19.2.2 Le même flux dans Node-RED, message par message (45 min)
  - 19.2.3 Versionner et déployer un workflow visuel (30 min)
- **19.3 Pratique**
  - 19.3.1 Mini-lab : Déclencher par webhook, horaire et fichier (30 min)
  - 19.3.2 Mini-lab : Traiter les erreurs et rejouer un élément (30 min)
  - 19.3.3 Mini-lab : Insérer une validation humaine (30 min)
  - 19.3.4 Découverte : cas métier et version n8n (45 min)
  - 19.3.5 Application : fiabiliser la version n8n (45 min)
  - 19.3.6 Application : version Node-RED (45 min)
  - 19.3.7 Application : version Activepieces (45 min)
  - 19.3.8 Application : version Langflow (45 min)
  - 19.3.9 Application : version Dify (45 min)
  - 19.3.10 Application : version LangGraph (45 min)
  - 19.3.11 Approfondissement : comparaison chiffrée sur les onze critères (45 min)
  - 19.3.12 Incident : Un webhook reçu deux fois crée deux dossiers (30 min)
- **19.4 Vérification**
  - 19.4.1 QCM (15 min)
  - 19.4.2 Questions ouvertes (15 min)
  - 19.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : L'arrêt de Flowise en 2026 : que deviennent les workflows ?
- **Documents** : [cours](docs/chapters/19/cours.md), [slides](docs/chapters/19/slides.md), [atelier](examples/19/enonce.md), [solution](examples/19/solution/README.md), [vérification](docs/chapters/19/verification.md), [démonstration](docs/chapters/19/demo.md)

<a id="chapitre-20"></a>

#### Chapitre 20. Exécution durable et orchestration distribuée

Expert · 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [02](#chapitre-02), [13](#chapitre-13)

Prérequis : Chapitre 02.

- **20.1 Cours**
  - 20.1.1 DAG, machines à états et BPMN (45 min)
  - 20.1.2 Exécution durable : journal, rejeu et déterminisme (45 min)
  - 20.1.3 Saga, compensation et idempotence (45 min)
  - 20.1.4 Choisir : Temporal et ses alternatives (45 min)
- **20.2 Démonstrations**
  - 20.2.1 On tue le processus, le workflow continue (45 min)
  - 20.2.2 Une compensation en trois étapes (45 min)
  - 20.2.3 Un workflow qui attend un humain trois jours (30 min)
- **20.3 Pratique**
  - 20.3.1 Mini-lab : Coder une machine à états persistante (30 min)
  - 20.3.2 Mini-lab : Régler les reprises d'une activité (30 min)
  - 20.3.3 Mini-lab : Provoquer puis corriger un non-déterminisme (30 min)
  - 20.3.4 Découverte : premier workflow Temporal (45 min)
  - 20.3.5 Application : activités, délais et reprises (45 min)
  - 20.3.6 Application : saga avec compensation (45 min)
  - 20.3.7 Application : agent IA dans une activité durable (45 min)
  - 20.3.8 Application : attente d'approbation humaine (30 min)
  - 20.3.9 Approfondissement : versionner un workflow en cours (30 min)
  - 20.3.10 Incident : Un paiement simulé est exécuté deux fois (30 min)
- **20.4 Vérification**
  - 20.4.1 QCM (15 min)
  - 20.4.2 Questions ouvertes (15 min)
  - 20.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une migration vers l'exécution durable
- **Documents** : [cours](docs/chapters/20/cours.md), [slides](docs/chapters/20/slides.md), [atelier](examples/20/enonce.md), [solution](examples/20/solution/README.md), [vérification](docs/chapters/20/verification.md), [démonstration](docs/chapters/20/demo.md)

<a id="partie-6"></a>

### Partie VI. Qualité, sécurité et mise en production

<a id="chapitre-21"></a>

#### Chapitre 21. Évaluation et tests des systèmes IA

Expert · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [07](#chapitre-07), [12](#chapitre-12), [13](#chapitre-13)

Prérequis : Statistiques de base.

- **21.1 Cours**
  - 21.1.1 Tester un système non déterministe (45 min)
  - 21.1.2 Jeux d'évaluation, métriques et LLM-juge (45 min)
  - 21.1.3 Significativité, coût et non-régression (30 min)
- **21.2 Démonstrations**
  - 21.2.1 Une évaluation RAG lue ligne par ligne (30 min)
  - 21.2.2 Un juge trompé par la longueur des réponses (30 min)
- **21.3 Pratique**
  - 21.3.1 Mini-lab : Écrire dix cas de test utiles (30 min)
  - 21.3.2 Mini-lab : Calibrer un juge sur des notes humaines (30 min)
  - 21.3.3 Mini-lab : Calculer un intervalle de confiance (30 min)
  - 21.3.4 Découverte : évaluer l'application du fil rouge (45 min)
  - 21.3.5 Application : tests d'agent et d'appels d'outils (45 min)
  - 21.3.6 Application : barrière de qualité en CI (45 min)
  - 21.3.7 Approfondissement : réduire coût et bruit de l'évaluation (45 min)
  - 21.3.8 Incident : Le score monte alors que les utilisateurs se plaignent (30 min)
- **21.4 Vérification**
  - 21.4.1 QCM (15 min)
  - 21.4.2 Questions ouvertes (15 min)
  - 21.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une évaluation qui a changé une décision
- **Documents** : [cours](docs/chapters/21/cours.md), [slides](docs/chapters/21/slides.md), [atelier](examples/21/enonce.md), [solution](examples/21/solution/README.md), [vérification](docs/chapters/21/verification.md), [démonstration](docs/chapters/21/demo.md)

<a id="chapitre-22"></a>

#### Chapitre 22. Observabilité des LLM et des agents

Expert · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [03](#chapitre-03), [13](#chapitre-13)

Prérequis : Chapitre 03.

- **22.1 Cours**
  - 22.1.1 Traces, métriques et journaux d'une application LLM (45 min)
  - 22.1.2 Conventions OpenTelemetry pour la GenAI et leur stabilité (45 min)
  - 22.1.3 Alertes, coûts et données sensibles (30 min)
- **22.2 Démonstrations**
  - 22.2.1 Une requête suivie dans toute la plateforme (30 min)
  - 22.2.2 Du graphique anormal à la ligne fautive (30 min)
- **22.3 Pratique**
  - 22.3.1 Mini-lab : Créer un span et ses attributs (30 min)
  - 22.3.2 Mini-lab : Mesurer TTFT et jetons en continu (30 min)
  - 22.3.3 Mini-lab : Masquer les données personnelles des traces (30 min)
  - 22.3.4 Découverte : brancher la télémétrie existante (45 min)
  - 22.3.5 Application : instrumenter l'agent et ses outils (45 min)
  - 22.3.6 Application : tableau de bord et alertes (45 min)
  - 22.3.7 Approfondissement : coût par agent et échantillonnage (45 min)
  - 22.3.8 Incident : La latence triple sans aucune erreur visible (30 min)
- **22.4 Vérification**
  - 22.4.1 QCM (15 min)
  - 22.4.2 Questions ouvertes (15 min)
  - 22.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une enquête publiée après incident
- **Documents** : [cours](docs/chapters/22/cours.md), [slides](docs/chapters/22/slides.md), [atelier](examples/22/enonce.md), [solution](examples/22/solution/README.md), [vérification](docs/chapters/22/verification.md), [démonstration](docs/chapters/22/demo.md)

<a id="chapitre-23"></a>

#### Chapitre 23. Sécurité des applications agentiques

Expert · 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [08](#chapitre-08), [12](#chapitre-12), [16](#chapitre-16)

Prérequis : Chapitres 08, 12 et 16.

- **23.1 Cours**
  - 23.1.1 Modèle de menace d'une application agentique (45 min)
  - 23.1.2 Injections, exfiltration et empoisonnement (45 min)
  - 23.1.3 Isolation, identités, politiques et secrets (45 min)
  - 23.1.4 Tester la sécurité et répondre à un incident (45 min)
- **23.2 Démonstrations**
  - 23.2.1 Une injection indirecte dans un document (45 min)
  - 23.2.2 Une politique bloque l'action malgré le modèle (45 min)
  - 23.2.3 Lecture d'une attaque dans les journaux (30 min)
- **23.3 Pratique**
  - 23.3.1 Mini-lab : Attaquer puis défendre un prompt système (30 min)
  - 23.3.2 Mini-lab : Écrire et tester une politique OPA (30 min)
  - 23.3.3 Mini-lab : Filtrer les sorties réseau d'un conteneur (30 min)
  - 23.3.4 Découverte : cartographier le laboratoire et ses actifs (45 min)
  - 23.3.5 Application : mener trois attaques fournies (45 min)
  - 23.3.6 Application : droits minimaux et politiques (45 min)
  - 23.3.7 Application : isolation et filtrage réseau (45 min)
  - 23.3.8 Application : garde-fous et approbation (30 min)
  - 23.3.9 Approfondissement : rejouer les attaques et mesurer (30 min)
  - 23.3.10 Incident : Un secret apparaît dans une réponse de l'agent (30 min)
- **23.4 Vérification**
  - 23.4.1 QCM (15 min)
  - 23.4.2 Questions ouvertes (15 min)
  - 23.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une injection réelle documentée
- **Documents** : [cours](docs/chapters/23/cours.md), [slides](docs/chapters/23/slides.md), [atelier](examples/23/enonce.md), [solution](examples/23/solution/README.md), [vérification](docs/chapters/23/verification.md), [démonstration](docs/chapters/23/demo.md)

<a id="chapitre-24"></a>

#### Chapitre 24. Gouvernance, conformité et gestion des risques

Expert · 8 h (cours 2, démonstration 0, pratique 3, personnel 2, vérification 1) · Chapitres requis : [23](#chapitre-23)

Prérequis : Chapitre 23.

- **24.1 Cours**
  - 24.1.1 AI Act et RGPD : obligations, calendrier et rôles (45 min)
  - 24.1.2 NIST AI RMF, ISO/IEC 42001 et ISO/IEC 27001 (45 min)
  - 24.1.3 Registre, analyse d'impact et documentation (30 min)
- **24.2 Démonstrations**
- **24.3 Pratique**
  - 24.3.1 Mini-lab : Classer six systèmes par niveau de risque (30 min)
  - 24.3.2 Mini-lab : Rédiger une fiche de modèle (30 min)
  - 24.3.3 Mini-lab : Traiter une demande d'effacement (30 min)
  - 24.3.4 Découverte : inventaire et rôles de la plateforme (30 min)
  - 24.3.5 Application et approfondissement : dossier de risques et plan d'action (30 min)
  - 24.3.6 Incident : Un dossier de conformité fictif contient cinq écarts (30 min)
- **24.4 Vérification**
  - 24.4.1 QCM (15 min)
  - 24.4.2 Questions ouvertes (15 min)
  - 24.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une décision publique d'une autorité de contrôle
- **Documents** : [cours](docs/chapters/24/cours.md), [slides](docs/chapters/24/slides.md), [atelier](examples/24/enonce.md), [solution](examples/24/solution/README.md), [vérification](docs/chapters/24/verification.md), [démonstration](docs/chapters/24/demo.md)

<a id="chapitre-25"></a>

#### Chapitre 25. Déploiement, CI/CD, Kubernetes et GPU

Expert · 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1) · Chapitres requis : [03](#chapitre-03), [05](#chapitre-05), [22](#chapitre-22), [23](#chapitre-23)

Prérequis : Chapitres 03, 05, 22 et 23.

- **25.1 Cours**
  - 25.1.1 De Compose à Kubernetes : objets et réconciliation (45 min)
  - 25.1.2 Helm, GitOps et infrastructure as code (45 min)
  - 25.1.3 Ordonnancer des GPU et servir des modèles (45 min)
  - 25.1.4 Haute disponibilité, sauvegarde et déploiement progressif (45 min)
- **25.2 Démonstrations**
  - 25.2.1 Un pod malade est remplacé (45 min)
  - 25.2.2 Une modification manuelle annulée par GitOps (45 min)
  - 25.2.3 Une restauration complète chronométrée (30 min)
- **25.3 Pratique**
  - 25.3.1 Mini-lab : Écrire sondes et limites de ressources (30 min)
  - 25.3.2 Mini-lab : Empaqueter un service avec Helm (30 min)
  - 25.3.3 Mini-lab : Restreindre les échanges entre pods (30 min)
  - 25.3.4 Découverte : cluster K3s et premier service (45 min)
  - 25.3.5 Application : déployer la plateforme avec Helm (45 min)
  - 25.3.6 Application : passer à Argo CD (45 min)
  - 25.3.7 Application : identités, secrets et réseau (45 min)
  - 25.3.8 Application : version progressive et retour arrière (30 min)
  - 25.3.9 Approfondissement : sinistre simulé et restauration (30 min)
  - 25.3.10 Incident : Un pod reste en attente faute de ressources (30 min)
- **25.4 Vérification**
  - 25.4.1 QCM (15 min)
  - 25.4.2 Questions ouvertes (15 min)
  - 25.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une panne Kubernetes documentée
- **Documents** : [cours](docs/chapters/25/cours.md), [slides](docs/chapters/25/slides.md), [atelier](examples/25/enonce.md), [solution](examples/25/solution/README.md), [vérification](docs/chapters/25/verification.md), [démonstration](docs/chapters/25/demo.md)

<a id="partie-7"></a>

### Partie VII. Cycles opérationnels de l'IA

<a id="chapitre-26"></a>

#### Chapitre 26. MLOps : du jeu de données au réentraînement

Expert · 16 h (cours 3, démonstration 2, pratique 7, personnel 3, vérification 1) · Chapitres requis : [03](#chapitre-03), [10](#chapitre-10), [21](#chapitre-21)

Prérequis : Bases d'apprentissage automatique, chapitre 03.

- **26.1 Cours**
  - 26.1.1 Le cycle MLOps et ses boucles de retour (45 min)
  - 26.1.2 Données versionnées, variables et fuite d'information (45 min)
  - 26.1.3 Entraîner, régler, valider et enregistrer (45 min)
  - 26.1.4 Servir, surveiller la dérive et réentraîner (45 min)
- **26.2 Démonstrations**
  - 26.2.1 Une expérience retrouvée et rejouée à l'identique (45 min)
  - 26.2.2 Promotion d'un modèle entre trois environnements (45 min)
  - 26.2.3 Une dérive apparaît sur le tableau de bord (30 min)
- **26.3 Pratique**
  - 26.3.1 Mini-lab : Versionner un jeu de données (30 min)
  - 26.3.2 Mini-lab : Comparer deux expériences (30 min)
  - 26.3.3 Mini-lab : Détecter une fuite de données (30 min)
  - 26.3.4 Découverte : données de disques et modèle de base (45 min)
  - 26.3.5 Application : pipeline versionné (45 min)
  - 26.3.6 Application : réglage et validation temporelle (45 min)
  - 26.3.7 Application : registre, alias et promotion (45 min)
  - 26.3.8 Application : service et contrat d'entrée (45 min)
  - 26.3.9 Application : dérive injectée et alerte (45 min)
  - 26.3.10 Approfondissement : réentraînement automatique sous contrôle (30 min)
  - 26.3.11 Incident : Excellent en validation, mauvais en production (30 min)
- **26.4 Vérification**
  - 26.4.1 QCM (15 min)
  - 26.4.2 Questions ouvertes (15 min)
  - 26.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un modèle dégradé par un changement du monde réel
- **Documents** : [cours](docs/chapters/26/cours.md), [slides](docs/chapters/26/slides.md), [atelier](examples/26/enonce.md), [solution](examples/26/solution/README.md), [vérification](docs/chapters/26/verification.md), [démonstration](docs/chapters/26/demo.md)

<a id="chapitre-27"></a>

#### Chapitre 27. Fine-tuning et adaptation des modèles

Expert · 14 h (cours 3, démonstration 1, pratique 6, personnel 3, vérification 1) · Chapitres requis : [04](#chapitre-04), [21](#chapitre-21), [26](#chapitre-26)

Prérequis : Chapitres 04 et 21, PyTorch.

- **27.1 Cours**
  - 27.1.1 Prompt, RAG ou fine-tuning : décider avant d'entraîner (45 min)
  - 27.1.2 Préparer les données et le SFT (45 min)
  - 27.1.3 LoRA et QLoRA, calculés à la main (45 min)
  - 27.1.4 Préférences, renforcement, distillation et fusion (45 min)
- **27.2 Démonstrations**
  - 27.2.1 Un entraînement LoRA et ses courbes (30 min)
  - 27.2.2 Le même modèle avant et après (30 min)
- **27.3 Pratique**
  - 27.3.1 Mini-lab : Formater un jeu de conversations (30 min)
  - 27.3.2 Mini-lab : Calculer le gain de mémoire de LoRA (30 min)
  - 27.3.3 Mini-lab : Repérer un surapprentissage (30 min)
  - 27.3.4 Découverte : mesurer le modèle de départ (45 min)
  - 27.3.5 Application : construire et contrôler les données (45 min)
  - 27.3.6 Application : entraîner avec LoRA (45 min)
  - 27.3.7 Application : comparer à un bon prompt (45 min)
  - 27.3.8 Application : comparer à un RAG (30 min)
  - 27.3.9 Approfondissement : optimiser les préférences avec DPO (30 min)
  - 27.3.10 Incident : Le modèle adapté a perdu ses compétences générales (30 min)
- **27.4 Vérification**
  - 27.4.1 QCM (15 min)
  - 27.4.2 Questions ouvertes (15 min)
  - 27.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une adaptation dont le bilan coût et gain est publié
- **Documents** : [cours](docs/chapters/27/cours.md), [slides](docs/chapters/27/slides.md), [atelier](examples/27/enonce.md), [solution](examples/27/solution/README.md), [vérification](docs/chapters/27/verification.md), [démonstration](docs/chapters/27/demo.md)

<a id="chapitre-28"></a>

#### Chapitre 28. LLMOps : exploiter une application LLM

Expert · 15 h (cours 2, démonstration 2, pratique 7, personnel 3, vérification 1) · Chapitres requis : [09](#chapitre-09), [12](#chapitre-12), [21](#chapitre-21), [22](#chapitre-22), [25](#chapitre-25)

Prérequis : Parties II, III et VI.

- **28.1 Cours**
  - 28.1.1 Le cycle LLMOps et ses artefacts versionnés (45 min)
  - 28.1.2 Ce qui change par rapport au MLOps (45 min)
  - 28.1.3 Garde-fous, supervision et boucle d'amélioration (30 min)
- **28.2 Démonstrations**
  - 28.2.1 Un prompt suit le chemin complet jusqu'à la production (45 min)
  - 28.2.2 Le fournisseur change de modèle : détection (45 min)
  - 28.2.3 Du retour utilisateur au nouveau cas de test (30 min)
- **28.3 Pratique**
  - 28.3.1 Mini-lab : Versionner prompt, modèle, index et jeu d'évaluation (30 min)
  - 28.3.2 Mini-lab : Placer un garde-fou et mesurer son coût (30 min)
  - 28.3.3 Mini-lab : Rejouer une réponse passée (30 min)
  - 28.3.4 Découverte : cartographier l'application et ses versions (45 min)
  - 28.3.5 Application : barrière d'évaluation (45 min)
  - 28.3.6 Application : garde-fous d'entrée et de sortie (45 min)
  - 28.3.7 Application : déploiement canari (45 min)
  - 28.3.8 Application : supervision de la qualité et du coût (45 min)
  - 28.3.9 Application : dégradation provoquée et retour arrière (45 min)
  - 28.3.10 Approfondissement : boucle d'amélioration à partir des retours (30 min)
  - 28.3.11 Incident : La qualité baisse un lundi matin sans déploiement (30 min)
- **28.4 Vérification**
  - 28.4.1 QCM (15 min)
  - 28.4.2 Questions ouvertes (15 min)
  - 28.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : L'exploitation d'une application LLM à grande échelle
- **Documents** : [cours](docs/chapters/28/cours.md), [slides](docs/chapters/28/slides.md), [atelier](examples/28/enonce.md), [solution](examples/28/solution/README.md), [vérification](docs/chapters/28/verification.md), [démonstration](docs/chapters/28/demo.md)

<a id="chapitre-29"></a>

#### Chapitre 29. AgentOps : exploiter des agents autonomes

Expert · 13 h (cours 2, démonstration 1, pratique 6, personnel 3, vérification 1) · Chapitres requis : [13](#chapitre-13), [18](#chapitre-18), [20](#chapitre-20), [28](#chapitre-28)

Prérequis : Chapitres 13, 18, 20 et 28.

- **29.1 Cours**
  - 29.1.1 Le cycle AgentOps et les niveaux d'autonomie (45 min)
  - 29.1.2 Trajectoires, simulation et mesures (45 min)
  - 29.1.3 Arrêt d'urgence, annulation, identité et budget (30 min)
- **29.2 Démonstrations**
  - 29.2.1 Une trajectoire rejouée pas à pas (30 min)
  - 29.2.2 L'arrêt d'urgence en action (30 min)
- **29.3 Pratique**
  - 29.3.1 Mini-lab : Noter une trajectoire (30 min)
  - 29.3.2 Mini-lab : Simuler un outil défaillant (30 min)
  - 29.3.3 Mini-lab : Annuler une action déjà faite (30 min)
  - 29.3.4 Découverte : évaluer l'agent en simulation (45 min)
  - 29.3.5 Application : provoquer une boucle infinie et la stopper (45 min)
  - 29.3.6 Application : provoquer un appel dangereux et le bloquer (45 min)
  - 29.3.7 Application : supervision et alertes (45 min)
  - 29.3.8 Application : déployer avec retour arrière (30 min)
  - 29.3.9 Approfondissement : dossier de passage au niveau d'autonomie suivant (30 min)
  - 29.3.10 Incident : L'agent réussit sa tâche mais arrête un service voisin (30 min)
- **29.4 Vérification**
  - 29.4.1 QCM (15 min)
  - 29.4.2 Questions ouvertes (15 min)
  - 29.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un agent autonome et un incident public
- **Documents** : [cours](docs/chapters/29/cours.md), [slides](docs/chapters/29/slides.md), [atelier](examples/29/enonce.md), [solution](examples/29/solution/README.md), [vérification](docs/chapters/29/verification.md), [démonstration](docs/chapters/29/demo.md)

<a id="chapitre-30"></a>

#### Chapitre 30. AIOps : l'IA au service de l'exploitation

Expert · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [22](#chapitre-22), [26](#chapitre-26), [29](#chapitre-29)

Prérequis : Chapitres 22, 26 et 29.

- **30.1 Cours**
  - 30.1.1 De la télémétrie à l'action : le cycle AIOps (45 min)
  - 30.1.2 Détection d'anomalies et corrélation (45 min)
  - 30.1.3 Cause racine, runbooks et comparaison des cinq cycles (30 min)
- **30.2 Démonstrations**
  - 30.2.1 Mille alertes réduites à un incident (30 min)
  - 30.2.2 Une hypothèse de cause et ses preuves (30 min)
- **30.3 Pratique**
  - 30.3.1 Mini-lab : Poser un seuil et compter les faux positifs (30 min)
  - 30.3.2 Mini-lab : Détecter une anomalie saisonnière (30 min)
  - 30.3.3 Mini-lab : Transformer une procédure en runbook exécutable (30 min)
  - 30.3.4 Découverte : explorer la télémétrie de l'incident (45 min)
  - 30.3.5 Application : détecter et corréler (45 min)
  - 30.3.6 Application : cause probable et action proposée à un humain (45 min)
  - 30.3.7 Approfondissement : le même incident vu par les cinq cycles (45 min)
  - 30.3.8 Incident : La détection réagit à la maintenance hebdomadaire (30 min)
- **30.4 Vérification**
  - 30.4.1 QCM (15 min)
  - 30.4.2 Questions ouvertes (15 min)
  - 30.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un retour d'expérience AIOps, promesses et résultats
- **Documents** : [cours](docs/chapters/30/cours.md), [slides](docs/chapters/30/slides.md), [atelier](examples/30/enonce.md), [solution](examples/30/solution/README.md), [vérification](docs/chapters/30/verification.md), [démonstration](docs/chapters/30/demo.md)

<a id="partie-8"></a>

### Partie VIII. Spécialisations (options)

<a id="chapitre-31"></a>

#### Chapitre 31. Agents de développement et pilotage de navigateur

Expert · 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1) · Chapitres requis : [13](#chapitre-13), [21](#chapitre-21), [23](#chapitre-23)

Prérequis : Chapitres 13, 21 et 23.

- **31.1 Cours**
  - 31.1.1 Agents de code : contexte, outils, boucle et évaluation (45 min)
  - 31.1.2 Pilotage de navigateur : DOM, vision et fragilité (45 min)
  - 31.1.3 Risques, droits et organisation du travail (30 min)
- **31.2 Démonstrations**
  - 31.2.1 Un agent corrige un défaut, trace commentée (30 min)
  - 31.2.2 Un agent remplit un formulaire de test (30 min)
- **31.3 Pratique**
  - 31.3.1 Mini-lab : Écrire des consignes de dépôt efficaces (30 min)
  - 31.3.2 Mini-lab : Automatiser un parcours avec Playwright (30 min)
  - 31.3.3 Mini-lab : Évaluer un correctif sans se fier à l'agent (30 min)
  - 31.3.4 Découverte : revue d'une modification simple (45 min)
  - 31.3.5 Application : détecter dix défauts connus (45 min)
  - 31.3.6 Approfondissement : réduire les fausses alertes (30 min)
  - 31.3.7 Incident : L'agent modifie les tests pour les faire réussir (30 min)
- **31.4 Vérification**
  - 31.4.1 QCM (15 min)
  - 31.4.2 Questions ouvertes (15 min)
  - 31.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Une mesure publiée de l'effet sur la productivité
- **Documents** : [cours](docs/chapters/31/cours.md), [slides](docs/chapters/31/slides.md), [atelier](examples/31/enonce.md), [solution](examples/31/solution/README.md), [vérification](docs/chapters/31/verification.md), [démonstration](docs/chapters/31/demo.md)

<a id="chapitre-32"></a>

#### Chapitre 32. IA multimodale : vision, audio, image, vidéo

Expert · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [06](#chapitre-06), [08](#chapitre-08)

Prérequis : Chapitres 06 et 08.

- **32.1 Cours**
  - 32.1.1 Vision, parole et modèles vision-langage (45 min)
  - 32.1.2 Génération d'images et de vidéos par diffusion (45 min)
  - 32.1.3 Agents vocaux, latence et contenus synthétiques (30 min)
- **32.2 Démonstrations**
  - 32.2.1 Une capture d'écran analysée par un modèle (30 min)
  - 32.2.2 Une chaîne vocale chronométrée (30 min)
- **32.3 Pratique**
  - 32.3.1 Mini-lab : Transcrire un enregistrement bruité (30 min)
  - 32.3.2 Mini-lab : Interroger un document image (30 min)
  - 32.3.3 Mini-lab : Construire un workflow d'image dans ComfyUI (30 min)
  - 32.3.4 Découverte : décrire une capture d'écran (45 min)
  - 32.3.5 Application : transcrire la question orale (45 min)
  - 32.3.6 Application : répondre à voix haute (45 min)
  - 32.3.7 Approfondissement : réduire la latence et gérer l'interruption (45 min)
  - 32.3.8 Incident : Le modèle lit un texte absent de l'image (30 min)
- **32.4 Vérification**
  - 32.4.1 QCM (15 min)
  - 32.4.2 Questions ouvertes (15 min)
  - 32.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Un assistant vocal en service réel
- **Documents** : [cours](docs/chapters/32/cours.md), [slides](docs/chapters/32/slides.md), [atelier](examples/32/enonce.md), [solution](examples/32/solution/README.md), [vérification](docs/chapters/32/verification.md), [démonstration](docs/chapters/32/demo.md)

<a id="partie-9"></a>

### Partie IX. Synthèse

<a id="chapitre-33"></a>

#### Chapitre 33. Projet d'ingénierie et soutenance

Expert · 36 h (cours 1, démonstration 0, pratique 16, personnel 16, vérification 3) · Chapitres requis : [25](#chapitre-25), [28](#chapitre-28), [29](#chapitre-29), [30](#chapitre-30)

Prérequis : Tronc commun complet.

- **33.1 Cours**
  - 33.1.1 Cahier des charges, rôles et grille de notation (30 min)
  - 33.1.2 Dossier d'architecture : décisions et preuves (30 min)
- **33.2 Démonstrations**
- **33.3 Pratique**
  - 33.3.1 Cadrage du besoin et des critères de réussite (45 min)
  - 33.3.2 Dossier d'architecture, première version (45 min)
  - 33.3.3 Analyse de menace (45 min)
  - 33.3.4 Analyse de coûts (45 min)
  - 33.3.5 Socle technique et pipeline (45 min)
  - 33.3.6 Chaîne de données (45 min)
  - 33.3.7 Recherche et RAG (45 min)
  - 33.3.8 Agent et outils (45 min)
  - 33.3.9 Serveur MCP (45 min)
  - 33.3.10 Interface et approbation (45 min)
  - 33.3.11 Revue intermédiaire avec le formateur (45 min)
  - 33.3.12 Workflow durable (45 min)
  - 33.3.13 Évaluation automatisée (45 min)
  - 33.3.14 Observabilité (45 min)
  - 33.3.15 Durcissement (45 min)
  - 33.3.16 Politiques et identités (45 min)
  - 33.3.17 Déploiement (30 min)
  - 33.3.18 Tests de charge (30 min)
  - 33.3.19 Correction des défauts (30 min)
  - 33.3.20 Documentation d'exploitation (30 min)
  - 33.3.21 Incident surprise (30 min)
  - 33.3.22 Retour d'expérience (30 min)
  - 33.3.23 Préparation de la démonstration (30 min)
  - 33.3.24 Répétition de la soutenance (30 min)
- **33.4 Vérification**
  - 33.4.1 Soutenance (45 min)
  - 33.4.2 Démonstration et incident (45 min)
  - 33.4.3 Questions du jury (45 min)
  - 33.4.4 Bilan et restitution (45 min)
- **Documents** : [cours](docs/chapters/33/cours.md), [slides](docs/chapters/33/slides.md), [atelier](examples/33/enonce.md), [solution](examples/33/solution/README.md), [vérification](docs/chapters/33/verification.md), [démonstration](docs/chapters/33/demo.md)

<a id="partie-10"></a>

### Partie X. Panorama du marché

<a id="chapitre-34"></a>

#### Chapitre 34. Acteurs, plateformes et agents IA du marché

Ingénierie · 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1) · Chapitres requis : [01](#chapitre-01), [02](#chapitre-02)

Prérequis : Appel d'une API HTTP, lecture de JSON.

- **34.1 Cours**
  - 34.1.1 Quatre couches : fournisseur, plateforme, agent, infrastructure (45 min)
  - 34.1.2 Le paysage par usage : code, recherche, entreprise, voix, automatisation (45 min)
  - 34.1.3 Choisir, surveiller et pouvoir partir (30 min)
- **34.2 Démonstrations**
  - 34.2.1 Un même agent, deux fournisseurs, une seule boucle (30 min)
  - 34.2.2 Relever l'état de dépôts réels et lire les surprises (30 min)
- **34.3 Pratique**
  - 34.3.1 Mini-lab : Classer des produits dans la bonne couche (30 min)
  - 34.3.2 Mini-lab : Traduire un appel d'outil entre deux formats d'API (30 min)
  - 34.3.3 Mini-lab : Interpréter la réponse d'une forge : vivant, archivé ou inconnu (30 min)
  - 34.3.4 Découverte : lire et critiquer le catalogue (45 min)
  - 34.3.5 Application : filtrer et noter selon un besoin (45 min)
  - 34.3.6 Application : surveiller l'état des projets (45 min)
  - 34.3.7 Approfondissement : sensibilité du choix et plan de sortie (45 min)
  - 34.3.8 Incident : Le modèle a été retiré pendant la nuit (30 min)
- **34.4 Vérification**
  - 34.4.1 QCM (15 min)
  - 34.4.2 Questions ouvertes (15 min)
  - 34.4.3 Code, diagnostic et conception (30 min)
- **Étude de cas** : Gemini CLI remplacé par Antigravity CLI : trente jours pour migrer
- **Documents** : [cours](docs/chapters/34/cours.md), [slides](docs/chapters/34/slides.md), [atelier](examples/34/enonce.md), [solution](examples/34/solution/README.md), [vérification](docs/chapters/34/verification.md), [démonstration](docs/chapters/34/demo.md)

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `docs/chapters/NN` | cours, slides, vérification, diagrammes, glossaire |
| `examples/NN` | exemples, mini-labs, workflows, incident, atelier et solutions |
| `fil-rouge` | plateforme construite de chapitre en chapitre |
| `docs/syllabus`, `docs/inventaire` | programme et technologies |
| `outils`, `scripts`, `docker`, `templates` | faux serveur LLM, génération, images, gabarits |
| `output` | PDF générés ; seul le cours complet, [cursus-complet.pdf](output/cursus-complet.pdf), est versionné |

## Documents de référence

- [Programme](docs/syllabus/programme.md)
- [Planning](docs/syllabus/planning.md)
- [Compétences](docs/syllabus/competences.md)
- [Couverture des technologies](docs/syllabus/couverture.md)
- [Avancement](SUIVI.md)
- [Cahier des charges](PROMPT.md)
