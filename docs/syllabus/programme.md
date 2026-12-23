<!-- Fichier généré par scripts/generer_syllabus.py : ne pas modifier à la main. -->

34 chapitres, **447 h**, dont **349 h encadrées** et 98 h de travail personnel. La pratique (démonstrations et TP) représente 234 h, soit 67 % des heures encadrées.

# Partie I. Fondations (59 h)

## Chapitre 01. Environnement de travail et installation des dépendances

**Niveau** : Fondamental. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : aucun. **Prérequis** : Terminal Linux, Git, un langage de programmation.

- Carte de l'écosystème : à quelle question répond chaque famille d'outils
- Linux, processus, réseau et conteneurs : ce qu'il faut maîtriser
- Dépendances figées, secrets et reproductibilité

**Étude de cas** : Un incident dû à une dépendance non figée

## Chapitre 02. Architecture logicielle, API et concurrence

**Niveau** : Fondamental. **Durée** : 13 h (cours 3, démonstration 1, pratique 5, personnel 3, vérification 1). **Chapitres requis** : 01. **Prérequis** : Chapitre 01, bases de HTTP.

- Architecture hexagonale et frontières du domaine
- REST, GraphQL, gRPC, SSE, WebSocket et JSON-RPC : choisir selon l'échange
- Concurrence : threads, boucle d'événements, annulation et délais
- Résilience, cohérence des données et sécurité des échanges

**Étude de cas** : Une panne en cascade documentée publiquement

## Chapitre 03. DevOps et panorama des cinq cycles Ops

**Niveau** : Fondamental. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 01, 02. **Prérequis** : Git, Docker, tests unitaires.

- DevOps : du commit à la production, puis retour
- SLO, budget d'erreur, infrastructure as code et GitOps
- DevOps, MLOps, LLMOps, AgentOps et AIOps : panorama et empilement

**Étude de cas** : Le parcours DevOps d'une organisation et ses mesures

## Chapitre 04. Évolution et fonctionnement interne des LLM

**Niveau** : Fondamental. **Durée** : 13 h (cours 3, démonstration 1, pratique 5, personnel 3, vérification 1). **Chapitres requis** : 01. **Prérequis** : Algèbre linéaire, probabilités, Python.

- Des vecteurs de mots au Transformer : l'arbre d'évolution, prolongé jusqu'à aujourd'hui
- Tokenisation, embeddings et positions
- L'attention calculée à la main, puis le bloc Transformer
- Entraînement, alignement, génération et hallucinations

**Étude de cas** : Un benchmark dont les résultats étaient contaminés

## Chapitre 05. Inférence locale, quantification et serving

**Niveau** : Ingénierie. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 01, 04. **Prérequis** : Chapitre 04, notions de GPU.

- Anatomie d'une inférence : prefill, decode et KV cache
- Quantification : ce qu'on gagne et ce qu'on perd
- Batching continu et choix d'un moteur

**Étude de cas** : Le dimensionnement d'un service d'inférence en entreprise

# Partie II. Applications LLM (43 h)

## Chapitre 06. API de modèles, streaming et sorties structurées

**Niveau** : Ingénierie. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 02, 04. **Prérequis** : HTTP, SSE, JSON.

- Anatomie d'une requête et d'une réponse, jeton par jeton
- Sorties structurées et génération contrainte
- Erreurs, quotas et différences entre fournisseurs

**Étude de cas** : L'intégration d'une API de modèle dans un produit existant

## Chapitre 07. Prompt engineering et context engineering

**Niveau** : Ingénierie. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 06. **Prérequis** : Chapitre 06.

- Du prompt au contexte : instructions, exemples, données et outils
- Techniques éprouvées, limites et idées reçues
- Versionner, tester et optimiser automatiquement

**Étude de cas** : La gestion de prompts dans un produit en production

## Chapitre 08. Tool calling et exécution d'outils

**Niveau** : Ingénierie. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 06, 07. **Prérequis** : Chapitres 06 et 07.

- Le contrat d'outil et la boucle d'appel
- Validation, erreurs utiles au modèle et idempotence
- Isolation, droits et validation humaine

**Étude de cas** : Un outil trop permissif et ses conséquences

