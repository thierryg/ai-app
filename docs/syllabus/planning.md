<!-- Fichier généré par scripts/generer_syllabus.py : ne pas modifier à la main. -->

# Répartition sur deux semestres

Deux semestres de 14 semaines, soit environ 12,5 h encadrées par semaine. Un chapitre peut chevaucher deux semaines.

| Semestre | Semaine | Chapitres |
|---|---|----------------|
| 1 | 1 | 01, 02 |
| 1 | 2 | 02, 03 |
| 1 | 3 | 03, 04 |
| 1 | 4 | 04, 05, 06 |
| 1 | 5 | 06, 07 |
| 1 | 6 | 07, 08, 09 |
| 1 | 7 | 09, 10 |
| 1 | 8 | 10, 11 |
| 1 | 9 | 11, 12 |
| 1 | 10 | 12, 34, 13 |
| 1 | 11 | 13, 14 |
| 1 | 12 | 14, 15 |
| 1 | 13 | 15, 16 |
| 1 | 14 | 16, 17 |
| 2 | 15 | 17, 18, 19 |
| 2 | 16 | 19, 20 |
| 2 | 17 | 20, 21 |
| 2 | 18 | 21, 22 |
| 2 | 19 | 22, 23 |
| 2 | 20 | 23, 24, 25 |
| 2 | 21 | 25, 26 |
| 2 | 22 | 26, 27 |
| 2 | 23 | 27, 28 |
| 2 | 24 | 28, 29 |
| 2 | 25 | 29, 30 |
| 2 | 26 | 30, 31, 32 |
| 2 | 27 | 32, 33 |
| 2 | 28 | 33 |

# Parcours court

Si le volume disponible est inférieur, retirer dans cet ordre :

1. les options, chapitres 31 et 32 ;
2. les chapitres 27 (fine-tuning) et 30 (AIOps), dont l'essentiel est présenté aux chapitres 03 et 28 ;
3. les séquences « Approfondissement » des ateliers, proposées en travail personnel.

Le parcours passe alors de 349 h à **294 h encadrées**.

# Détail par chapitre

## Chapitre 01. Environnement de travail et installation des dépendances

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Carte de l'écosystème : à quelle question répond chaque famille d'outils | slides et cours |
| Cours | 45 min | Linux, processus, réseau et conteneurs : ce qu'il faut maîtriser | slides et cours |
| Cours | 30 min | Dépendances figées, secrets et reproductibilité | slides et cours |
| Démonstration | 30 min | Du clone au premier appel d'un modèle, en direct | script de démonstration |
| Démonstration | 30 min | Débogage pas à pas d'un même programme dans deux langages | script de démonstration |
| Mini-lab | 30 min | Construire et inspecter une image Docker | examples/01/mini-labs |
| Mini-lab | 30 min | Composer deux services et leur réseau | examples/01/mini-labs |
| Mini-lab | 30 min | Appeler un modèle avec curl et lire la réponse JSON | examples/01/mini-labs |
| Atelier | 45 min | Découverte : lancer le poste et compiler les sept programmes minimaux | examples/01/enonce.md |
| Atelier | 45 min | Application : écrire l'appel au modèle dans un premier langage | examples/01/enonce.md |
| Atelier | 45 min | Application : écrire l'outil de diagnostic et ses tests | examples/01/enonce.md |
| Atelier | 45 min | Approfondissement : porter l'appel dans un second langage et comparer | examples/01/enonce.md |
| Incident | 30 min | Un conteneur redémarre en boucle : port occupé et secret absent | examples/01/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 02. Architecture logicielle, API et concurrence

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Architecture hexagonale et frontières du domaine | slides et cours |
| Cours | 45 min | REST, GraphQL, gRPC, SSE, WebSocket et JSON-RPC : choisir selon l'échange | slides et cours |
| Cours | 45 min | Concurrence : threads, boucle d'événements, annulation et délais | slides et cours |
| Cours | 45 min | Résilience, cohérence des données et sécurité des échanges | slides et cours |
| Démonstration | 30 min | Une API qui diffuse un flux SSE, observée octet par octet | script de démonstration |
| Démonstration | 30 min | Le circuit breaker s'ouvre puis se referme | script de démonstration |
| Mini-lab | 30 min | Rendre une opération idempotente | examples/02/mini-labs |
| Mini-lab | 30 min | Lire un flux SSE sans bibliothèque | examples/02/mini-labs |
| Mini-lab | 30 min | Valider un jeton JWT et refuser les jetons falsifiés | examples/02/mini-labs |
| Atelier | 45 min | Découverte : appeler un service sain et mesurer sa latence | examples/02/enonce.md |
| Atelier | 45 min | Application : ajouter délai, reprise et attente exponentielle | examples/02/enonce.md |
| Atelier | 45 min | Application : ajouter circuit breaker et limitation de concurrence | examples/02/enonce.md |
| Atelier | 45 min | Approfondissement : comparer deux modèles de concurrence sous charge | examples/02/enonce.md |
| Incident | 30 min | Un service lent épuise les connexions de tous les autres | examples/02/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 10 h. Travail personnel : 3 h.

## Chapitre 03. DevOps et panorama des cinq cycles Ops

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | DevOps : du commit à la production, puis retour | slides et cours |
| Cours | 45 min | SLO, budget d'erreur, infrastructure as code et GitOps | slides et cours |
| Cours | 30 min | DevOps, MLOps, LLMOps, AgentOps et AIOps : panorama et empilement | slides et cours |
| Démonstration | 30 min | Un commit traverse le pipeline jusqu'au déploiement | script de démonstration |
| Démonstration | 30 min | Un test échoue, puis retour arrière en production simulée | script de démonstration |
| Mini-lab | 30 min | Écrire un premier pipeline de tests | examples/03/mini-labs |
| Mini-lab | 30 min | Construire et signer une image dans le pipeline | examples/03/mini-labs |
| Mini-lab | 30 min | Critiquer trois schémas Ops publiés en ligne | examples/03/mini-labs |
| Atelier | 45 min | Découverte : exécuter le pipeline fourni et lire chaque étape | examples/03/enonce.md |
| Atelier | 45 min | Application : ajouter tests d'intégration et analyse statique | examples/03/enonce.md |
| Atelier | 45 min | Application : publier et déployer automatiquement | examples/03/enonce.md |
| Atelier | 45 min | Approfondissement : déploiement progressif et retour arrière automatique | examples/03/enonce.md |
| Incident | 30 min | Le pipeline passe sur un poste et échoue sur le serveur | examples/03/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 04. Évolution et fonctionnement interne des LLM

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Des vecteurs de mots au Transformer : l'arbre d'évolution, prolongé jusqu'à aujourd'hui | slides et cours |
| Cours | 45 min | Tokenisation, embeddings et positions | slides et cours |
| Cours | 45 min | L'attention calculée à la main, puis le bloc Transformer | slides et cours |
| Cours | 45 min | Entraînement, alignement, génération et hallucinations | slides et cours |
| Démonstration | 30 min | Visualiser jetons et poids d'attention d'un petit modèle | script de démonstration |
| Démonstration | 30 min | Faire varier température, top-k et top-p | script de démonstration |
| Mini-lab | 30 min | Tokeniser le même texte dans trois langues | examples/04/mini-labs |
| Mini-lab | 30 min | Calculer une attention à trois jetons sur papier, puis vérifier | examples/04/mini-labs |
| Mini-lab | 30 min | Mesurer l'effet du KV cache | examples/04/mini-labs |
| Atelier | 45 min | Découverte : explorer un tokeniseur existant | examples/04/enonce.md |
| Atelier | 45 min | Application : coder BPE et l'entraîner sur un petit corpus | examples/04/enonce.md |
| Atelier | 45 min | Application : coder une tête d'attention masquée | examples/04/enonce.md |
| Atelier | 45 min | Approfondissement : assembler un mini-GPT et l'échantillonner | examples/04/enonce.md |
| Incident | 30 min | Un modèle répète la même phrase sans fin | examples/04/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 10 h. Travail personnel : 3 h.

## Chapitre 05. Inférence locale, quantification et serving

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Anatomie d'une inférence : prefill, decode et KV cache | slides et cours |
| Cours | 45 min | Quantification : ce qu'on gagne et ce qu'on perd | slides et cours |
| Cours | 30 min | Batching continu et choix d'un moteur | slides et cours |
| Démonstration | 30 min | Le même modèle sur CPU, sur GPU, puis réparti | script de démonstration |
| Démonstration | 30 min | Requêtes simultanées et saturation | script de démonstration |
| Mini-lab | 30 min | Estimer puis mesurer la VRAM | examples/05/mini-labs |
| Mini-lab | 30 min | Mesurer TTFT et débit | examples/05/mini-labs |
| Mini-lab | 30 min | Convertir et quantifier un modèle en GGUF | examples/05/mini-labs |
| Atelier | 45 min | Découverte : lancer deux moteurs avec le même modèle | examples/05/enonce.md |
| Atelier | 45 min | Application : écrire le banc de mesure | examples/05/enonce.md |
| Atelier | 45 min | Application : comparer trois quantifications, vitesse et qualité | examples/05/enonce.md |
| Atelier | 45 min | Approfondissement : tracer la courbe de charge et trouver le point de rupture | examples/05/enonce.md |
| Incident | 30 min | Mémoire GPU insuffisante quand le contexte grandit | examples/05/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 06. API de modèles, streaming et sorties structurées

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Anatomie d'une requête et d'une réponse, jeton par jeton | slides et cours |
| Cours | 45 min | Sorties structurées et génération contrainte | slides et cours |
| Cours | 30 min | Erreurs, quotas et différences entre fournisseurs | slides et cours |
| Démonstration | 30 min | Observer un flux sur le réseau | script de démonstration |
| Démonstration | 30 min | Un même appel vers un modèle local et un modèle distant | script de démonstration |
| Mini-lab | 30 min | Tenir une conversation à plusieurs tours | examples/06/mini-labs |
| Mini-lab | 30 min | Valider une sortie avec un schéma JSON | examples/06/mini-labs |
| Mini-lab | 30 min | Gérer un code 429 correctement | examples/06/mini-labs |
| Atelier | 45 min | Découverte : appel complet et affichage de la consommation | examples/06/enonce.md |
| Atelier | 45 min | Application : lire le flux et afficher au fil de l'eau | examples/06/enonce.md |
| Atelier | 45 min | Application : extraire des données structurées et les valider | examples/06/enonce.md |
| Atelier | 45 min | Approfondissement : annuler, reprendre et changer de fournisseur | examples/06/enonce.md |
| Incident | 30 min | Des accents corrompus et des fragments JSON coupés dans le flux | examples/06/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 07. Prompt engineering et context engineering

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Du prompt au contexte : instructions, exemples, données et outils | slides et cours |
| Cours | 45 min | Techniques éprouvées, limites et idées reçues | slides et cours |
| Cours | 30 min | Versionner, tester et optimiser automatiquement | slides et cours |
| Démonstration | 30 min | Améliorer un prompt en mesurant à chaque essai | script de démonstration |
| Démonstration | 30 min | Le même contenu placé au début, au milieu et à la fin | script de démonstration |
| Mini-lab | 30 min | Zero-shot contre few-shot | examples/07/mini-labs |
| Mini-lab | 30 min | Séparer instructions et données non fiables | examples/07/mini-labs |
| Mini-lab | 30 min | Compresser un contexte trop long | examples/07/mini-labs |
| Atelier | 45 min | Découverte : mesurer un prompt naïf sur 30 cas | examples/07/enonce.md |
| Atelier | 45 min | Application : corriger par familles d'erreurs | examples/07/enonce.md |
| Atelier | 45 min | Application : versionner et bloquer les régressions | examples/07/enonce.md |
| Atelier | 45 min | Approfondissement : optimisation automatique et contrôle du surapprentissage | examples/07/enonce.md |
| Incident | 30 min | Une modification anodine fait chuter la qualité | examples/07/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 08. Tool calling et exécution d'outils

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Le contrat d'outil et la boucle d'appel | slides et cours |
| Cours | 45 min | Validation, erreurs utiles au modèle et idempotence | slides et cours |
| Cours | 30 min | Isolation, droits et validation humaine | slides et cours |
| Démonstration | 30 min | Suivre un appel d'outil message par message | script de démonstration |
| Démonstration | 30 min | Un argument malveillant bloqué par la validation | script de démonstration |
| Mini-lab | 30 min | Décrire un outil et observer le choix du modèle | examples/08/mini-labs |
| Mini-lab | 30 min | Renvoyer une erreur que le modèle sait exploiter | examples/08/mini-labs |
| Mini-lab | 30 min | Exécuter un outil dans un conteneur sans réseau | examples/08/mini-labs |
| Atelier | 45 min | Découverte : un outil, un aller-retour | examples/08/enonce.md |
| Atelier | 45 min | Application : boucle complète avec limite de tours | examples/08/enonce.md |
| Atelier | 45 min | Application : outils système en lecture seule et validation | examples/08/enonce.md |
| Atelier | 45 min | Approfondissement : appels parallèles et délais | examples/08/enonce.md |
| Incident | 30 min | L'agent appelle le même outil sans s'arrêter | examples/08/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 09. Gateway LLM, routage et FinOps

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Pourquoi une gateway : routage, repli, cache et quotas | slides et cours |
| Cours | 45 min | Coût par requête, coût d'un GPU et énergie | slides et cours |
| Cours | 30 min | Router vers le bon modèle sans dégrader la qualité | slides et cours |
| Démonstration | 30 min | Un fournisseur tombe, le service continue | script de démonstration |
| Démonstration | 30 min | Le tableau des coûts par équipe | script de démonstration |
| Mini-lab | 30 min | Calculer le coût d'une conversation | examples/09/mini-labs |
| Mini-lab | 30 min | Mesurer le gain d'un cache | examples/09/mini-labs |
| Mini-lab | 30 min | Fixer un budget et observer son dépassement | examples/09/mini-labs |
| Atelier | 45 min | Découverte : placer la gateway devant deux modèles | examples/09/enonce.md |
| Atelier | 45 min | Application : repli, quotas et clés par équipe | examples/09/enonce.md |
| Atelier | 30 min | Approfondissement : routage par difficulté et calcul de rentabilité | examples/09/enonce.md |
| Incident | 30 min | La facture double sans hausse du trafic | examples/09/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 8 h. Travail personnel : 2 h.