## Chapitre 09. Gateway LLM, routage et FinOps

**Niveau** : Ingénierie. **Durée** : 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1). **Chapitres requis** : 06. **Prérequis** : Chapitre 06, notions de coût.

- Pourquoi une gateway : routage, repli, cache et quotas
- Coût par requête, coût d'un GPU et énergie
- Router vers le bon modèle sans dégrader la qualité

**Étude de cas** : Une optimisation de coût publiée avec ses chiffres

# Partie III. Données et connaissances (39 h)

## Chapitre 10. Pipelines de données et ingestion documentaire

**Niveau** : Ingénierie. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 02. **Prérequis** : Python, SQL.

- Lots, flux, courtiers et capture de changements
- Extraire texte, tableaux et images : parsing et OCR
- Découpage, métadonnées, déduplication, qualité et lignage

**Étude de cas** : Une chaîne documentaire à grande échelle

## Chapitre 11. Embeddings, recherche vectorielle et reranking

**Niveau** : Ingénierie. **Durée** : 13 h (cours 3, démonstration 1, pratique 5, personnel 3, vérification 1). **Chapitres requis** : 04, 10. **Prérequis** : Chapitre 10, algèbre linéaire.

- Représenter le sens : embeddings et similarités
- BM25 et recherche creuse, calculés à la main
- Index approchés : HNSW, IVF et leurs réglages
- Fusion, interaction tardive et reranking

**Étude de cas** : Le passage à la recherche hybride d'un site public

## Chapitre 12. RAG, du naïf à l'agentique, et GraphRAG

**Niveau** : Ingénierie. **Durée** : 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 07, 10, 11. **Prérequis** : Chapitres 07, 10 et 11.

- Le RAG naïf et ses modes d'échec
- Améliorer la question et la récupération
- RAPTOR, GraphRAG et connaissances structurées
- CRAG, Self-RAG et RAG agentique

**Étude de cas** : Un assistant documentaire et ses leçons

# Partie IV. Agents (78 h)

## Chapitre 13. Architectures d'agents, codées sans framework

**Niveau** : Ingénierie. **Durée** : 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 08. **Prérequis** : Chapitre 08.

- Du script à l'agent : degrés d'autonomie
- ReAct, planification et réflexion
- L'agent comme machine à états
- Budgets, arrêts et reprises

**Étude de cas** : Un cas où un workflow fixe a battu l'agent

## Chapitre 14. Frameworks d'agents : comparaison et choix

**Niveau** : Ingénierie. **Durée** : 14 h (cours 2, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 13. **Prérequis** : Chapitre 13.

- Graphes d'états, agents typés et équipes de rôles
- Ce que le framework fait à votre place
- Critères de choix : contrôle, dépendances, tests et maintenance

**Étude de cas** : Une équipe qui a retiré son framework

## Chapitre 15. Mémoire, état et contexte des agents

**Niveau** : Ingénierie. **Durée** : 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1). **Chapitres requis** : 13, 14. **Prérequis** : Chapitre 13, SQL.

- État, contexte et mémoire : trois choses distinctes
- Mémoires épisodique, sémantique, procédurale et graphe temporel
- Écrire, rappeler, oublier et effacer

**Étude de cas** : Une mémoire d'agent en production

## Chapitre 16. MCP : serveurs, clients et autorisation

**Niveau** : Ingénierie. **Durée** : 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 02, 08. **Prérequis** : Chapitres 02 et 08.

- Pourquoi un protocole : le problème des intégrations multiples
- Messages, transports et cœur sans état de la révision 2026-07-28
- Outils, ressources, prompts et demandes en cours d'appel
- Autorisation, passerelle, registre et attaques propres à MCP

**Étude de cas** : Une faille publique touchant un serveur MCP

## Chapitre 17. Systèmes multi-agents et A2A

**Niveau** : Expert. **Durée** : 14 h (cours 3, démonstration 1, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 13, 16. **Prérequis** : Chapitres 13 et 16.

- Quand plusieurs agents valent mieux qu'un, et quand non
- Superviseur, handoff, débat, essaim et tableau noir
- A2A : découverte, tâches et messages
- Coûts, conflits et modes de défaillance

**Étude de cas** : Un système multi-agents et son coût réel

## Chapitre 18. Interfaces agentiques et validation humaine

**Niveau** : Ingénierie. **Durée** : 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1). **Chapitres requis** : 06, 13. **Prérequis** : HTML et JavaScript de base.