## Chapitre 10. Pipelines de données et ingestion documentaire

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Lots, flux, courtiers et capture de changements | slides et cours |
| Cours | 45 min | Extraire texte, tableaux et images : parsing et OCR | slides et cours |
| Cours | 30 min | Découpage, métadonnées, déduplication, qualité et lignage | slides et cours |
| Démonstration | 30 min | Un PDF numérisé devient un document structuré | script de démonstration |
| Démonstration | 30 min | Le même corpus découpé de trois façons | script de démonstration |
| Mini-lab | 30 min | Extraire un tableau complexe | examples/10/mini-labs |
| Mini-lab | 30 min | Détecter les doublons et les quasi-doublons | examples/10/mini-labs |
| Mini-lab | 30 min | Rejouer un message sans créer de doublon | examples/10/mini-labs |
| Atelier | 45 min | Découverte : ingérer dix documents propres | examples/10/enonce.md |
| Atelier | 45 min | Application : traiter le corpus imparfait | examples/10/enonce.md |
| Atelier | 45 min | Application : contrôles de qualité et quarantaine | examples/10/enonce.md |
| Atelier | 45 min | Approfondissement : ingestion au fil de l'eau par messages | examples/10/enonce.md |
| Incident | 30 min | Des caractères illisibles apparaissent dans un tiers des fragments | examples/10/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 11. Embeddings, recherche vectorielle et reranking

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Représenter le sens : embeddings et similarités | slides et cours |
| Cours | 45 min | BM25 et recherche creuse, calculés à la main | slides et cours |
| Cours | 45 min | Index approchés : HNSW, IVF et leurs réglages | slides et cours |
| Cours | 45 min | Fusion, interaction tardive et reranking | slides et cours |
| Démonstration | 30 min | Naviguer dans un espace d'embeddings | script de démonstration |
| Démonstration | 30 min | Rappel et latence quand l'index change | script de démonstration |
| Mini-lab | 30 min | Calculer BM25 sur trois documents | examples/11/mini-labs |
| Mini-lab | 30 min | Comparer cosinus et produit scalaire | examples/11/mini-labs |
| Mini-lab | 30 min | Ajouter un reranker et mesurer son effet | examples/11/mini-labs |
| Atelier | 45 min | Découverte : recherche exacte par similarité | examples/11/enonce.md |
| Atelier | 45 min | Application : BM25 et fusion des classements | examples/11/enonce.md |
| Atelier | 45 min | Application : indexer dans Qdrant avec filtres | examples/11/enonce.md |
| Atelier | 45 min | Approfondissement : courbe rappel contre latence | examples/11/enonce.md |
| Incident | 30 min | Les recherches exactes de références produit ne trouvent rien | examples/11/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 10 h. Travail personnel : 3 h.

## Chapitre 12. RAG, du naïf à l'agentique, et GraphRAG

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Le RAG naïf et ses modes d'échec | slides et cours |
| Cours | 45 min | Améliorer la question et la récupération | slides et cours |
| Cours | 45 min | RAPTOR, GraphRAG et connaissances structurées | slides et cours |
| Cours | 45 min | CRAG, Self-RAG et RAG agentique | slides et cours |
| Démonstration | 45 min | Une question suivie de bout en bout | script de démonstration |
| Démonstration | 45 min | Une réponse fausse, disséquée étape par étape | script de démonstration |
| Démonstration | 30 min | Vecteurs contre graphe sur une question multi-documents | script de démonstration |
| Mini-lab | 30 min | Imposer des citations et les vérifier | examples/12/mini-labs |
| Mini-lab | 30 min | Réécrire et décomposer une question | examples/12/mini-labs |
| Mini-lab | 30 min | Récupérer l'enfant, transmettre le parent | examples/12/mini-labs |
| Atelier | 45 min | Découverte : RAG naïf et première mesure | examples/12/enonce.md |
| Atelier | 45 min | Application : étape 1, découpage et métadonnées | examples/12/enonce.md |
| Atelier | 45 min | Application : étape 2, recherche hybride | examples/12/enonce.md |
| Atelier | 45 min | Application : étape 3, reranking | examples/12/enonce.md |
| Atelier | 30 min | Application : étape 4, réécriture de requêtes | examples/12/enonce.md |
| Atelier | 30 min | Approfondissement : étape 5, contrôle correctif et agentique | examples/12/enonce.md |
| Incident | 30 min | Le système répond avec assurance hors de son corpus | examples/12/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 13. Architectures d'agents, codées sans framework

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Du script à l'agent : degrés d'autonomie | slides et cours |
| Cours | 45 min | ReAct, planification et réflexion | slides et cours |
| Cours | 45 min | L'agent comme machine à états | slides et cours |
| Cours | 45 min | Budgets, arrêts et reprises | slides et cours |
| Démonstration | 45 min | Un agent résout une tâche, trace commentée | script de démonstration |
| Démonstration | 45 min | La même tâche avec et sans planification | script de démonstration |
| Démonstration | 30 min | Un agent qui échoue, puis sa correction | script de démonstration |
| Mini-lab | 30 min | Écrire la boucle minimale | examples/13/mini-labs |
| Mini-lab | 30 min | Ajouter un budget de tours et de jetons | examples/13/mini-labs |
| Mini-lab | 30 min | Router vers le bon spécialiste | examples/13/mini-labs |
| Atelier | 45 min | Découverte : agent à un outil | examples/13/enonce.md |
| Atelier | 45 min | Application : boucle ReAct complète | examples/13/enonce.md |
| Atelier | 45 min | Application : états explicites et journal | examples/13/enonce.md |
| Atelier | 45 min | Application : planifier puis exécuter | examples/13/enonce.md |
| Atelier | 30 min | Application : critiquer et corriger | examples/13/enonce.md |
| Atelier | 30 min | Approfondissement : comparer les architectures sur dix tâches | examples/13/enonce.md |
| Incident | 30 min | L'agent annonce un succès alors que l'outil a échoué | examples/13/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 14. Frameworks d'agents : comparaison et choix

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Graphes d'états, agents typés et équipes de rôles | slides et cours |
| Cours | 45 min | Ce que le framework fait à votre place | slides et cours |
| Cours | 30 min | Critères de choix : contrôle, dépendances, tests et maintenance | slides et cours |
| Démonstration | 45 min | Le graphe LangGraph s'exécute nœud par nœud | script de démonstration |
| Démonstration | 45 min | Pydantic AI refuse une sortie invalide | script de démonstration |
| Démonstration | 30 min | Une équipe CrewAI et ses échanges réels | script de démonstration |
| Mini-lab | 30 min | Dessiner puis coder un graphe à trois nœuds | examples/14/mini-labs |
| Mini-lab | 30 min | Injecter une dépendance et tester sans modèle | examples/14/mini-labs |
| Mini-lab | 30 min | Intercepter les requêtes d'un framework | examples/14/mini-labs |
| Atelier | 45 min | Découverte : porter l'agent dans LangGraph | examples/14/enonce.md |
| Atelier | 45 min | Application : branches, cycles et reprise | examples/14/enonce.md |
| Atelier | 45 min | Application : même agent avec Pydantic AI | examples/14/enonce.md |
| Atelier | 45 min | Application : même agent avec CrewAI | examples/14/enonce.md |
| Atelier | 30 min | Application : tests communs et mesures | examples/14/enonce.md |
| Atelier | 30 min | Approfondissement : grille étendue à deux autres frameworks | examples/14/enonce.md |
| Incident | 30 min | Une mise à jour mineure du framework change le comportement | examples/14/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 11 h. Travail personnel : 3 h.

## Chapitre 15. Mémoire, état et contexte des agents

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | État, contexte et mémoire : trois choses distinctes | slides et cours |
| Cours | 45 min | Mémoires épisodique, sémantique, procédurale et graphe temporel | slides et cours |
| Cours | 30 min | Écrire, rappeler, oublier et effacer | slides et cours |
| Démonstration | 30 min | Un agent tué en plein travail reprend sa tâche | script de démonstration |
| Démonstration | 30 min | Deux faits contradictoires dans la mémoire | script de démonstration |
| Mini-lab | 30 min | Résumer un historique sans perdre l'essentiel | examples/15/mini-labs |
| Mini-lab | 30 min | Enregistrer et restaurer un point de reprise | examples/15/mini-labs |
| Mini-lab | 30 min | Effacer toutes les traces d'un utilisateur | examples/15/mini-labs |
| Atelier | 45 min | Découverte : persister une conversation | examples/15/enonce.md |
| Atelier | 45 min | Application : reprise exacte après arrêt brutal | examples/15/enonce.md |
| Atelier | 30 min | Approfondissement : rappel sélectif et oubli mesurés | examples/15/enonce.md |
| Incident | 30 min | L'agent mélange les souvenirs de deux utilisateurs | examples/15/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 8 h. Travail personnel : 2 h.

## Chapitre 16. MCP : serveurs, clients et autorisation

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Pourquoi un protocole : le problème des intégrations multiples | slides et cours |
| Cours | 45 min | Messages, transports et cœur sans état de la révision 2026-07-28 | slides et cours |
| Cours | 45 min | Outils, ressources, prompts et demandes en cours d'appel | slides et cours |
| Cours | 45 min | Autorisation, passerelle, registre et attaques propres à MCP | slides et cours |
| Démonstration | 45 min | Un échange MCP capturé sur le réseau | script de démonstration |
| Démonstration | 45 min | Le même serveur utilisé par deux hôtes différents | script de démonstration |
| Démonstration | 30 min | Une description d'outil piégée | script de démonstration |
| Mini-lab | 30 min | Écrire un message JSON-RPC à la main | examples/16/mini-labs |
| Mini-lab | 30 min | Exposer une ressource en lecture seule | examples/16/mini-labs |
| Mini-lab | 30 min | Exiger un jeton et vérifier ses droits | examples/16/mini-labs |
| Atelier | 45 min | Découverte : inspecter un serveur existant | examples/16/enonce.md |
| Atelier | 45 min | Application : serveur minimal en entrée et sortie standard | examples/16/enonce.md |
| Atelier | 45 min | Application : transport HTTP et en-têtes requis | examples/16/enonce.md |
| Atelier | 45 min | Application : client et négociation de version | examples/16/enonce.md |
| Atelier | 30 min | Application : autorisation et journal d'audit | examples/16/enonce.md |
| Atelier | 30 min | Approfondissement : passerelle devant plusieurs serveurs | examples/16/enonce.md |
| Incident | 30 min | Un client ancien échoue face à un serveur récent | examples/16/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 17. Systèmes multi-agents et A2A

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Quand plusieurs agents valent mieux qu'un, et quand non | slides et cours |
| Cours | 45 min | Superviseur, handoff, débat, essaim et tableau noir | slides et cours |
| Cours | 45 min | A2A : découverte, tâches et messages | slides et cours |
| Cours | 45 min | Coûts, conflits et modes de défaillance | slides et cours |
| Démonstration | 30 min | Un superviseur délègue et rassemble | script de démonstration |
| Démonstration | 30 min | Deux agents de langages différents dialoguent en A2A | script de démonstration |
| Mini-lab | 30 min | Écrire une Agent Card | examples/17/mini-labs |
| Mini-lab | 30 min | Transmettre un contexte minimal et suffisant | examples/17/mini-labs |
| Mini-lab | 30 min | Résoudre un désaccord entre deux agents | examples/17/mini-labs |
| Atelier | 45 min | Découverte : mesurer l'agent unique de référence | examples/17/enonce.md |
| Atelier | 45 min | Application : ajouter superviseur et spécialistes | examples/17/enonce.md |
| Atelier | 45 min | Application : exposer un agent en A2A | examples/17/enonce.md |
| Atelier | 45 min | Application : exécuter en parallèle et fusionner | examples/17/enonce.md |
| Atelier | 30 min | Application : gérer panne et annulation | examples/17/enonce.md |
| Atelier | 30 min | Approfondissement : comparer qualité, durée et coût | examples/17/enonce.md |
| Incident | 30 min | Deux agents se renvoient la même tâche | examples/17/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 11 h. Travail personnel : 3 h.