- Montrer ce que fait l'agent : états, étapes et incertitude
- AG-UI et choix d'une interface
- Validation humaine : quoi, quand, par qui

**Étude de cas** : La lassitude d'approbation et ses effets

# Partie V. Moteurs de workflow (31 h)

## Chapitre 19. Workflows No-Code et Low-Code

**Niveau** : Ingénierie. **Durée** : 16 h (cours 2, démonstration 2, pratique 8, personnel 3, vérification 1). **Chapitres requis** : 08, 12. **Prérequis** : Chapitres 08 et 12.

- Workflows visuels : déclencheurs, données, branches et erreurs
- Limites, versionnement et sécurité
- Architectures hybrides

**Étude de cas** : L'arrêt de Flowise en 2026 : que deviennent les workflows ?

## Chapitre 20. Exécution durable et orchestration distribuée

**Niveau** : Expert. **Durée** : 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 02, 13. **Prérequis** : Chapitre 02.

- DAG, machines à états et BPMN
- Exécution durable : journal, rejeu et déterminisme
- Saga, compensation et idempotence
- Choisir : Temporal et ses alternatives

**Étude de cas** : Une migration vers l'exécution durable

# Partie VI. Qualité, sécurité et mise en production (60 h)

## Chapitre 21. Évaluation et tests des systèmes IA

**Niveau** : Expert. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 07, 12, 13. **Prérequis** : Statistiques de base.

- Tester un système non déterministe
- Jeux d'évaluation, métriques et LLM-juge
- Significativité, coût et non-régression

**Étude de cas** : Une évaluation qui a changé une décision

## Chapitre 22. Observabilité des LLM et des agents

**Niveau** : Expert. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 03, 13. **Prérequis** : Chapitre 03.

- Traces, métriques et journaux d'une application LLM
- Conventions OpenTelemetry pour la GenAI et leur stabilité
- Alertes, coûts et données sensibles

**Étude de cas** : Une enquête publiée après incident

## Chapitre 23. Sécurité des applications agentiques

**Niveau** : Expert. **Durée** : 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 08, 12, 16. **Prérequis** : Chapitres 08, 12 et 16.

- Modèle de menace d'une application agentique
- Injections, exfiltration et empoisonnement
- Isolation, identités, politiques et secrets
- Tester la sécurité et répondre à un incident

**Étude de cas** : Une injection réelle documentée

## Chapitre 24. Gouvernance, conformité et gestion des risques

**Niveau** : Expert. **Durée** : 8 h (cours 2, démonstration 0, pratique 3, personnel 2, vérification 1). **Chapitres requis** : 23. **Prérequis** : Chapitre 23.

- AI Act et RGPD : obligations, calendrier et rôles
- NIST AI RMF, ISO/IEC 42001 et ISO/IEC 27001
- Registre, analyse d'impact et documentation

**Étude de cas** : Une décision publique d'une autorité de contrôle

## Chapitre 25. Déploiement, CI/CD, Kubernetes et GPU