## Chapitre 18. Interfaces agentiques et validation humaine

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Montrer ce que fait l'agent : états, étapes et incertitude | slides et cours |
| Cours | 45 min | AG-UI et choix d'une interface | slides et cours |
| Cours | 30 min | Validation humaine : quoi, quand, par qui | slides et cours |
| Démonstration | 30 min | Une approbation suivie de l'interface à l'action | script de démonstration |
| Démonstration | 30 min | Une interface prête à l'emploi branchée sur la gateway | script de démonstration |
| Mini-lab | 30 min | Afficher un flux et l'annuler | examples/18/mini-labs |
| Mini-lab | 30 min | Présenter une action et ses conséquences | examples/18/mini-labs |
| Mini-lab | 30 min | Gérer l'expiration d'une demande | examples/18/mini-labs |
| Atelier | 45 min | Découverte : afficher la progression de l'agent | examples/18/enonce.md |
| Atelier | 45 min | Application : approuver, modifier ou refuser | examples/18/enonce.md |
| Atelier | 30 min | Approfondissement : reprise après déconnexion et piste d'audit | examples/18/enonce.md |
| Incident | 30 min | Une action approuvée deux fois s'exécute deux fois | examples/18/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 8 h. Travail personnel : 2 h.

## Chapitre 19. Workflows No-Code et Low-Code

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Workflows visuels : déclencheurs, données, branches et erreurs | slides et cours |
| Cours | 45 min | Limites, versionnement et sécurité | slides et cours |
| Cours | 30 min | Architectures hybrides | slides et cours |
| Démonstration | 45 min | Construire un workflow n8n en direct | script de démonstration |
| Démonstration | 45 min | Le même flux dans Node-RED, message par message | script de démonstration |
| Démonstration | 30 min | Versionner et déployer un workflow visuel | script de démonstration |
| Mini-lab | 30 min | Déclencher par webhook, horaire et fichier | examples/19/mini-labs |
| Mini-lab | 30 min | Traiter les erreurs et rejouer un élément | examples/19/mini-labs |
| Mini-lab | 30 min | Insérer une validation humaine | examples/19/mini-labs |
| Atelier | 45 min | Découverte : cas métier et version n8n | examples/19/enonce.md |
| Atelier | 45 min | Application : fiabiliser la version n8n | examples/19/enonce.md |
| Atelier | 45 min | Application : version Node-RED | examples/19/enonce.md |
| Atelier | 45 min | Application : version Activepieces | examples/19/enonce.md |
| Atelier | 45 min | Application : version Langflow | examples/19/enonce.md |
| Atelier | 45 min | Application : version Dify | examples/19/enonce.md |
| Atelier | 45 min | Application : version LangGraph | examples/19/enonce.md |
| Atelier | 45 min | Approfondissement : comparaison chiffrée sur les onze critères | examples/19/enonce.md |
| Incident | 30 min | Un webhook reçu deux fois crée deux dossiers | examples/19/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 13 h. Travail personnel : 3 h.