**Niveau** : Expert. **Durée** : 15 h (cours 3, démonstration 2, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 03, 05, 22, 23. **Prérequis** : Chapitres 03, 05, 22 et 23.

- De Compose à Kubernetes : objets et réconciliation
- Helm, GitOps et infrastructure as code
- Ordonnancer des GPU et servir des modèles
- Haute disponibilité, sauvegarde et déploiement progressif

**Étude de cas** : Une panne Kubernetes documentée

# Partie VII. Cycles opérationnels de l'IA (69 h)

## Chapitre 26. MLOps : du jeu de données au réentraînement

**Niveau** : Expert. **Durée** : 16 h (cours 3, démonstration 2, pratique 7, personnel 3, vérification 1). **Chapitres requis** : 03, 10, 21. **Prérequis** : Bases d'apprentissage automatique, chapitre 03.

- Le cycle MLOps et ses boucles de retour
- Données versionnées, variables et fuite d'information
- Entraîner, régler, valider et enregistrer
- Servir, surveiller la dérive et réentraîner

**Étude de cas** : Un modèle dégradé par un changement du monde réel

## Chapitre 27. Fine-tuning et adaptation des modèles

**Niveau** : Expert. **Durée** : 14 h (cours 3, démonstration 1, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 04, 21, 26. **Prérequis** : Chapitres 04 et 21, PyTorch.

- Prompt, RAG ou fine-tuning : décider avant d'entraîner
- Préparer les données et le SFT
- LoRA et QLoRA, calculés à la main
- Préférences, renforcement, distillation et fusion

**Étude de cas** : Une adaptation dont le bilan coût et gain est publié

## Chapitre 28. LLMOps : exploiter une application LLM

**Niveau** : Expert. **Durée** : 15 h (cours 2, démonstration 2, pratique 7, personnel 3, vérification 1). **Chapitres requis** : 09, 12, 21, 22, 25. **Prérequis** : Parties II, III et VI.

- Le cycle LLMOps et ses artefacts versionnés
- Ce qui change par rapport au MLOps
- Garde-fous, supervision et boucle d'amélioration

**Étude de cas** : L'exploitation d'une application LLM à grande échelle

## Chapitre 29. AgentOps : exploiter des agents autonomes

**Niveau** : Expert. **Durée** : 13 h (cours 2, démonstration 1, pratique 6, personnel 3, vérification 1). **Chapitres requis** : 13, 18, 20, 28. **Prérequis** : Chapitres 13, 18, 20 et 28.

- Le cycle AgentOps et les niveaux d'autonomie
- Trajectoires, simulation et mesures
- Arrêt d'urgence, annulation, identité et budget

**Étude de cas** : Un agent autonome et un incident public

## Chapitre 30. AIOps : l'IA au service de l'exploitation

**Niveau** : Expert. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 22, 26, 29. **Prérequis** : Chapitres 22, 26 et 29.

- De la télémétrie à l'action : le cycle AIOps
- Détection d'anomalies et corrélation
- Cause racine, runbooks et comparaison des cinq cycles

**Étude de cas** : Un retour d'expérience AIOps, promesses et résultats

# Partie VIII. Spécialisations (options) (21 h)

## Chapitre 31. Agents de développement et pilotage de navigateur

**Niveau** : Expert. **Durée** : 10 h (cours 2, démonstration 1, pratique 4, personnel 2, vérification 1). **Chapitres requis** : 13, 21, 23. **Prérequis** : Chapitres 13, 21 et 23.

- Agents de code : contexte, outils, boucle et évaluation
- Pilotage de navigateur : DOM, vision et fragilité
- Risques, droits et organisation du travail

**Étude de cas** : Une mesure publiée de l'effet sur la productivité

## Chapitre 32. IA multimodale : vision, audio, image, vidéo

**Niveau** : Expert. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 06, 08. **Prérequis** : Chapitres 06 et 08.

- Vision, parole et modèles vision-langage
- Génération d'images et de vidéos par diffusion
- Agents vocaux, latence et contenus synthétiques

**Étude de cas** : Un assistant vocal en service réel

# Partie IX. Synthèse (36 h)

## Chapitre 33. Projet d'ingénierie et soutenance

**Niveau** : Expert. **Durée** : 36 h (cours 1, démonstration 0, pratique 16, personnel 16, vérification 3). **Chapitres requis** : 25, 28, 29, 30. **Prérequis** : Tronc commun complet.

- Cahier des charges, rôles et grille de notation
- Dossier d'architecture : décisions et preuves

# Partie X. Panorama du marché (11 h)

## Chapitre 34. Acteurs, plateformes et agents IA du marché

**Niveau** : Ingénierie. **Durée** : 11 h (cours 2, démonstration 1, pratique 5, personnel 2, vérification 1). **Chapitres requis** : 01, 02. **Prérequis** : Appel d'une API HTTP, lecture de JSON.

- Quatre couches : fournisseur, plateforme, agent, infrastructure
- Le paysage par usage : code, recherche, entreprise, voix, automatisation
- Choisir, surveiller et pouvoir partir

**Étude de cas** : Gemini CLI remplacé par Antigravity CLI : trente jours pour migrer