## Chapitre 20. Exécution durable et orchestration distribuée

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | DAG, machines à états et BPMN | slides et cours |
| Cours | 45 min | Exécution durable : journal, rejeu et déterminisme | slides et cours |
| Cours | 45 min | Saga, compensation et idempotence | slides et cours |
| Cours | 45 min | Choisir : Temporal et ses alternatives | slides et cours |
| Démonstration | 45 min | On tue le processus, le workflow continue | script de démonstration |
| Démonstration | 45 min | Une compensation en trois étapes | script de démonstration |
| Démonstration | 30 min | Un workflow qui attend un humain trois jours | script de démonstration |
| Mini-lab | 30 min | Coder une machine à états persistante | examples/20/mini-labs |
| Mini-lab | 30 min | Régler les reprises d'une activité | examples/20/mini-labs |
| Mini-lab | 30 min | Provoquer puis corriger un non-déterminisme | examples/20/mini-labs |
| Atelier | 45 min | Découverte : premier workflow Temporal | examples/20/enonce.md |
| Atelier | 45 min | Application : activités, délais et reprises | examples/20/enonce.md |
| Atelier | 45 min | Application : saga avec compensation | examples/20/enonce.md |
| Atelier | 45 min | Application : agent IA dans une activité durable | examples/20/enonce.md |
| Atelier | 30 min | Application : attente d'approbation humaine | examples/20/enonce.md |
| Atelier | 30 min | Approfondissement : versionner un workflow en cours | examples/20/enonce.md |
| Incident | 30 min | Un paiement simulé est exécuté deux fois | examples/20/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 21. Évaluation et tests des systèmes IA

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Tester un système non déterministe | slides et cours |
| Cours | 45 min | Jeux d'évaluation, métriques et LLM-juge | slides et cours |
| Cours | 30 min | Significativité, coût et non-régression | slides et cours |
| Démonstration | 30 min | Une évaluation RAG lue ligne par ligne | script de démonstration |
| Démonstration | 30 min | Un juge trompé par la longueur des réponses | script de démonstration |
| Mini-lab | 30 min | Écrire dix cas de test utiles | examples/21/mini-labs |
| Mini-lab | 30 min | Calibrer un juge sur des notes humaines | examples/21/mini-labs |
| Mini-lab | 30 min | Calculer un intervalle de confiance | examples/21/mini-labs |
| Atelier | 45 min | Découverte : évaluer l'application du fil rouge | examples/21/enonce.md |
| Atelier | 45 min | Application : tests d'agent et d'appels d'outils | examples/21/enonce.md |
| Atelier | 45 min | Application : barrière de qualité en CI | examples/21/enonce.md |
| Atelier | 45 min | Approfondissement : réduire coût et bruit de l'évaluation | examples/21/enonce.md |
| Incident | 30 min | Le score monte alors que les utilisateurs se plaignent | examples/21/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 22. Observabilité des LLM et des agents

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Traces, métriques et journaux d'une application LLM | slides et cours |
| Cours | 45 min | Conventions OpenTelemetry pour la GenAI et leur stabilité | slides et cours |
| Cours | 30 min | Alertes, coûts et données sensibles | slides et cours |
| Démonstration | 30 min | Une requête suivie dans toute la plateforme | script de démonstration |
| Démonstration | 30 min | Du graphique anormal à la ligne fautive | script de démonstration |
| Mini-lab | 30 min | Créer un span et ses attributs | examples/22/mini-labs |
| Mini-lab | 30 min | Mesurer TTFT et jetons en continu | examples/22/mini-labs |
| Mini-lab | 30 min | Masquer les données personnelles des traces | examples/22/mini-labs |
| Atelier | 45 min | Découverte : brancher la télémétrie existante | examples/22/enonce.md |
| Atelier | 45 min | Application : instrumenter l'agent et ses outils | examples/22/enonce.md |
| Atelier | 45 min | Application : tableau de bord et alertes | examples/22/enonce.md |
| Atelier | 45 min | Approfondissement : coût par agent et échantillonnage | examples/22/enonce.md |
| Incident | 30 min | La latence triple sans aucune erreur visible | examples/22/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 23. Sécurité des applications agentiques

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Modèle de menace d'une application agentique | slides et cours |
| Cours | 45 min | Injections, exfiltration et empoisonnement | slides et cours |
| Cours | 45 min | Isolation, identités, politiques et secrets | slides et cours |
| Cours | 45 min | Tester la sécurité et répondre à un incident | slides et cours |
| Démonstration | 45 min | Une injection indirecte dans un document | script de démonstration |
| Démonstration | 45 min | Une politique bloque l'action malgré le modèle | script de démonstration |
| Démonstration | 30 min | Lecture d'une attaque dans les journaux | script de démonstration |
| Mini-lab | 30 min | Attaquer puis défendre un prompt système | examples/23/mini-labs |
| Mini-lab | 30 min | Écrire et tester une politique OPA | examples/23/mini-labs |
| Mini-lab | 30 min | Filtrer les sorties réseau d'un conteneur | examples/23/mini-labs |
| Atelier | 45 min | Découverte : cartographier le laboratoire et ses actifs | examples/23/enonce.md |
| Atelier | 45 min | Application : mener trois attaques fournies | examples/23/enonce.md |
| Atelier | 45 min | Application : droits minimaux et politiques | examples/23/enonce.md |
| Atelier | 45 min | Application : isolation et filtrage réseau | examples/23/enonce.md |
| Atelier | 30 min | Application : garde-fous et approbation | examples/23/enonce.md |
| Atelier | 30 min | Approfondissement : rejouer les attaques et mesurer | examples/23/enonce.md |
| Incident | 30 min | Un secret apparaît dans une réponse de l'agent | examples/23/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 24. Gouvernance, conformité et gestion des risques

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | AI Act et RGPD : obligations, calendrier et rôles | slides et cours |
| Cours | 45 min | NIST AI RMF, ISO/IEC 42001 et ISO/IEC 27001 | slides et cours |
| Cours | 30 min | Registre, analyse d'impact et documentation | slides et cours |
| Mini-lab | 30 min | Classer six systèmes par niveau de risque | examples/24/mini-labs |
| Mini-lab | 30 min | Rédiger une fiche de modèle | examples/24/mini-labs |
| Mini-lab | 30 min | Traiter une demande d'effacement | examples/24/mini-labs |
| Atelier | 30 min | Découverte : inventaire et rôles de la plateforme | examples/24/enonce.md |
| Atelier | 30 min | Application et approfondissement : dossier de risques et plan d'action | examples/24/enonce.md |
| Incident | 30 min | Un dossier de conformité fictif contient cinq écarts | examples/24/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 6 h. Travail personnel : 2 h.

## Chapitre 25. Déploiement, CI/CD, Kubernetes et GPU

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | De Compose à Kubernetes : objets et réconciliation | slides et cours |
| Cours | 45 min | Helm, GitOps et infrastructure as code | slides et cours |
| Cours | 45 min | Ordonnancer des GPU et servir des modèles | slides et cours |
| Cours | 45 min | Haute disponibilité, sauvegarde et déploiement progressif | slides et cours |
| Démonstration | 45 min | Un pod malade est remplacé | script de démonstration |
| Démonstration | 45 min | Une modification manuelle annulée par GitOps | script de démonstration |
| Démonstration | 30 min | Une restauration complète chronométrée | script de démonstration |
| Mini-lab | 30 min | Écrire sondes et limites de ressources | examples/25/mini-labs |
| Mini-lab | 30 min | Empaqueter un service avec Helm | examples/25/mini-labs |
| Mini-lab | 30 min | Restreindre les échanges entre pods | examples/25/mini-labs |
| Atelier | 45 min | Découverte : cluster K3s et premier service | examples/25/enonce.md |
| Atelier | 45 min | Application : déployer la plateforme avec Helm | examples/25/enonce.md |
| Atelier | 45 min | Application : passer à Argo CD | examples/25/enonce.md |
| Atelier | 45 min | Application : identités, secrets et réseau | examples/25/enonce.md |
| Atelier | 30 min | Application : version progressive et retour arrière | examples/25/enonce.md |
| Atelier | 30 min | Approfondissement : sinistre simulé et restauration | examples/25/enonce.md |
| Incident | 30 min | Un pod reste en attente faute de ressources | examples/25/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 26. MLOps : du jeu de données au réentraînement

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Le cycle MLOps et ses boucles de retour | slides et cours |
| Cours | 45 min | Données versionnées, variables et fuite d'information | slides et cours |
| Cours | 45 min | Entraîner, régler, valider et enregistrer | slides et cours |
| Cours | 45 min | Servir, surveiller la dérive et réentraîner | slides et cours |
| Démonstration | 45 min | Une expérience retrouvée et rejouée à l'identique | script de démonstration |
| Démonstration | 45 min | Promotion d'un modèle entre trois environnements | script de démonstration |
| Démonstration | 30 min | Une dérive apparaît sur le tableau de bord | script de démonstration |
| Mini-lab | 30 min | Versionner un jeu de données | examples/26/mini-labs |
| Mini-lab | 30 min | Comparer deux expériences | examples/26/mini-labs |
| Mini-lab | 30 min | Détecter une fuite de données | examples/26/mini-labs |
| Atelier | 45 min | Découverte : données de disques et modèle de base | examples/26/enonce.md |
| Atelier | 45 min | Application : pipeline versionné | examples/26/enonce.md |
| Atelier | 45 min | Application : réglage et validation temporelle | examples/26/enonce.md |
| Atelier | 45 min | Application : registre, alias et promotion | examples/26/enonce.md |
| Atelier | 45 min | Application : service et contrat d'entrée | examples/26/enonce.md |
| Atelier | 45 min | Application : dérive injectée et alerte | examples/26/enonce.md |
| Atelier | 30 min | Approfondissement : réentraînement automatique sous contrôle | examples/26/enonce.md |
| Incident | 30 min | Excellent en validation, mauvais en production | examples/26/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 13 h. Travail personnel : 3 h.

## Chapitre 27. Fine-tuning et adaptation des modèles

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Prompt, RAG ou fine-tuning : décider avant d'entraîner | slides et cours |
| Cours | 45 min | Préparer les données et le SFT | slides et cours |
| Cours | 45 min | LoRA et QLoRA, calculés à la main | slides et cours |
| Cours | 45 min | Préférences, renforcement, distillation et fusion | slides et cours |
| Démonstration | 30 min | Un entraînement LoRA et ses courbes | script de démonstration |
| Démonstration | 30 min | Le même modèle avant et après | script de démonstration |
| Mini-lab | 30 min | Formater un jeu de conversations | examples/27/mini-labs |
| Mini-lab | 30 min | Calculer le gain de mémoire de LoRA | examples/27/mini-labs |
| Mini-lab | 30 min | Repérer un surapprentissage | examples/27/mini-labs |
| Atelier | 45 min | Découverte : mesurer le modèle de départ | examples/27/enonce.md |
| Atelier | 45 min | Application : construire et contrôler les données | examples/27/enonce.md |
| Atelier | 45 min | Application : entraîner avec LoRA | examples/27/enonce.md |
| Atelier | 45 min | Application : comparer à un bon prompt | examples/27/enonce.md |
| Atelier | 30 min | Application : comparer à un RAG | examples/27/enonce.md |
| Atelier | 30 min | Approfondissement : optimiser les préférences avec DPO | examples/27/enonce.md |
| Incident | 30 min | Le modèle adapté a perdu ses compétences générales | examples/27/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 11 h. Travail personnel : 3 h.

## Chapitre 28. LLMOps : exploiter une application LLM

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Le cycle LLMOps et ses artefacts versionnés | slides et cours |
| Cours | 45 min | Ce qui change par rapport au MLOps | slides et cours |
| Cours | 30 min | Garde-fous, supervision et boucle d'amélioration | slides et cours |
| Démonstration | 45 min | Un prompt suit le chemin complet jusqu'à la production | script de démonstration |
| Démonstration | 45 min | Le fournisseur change de modèle : détection | script de démonstration |
| Démonstration | 30 min | Du retour utilisateur au nouveau cas de test | script de démonstration |
| Mini-lab | 30 min | Versionner prompt, modèle, index et jeu d'évaluation | examples/28/mini-labs |
| Mini-lab | 30 min | Placer un garde-fou et mesurer son coût | examples/28/mini-labs |
| Mini-lab | 30 min | Rejouer une réponse passée | examples/28/mini-labs |
| Atelier | 45 min | Découverte : cartographier l'application et ses versions | examples/28/enonce.md |
| Atelier | 45 min | Application : barrière d'évaluation | examples/28/enonce.md |
| Atelier | 45 min | Application : garde-fous d'entrée et de sortie | examples/28/enonce.md |
| Atelier | 45 min | Application : déploiement canari | examples/28/enonce.md |
| Atelier | 45 min | Application : supervision de la qualité et du coût | examples/28/enonce.md |
| Atelier | 45 min | Application : dégradation provoquée et retour arrière | examples/28/enonce.md |
| Atelier | 30 min | Approfondissement : boucle d'amélioration à partir des retours | examples/28/enonce.md |
| Incident | 30 min | La qualité baisse un lundi matin sans déploiement | examples/28/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 12 h. Travail personnel : 3 h.

## Chapitre 29. AgentOps : exploiter des agents autonomes

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Le cycle AgentOps et les niveaux d'autonomie | slides et cours |
| Cours | 45 min | Trajectoires, simulation et mesures | slides et cours |
| Cours | 30 min | Arrêt d'urgence, annulation, identité et budget | slides et cours |
| Démonstration | 30 min | Une trajectoire rejouée pas à pas | script de démonstration |
| Démonstration | 30 min | L'arrêt d'urgence en action | script de démonstration |
| Mini-lab | 30 min | Noter une trajectoire | examples/29/mini-labs |
| Mini-lab | 30 min | Simuler un outil défaillant | examples/29/mini-labs |
| Mini-lab | 30 min | Annuler une action déjà faite | examples/29/mini-labs |
| Atelier | 45 min | Découverte : évaluer l'agent en simulation | examples/29/enonce.md |
| Atelier | 45 min | Application : provoquer une boucle infinie et la stopper | examples/29/enonce.md |
| Atelier | 45 min | Application : provoquer un appel dangereux et le bloquer | examples/29/enonce.md |
| Atelier | 45 min | Application : supervision et alertes | examples/29/enonce.md |
| Atelier | 30 min | Application : déployer avec retour arrière | examples/29/enonce.md |
| Atelier | 30 min | Approfondissement : dossier de passage au niveau d'autonomie suivant | examples/29/enonce.md |
| Incident | 30 min | L'agent réussit sa tâche mais arrête un service voisin | examples/29/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 10 h. Travail personnel : 3 h.

## Chapitre 30. AIOps : l'IA au service de l'exploitation

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | De la télémétrie à l'action : le cycle AIOps | slides et cours |
| Cours | 45 min | Détection d'anomalies et corrélation | slides et cours |
| Cours | 30 min | Cause racine, runbooks et comparaison des cinq cycles | slides et cours |
| Démonstration | 30 min | Mille alertes réduites à un incident | script de démonstration |
| Démonstration | 30 min | Une hypothèse de cause et ses preuves | script de démonstration |
| Mini-lab | 30 min | Poser un seuil et compter les faux positifs | examples/30/mini-labs |
| Mini-lab | 30 min | Détecter une anomalie saisonnière | examples/30/mini-labs |
| Mini-lab | 30 min | Transformer une procédure en runbook exécutable | examples/30/mini-labs |
| Atelier | 45 min | Découverte : explorer la télémétrie de l'incident | examples/30/enonce.md |
| Atelier | 45 min | Application : détecter et corréler | examples/30/enonce.md |
| Atelier | 45 min | Application : cause probable et action proposée à un humain | examples/30/enonce.md |
| Atelier | 45 min | Approfondissement : le même incident vu par les cinq cycles | examples/30/enonce.md |
| Incident | 30 min | La détection réagit à la maintenance hebdomadaire | examples/30/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 31. Agents de développement et pilotage de navigateur

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Agents de code : contexte, outils, boucle et évaluation | slides et cours |
| Cours | 45 min | Pilotage de navigateur : DOM, vision et fragilité | slides et cours |
| Cours | 30 min | Risques, droits et organisation du travail | slides et cours |
| Démonstration | 30 min | Un agent corrige un défaut, trace commentée | script de démonstration |
| Démonstration | 30 min | Un agent remplit un formulaire de test | script de démonstration |
| Mini-lab | 30 min | Écrire des consignes de dépôt efficaces | examples/31/mini-labs |
| Mini-lab | 30 min | Automatiser un parcours avec Playwright | examples/31/mini-labs |
| Mini-lab | 30 min | Évaluer un correctif sans se fier à l'agent | examples/31/mini-labs |
| Atelier | 45 min | Découverte : revue d'une modification simple | examples/31/enonce.md |
| Atelier | 45 min | Application : détecter dix défauts connus | examples/31/enonce.md |
| Atelier | 30 min | Approfondissement : réduire les fausses alertes | examples/31/enonce.md |
| Incident | 30 min | L'agent modifie les tests pour les faire réussir | examples/31/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 8 h. Travail personnel : 2 h.

## Chapitre 32. IA multimodale : vision, audio, image, vidéo

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Vision, parole et modèles vision-langage | slides et cours |
| Cours | 45 min | Génération d'images et de vidéos par diffusion | slides et cours |
| Cours | 30 min | Agents vocaux, latence et contenus synthétiques | slides et cours |
| Démonstration | 30 min | Une capture d'écran analysée par un modèle | script de démonstration |
| Démonstration | 30 min | Une chaîne vocale chronométrée | script de démonstration |
| Mini-lab | 30 min | Transcrire un enregistrement bruité | examples/32/mini-labs |
| Mini-lab | 30 min | Interroger un document image | examples/32/mini-labs |
| Mini-lab | 30 min | Construire un workflow d'image dans ComfyUI | examples/32/mini-labs |
| Atelier | 45 min | Découverte : décrire une capture d'écran | examples/32/enonce.md |
| Atelier | 45 min | Application : transcrire la question orale | examples/32/enonce.md |
| Atelier | 45 min | Application : répondre à voix haute | examples/32/enonce.md |
| Atelier | 45 min | Approfondissement : réduire la latence et gérer l'interruption | examples/32/enonce.md |
| Incident | 30 min | Le modèle lit un texte absent de l'image | examples/32/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.

## Chapitre 33. Projet d'ingénierie et soutenance

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 30 min | Cahier des charges, rôles et grille de notation | slides et cours |
| Cours | 30 min | Dossier d'architecture : décisions et preuves | slides et cours |
| Atelier | 45 min | Cadrage du besoin et des critères de réussite | examples/33/enonce.md |
| Atelier | 45 min | Dossier d'architecture, première version | examples/33/enonce.md |
| Atelier | 45 min | Analyse de menace | examples/33/enonce.md |
| Atelier | 45 min | Analyse de coûts | examples/33/enonce.md |
| Atelier | 45 min | Socle technique et pipeline | examples/33/enonce.md |
| Atelier | 45 min | Chaîne de données | examples/33/enonce.md |
| Atelier | 45 min | Recherche et RAG | examples/33/enonce.md |
| Atelier | 45 min | Agent et outils | examples/33/enonce.md |
| Atelier | 45 min | Serveur MCP | examples/33/enonce.md |
| Atelier | 45 min | Interface et approbation | examples/33/enonce.md |
| Atelier | 45 min | Revue intermédiaire avec le formateur | examples/33/enonce.md |
| Atelier | 45 min | Workflow durable | examples/33/enonce.md |
| Atelier | 45 min | Évaluation automatisée | examples/33/enonce.md |
| Atelier | 45 min | Observabilité | examples/33/enonce.md |
| Atelier | 45 min | Durcissement | examples/33/enonce.md |
| Atelier | 45 min | Politiques et identités | examples/33/enonce.md |
| Atelier | 30 min | Déploiement | examples/33/enonce.md |
| Atelier | 30 min | Tests de charge | examples/33/enonce.md |
| Atelier | 30 min | Correction des défauts | examples/33/enonce.md |
| Atelier | 30 min | Documentation d'exploitation | examples/33/enonce.md |
| Atelier | 30 min | Incident surprise | examples/33/enonce.md |
| Atelier | 30 min | Retour d'expérience | examples/33/enonce.md |
| Atelier | 30 min | Préparation de la démonstration | examples/33/enonce.md |
| Atelier | 30 min | Répétition de la soutenance | examples/33/enonce.md |
| Vérification | 45 min | Soutenance | verification.md |
| Vérification | 45 min | Démonstration et incident | verification.md |
| Vérification | 45 min | Questions du jury | verification.md |
| Vérification | 45 min | Bilan et restitution | verification.md |

Total encadré : 20 h. Travail personnel : 16 h.

## Chapitre 34. Acteurs, plateformes et agents IA du marché

| Activité | Durée | Contenu | Support |
|------|---|----------------|--------|
| Cours | 45 min | Quatre couches : fournisseur, plateforme, agent, infrastructure | slides et cours |
| Cours | 45 min | Le paysage par usage : code, recherche, entreprise, voix, automatisation | slides et cours |
| Cours | 30 min | Choisir, surveiller et pouvoir partir | slides et cours |
| Démonstration | 30 min | Un même agent, deux fournisseurs, une seule boucle | script de démonstration |
| Démonstration | 30 min | Relever l'état de dépôts réels et lire les surprises | script de démonstration |
| Mini-lab | 30 min | Classer des produits dans la bonne couche | examples/34/mini-labs |
| Mini-lab | 30 min | Traduire un appel d'outil entre deux formats d'API | examples/34/mini-labs |
| Mini-lab | 30 min | Interpréter la réponse d'une forge : vivant, archivé ou inconnu | examples/34/mini-labs |
| Atelier | 45 min | Découverte : lire et critiquer le catalogue | examples/34/enonce.md |
| Atelier | 45 min | Application : filtrer et noter selon un besoin | examples/34/enonce.md |
| Atelier | 45 min | Application : surveiller l'état des projets | examples/34/enonce.md |
| Atelier | 45 min | Approfondissement : sensibilité du choix et plan de sortie | examples/34/enonce.md |
| Incident | 30 min | Le modèle a été retiré pendant la nuit | examples/34/incident |
| Vérification | 15 min | QCM | verification.md |
| Vérification | 15 min | Questions ouvertes | verification.md |
| Vérification | 30 min | Code, diagnostic et conception | verification.md |

Total encadré : 9 h. Travail personnel : 2 h.
