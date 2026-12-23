<!-- Fichier généré par scripts/generer_syllabus.py : ne pas modifier à la main. -->

Chaque chapitre vise cinq objectifs, du savoir à la conception. Chacun est évalué dans la vérification du chapitre.

# Partie I. Fondations

## Chapitre 01. Environnement de travail et installation des dépendances

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les composants du poste et leur rôle | Schéma du poste complété sans erreur |
| Expliquer | Expliquer la différence entre image, conteneur et volume | Prédire ce qui survit à la suppression d'un conteneur |
| Développer | Écrire un diagnostic qui vérifie outils, versions et accès | Le script signale les trois défauts injectés |
| Diagnostiquer | Retrouver la cause d'un environnement qui ne démarre pas | Cause identifiée à partir des journaux en 20 minutes |
| Concevoir | Concevoir un environnement reproductible pour une équipe | Un clone neuf fonctionne sur un autre poste |

## Chapitre 02. Architecture logicielle, API et concurrence

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les protocoles d'échange et leur usage | Associer six besoins au bon protocole |
| Expliquer | Expliquer l'inversion de dépendance dans une architecture hexagonale | Justifier le sens de chaque flèche d'un schéma |
| Développer | Développer un client avec délai, reprise et circuit breaker | Tous les tests de panne passent |
| Diagnostiquer | Diagnostiquer une tempête de reprises | Montrer l'effet du backoff sur une trace |
| Concevoir | Concevoir le contrat d'une API versionnée | Document OpenAPI valide et évolution compatible |

## Chapitre 03. DevOps et panorama des cinq cycles Ops

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les étapes et les artefacts des cinq cycles Ops | Compléter la matrice comparative |
| Expliquer | Expliquer pourquoi AIOps diffère des quatre autres cycles | Classer huit situations sans erreur |
| Développer | Développer un pipeline CI/CD complet | Une erreur injectée bloque la livraison |
| Diagnostiquer | Diagnostiquer un pipeline en échec | Distinguer défaut de code, de test et d'environnement |
| Concevoir | Concevoir une stratégie de retour arrière | Retour à la version précédente démontré |

## Chapitre 04. Évolution et fonctionnement interne des LLM

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Situer les familles de modèles depuis Word2Vec | Placer dix modèles sur l'arbre d'évolution |
| Expliquer | Expliquer le calcul d'attention | Dérouler à la main un exemple à trois jetons |
| Développer | Développer un tokeniseur BPE et un échantillonneur | Résultats identiques au calcul de référence |
| Diagnostiquer | Diagnostiquer l'effet de la température et du top-p | Prévoir la distribution avant l'exécution |
| Concevoir | Choisir un modèle à partir d'une lecture critique des benchmarks | Choix argumenté avec limites |

## Chapitre 05. Inférence locale, quantification et serving

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les formats et précisions courants | Associer chaque format à son moteur |
| Expliquer | Expliquer la mémoire occupée par poids et cache | Estimation à 15 % près de la mesure |
| Développer | Développer un banc de mesure reproductible | Trois passages, médiane et dispersion publiées |
| Diagnostiquer | Diagnostiquer un débit faible | Identifier un modèle partiellement chargé en RAM |
| Concevoir | Dimensionner un service d'inférence | Note de calcul pour une charge donnée |

# Partie II. Applications LLM

## Chapitre 06. API de modèles, streaming et sorties structurées

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les rôles et champs d'une requête de discussion | Annoter une requête réelle |
| Expliquer | Expliquer comment un schéma contraint la génération | Montrer les jetons interdits à une étape |
| Développer | Développer un client en flux avec sortie validée | Tests communs réussis |
| Diagnostiquer | Diagnostiquer un flux interrompu ou un JSON tronqué | Reprise propre sans donnée perdue |
| Concevoir | Concevoir une couche portable entre fournisseurs | Changement de fournisseur sans toucher au domaine |

## Chapitre 07. Prompt engineering et context engineering

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les techniques de prompting et leurs domaines | Associer technique et tâche |
| Expliquer | Expliquer pourquoi un contexte plus long peut nuire | Démonstration sur un exemple mesuré |
| Développer | Développer un prompt versionné et testé | Gain mesuré sur un jeu de test séparé |
| Diagnostiquer | Diagnostiquer une régression de prompt | Isoler l'instruction responsable |
| Concevoir | Concevoir le budget de contexte d'une application | Répartition chiffrée et justifiée |

## Chapitre 08. Tool calling et exécution d'outils

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les éléments d'un contrat d'outil | Contrat complet pour un outil donné |
| Expliquer | Expliquer pourquoi le modèle n'exécute rien lui-même | Séquence annotée correctement |
| Développer | Développer une boucle d'outils bornée et validée | Arguments hostiles refusés par les tests |
| Diagnostiquer | Diagnostiquer un mauvais choix d'outil | Corriger la description et mesurer le gain |
| Concevoir | Concevoir un jeu d'outils à moindre privilège | Matrice outil, droit et risque |

## Chapitre 09. Gateway LLM, routage et FinOps

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les fonctions d'une gateway | Schéma complété |
| Expliquer | Expliquer le coût d'une requête | Calcul exact à partir des compteurs de jetons |
| Développer | Déployer une gateway avec budget et repli | Panne du fournisseur invisible pour le client |
| Diagnostiquer | Diagnostiquer une dérive de coût | Trouver l'usage responsable dans les journaux |
| Concevoir | Choisir entre local et distant | Seuil de rentabilité calculé avec hypothèses explicites |

# Partie III. Données et connaissances

## Chapitre 10. Pipelines de données et ingestion documentaire

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les étapes d'une ingestion documentaire | Pipeline ordonné sans oubli |
| Expliquer | Expliquer l'effet du découpage sur la recherche | Comparaison mesurée de deux stratégies |
| Développer | Développer une ingestion rejouable | Deux exécutions donnent le même résultat |
| Diagnostiquer | Diagnostiquer un document mal extrait | Cause localisée entre parsing, OCR et nettoyage |
| Concevoir | Concevoir un pipeline avec qualité et lignage | Chaque fragment remonte à sa source |

## Chapitre 11. Embeddings, recherche vectorielle et reranking

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les familles de recherche | Tableau forces et limites complété |
| Expliquer | Expliquer le parcours d'un graphe HNSW | Déroulé à la main sur huit points |
| Développer | Développer une recherche exacte puis hybride | Résultats identiques à la référence |
| Diagnostiquer | Diagnostiquer un rappel insuffisant | Paramètre d'index fautif identifié |
| Concevoir | Choisir une base vectorielle | Décision fondée sur mesures et contraintes |

## Chapitre 12. RAG, du naïf à l'agentique, et GraphRAG

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les variantes de RAG et leur objectif | Associer variante et problème |
| Expliquer | Expliquer où une erreur de RAG prend naissance | Séparer recherche et génération |
| Développer | Développer un RAG avec citations vérifiables | Chaque affirmation pointe vers un passage |
| Diagnostiquer | Diagnostiquer une réponse fausse | Étape fautive prouvée par une mesure |
| Concevoir | Concevoir l'architecture RAG d'un cas réel | Choix justifiés par métriques et coût |

# Partie IV. Agents

## Chapitre 13. Architectures d'agents, codées sans framework

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les architectures d'agents | Associer architecture et tâche |
| Expliquer | Expliquer la boucle raisonner, agir, observer | Trace annotée tour par tour |
| Développer | Développer un agent borné sans framework | Tous les critères d'arrêt sont testés |
| Diagnostiquer | Diagnostiquer un agent qui tourne en rond | Cause trouvée dans la trace |
| Concevoir | Décider si un agent est nécessaire | Alternative plus simple évaluée |

## Chapitre 14. Frameworks d'agents : comparaison et choix

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les abstractions de trois frameworks | Correspondance établie avec le code du chapitre 13 |
| Expliquer | Expliquer ce qu'un framework cache | Requêtes réellement envoyées, relevées et commentées |
| Développer | Développer le même agent dans trois frameworks | Les trois passent les mêmes tests |
| Diagnostiquer | Diagnostiquer un comportement propre à un framework | Cause trouvée dans le code ou les traces |
| Concevoir | Choisir un framework, ou aucun | Grille pondérée et argumentée |

## Chapitre 15. Mémoire, état et contexte des agents

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les types de mémoire | Classer dix informations |
| Expliquer | Expliquer la différence entre état, contexte et mémoire | Schéma annoté |
| Développer | Développer une reprise après interruption | Reprise sans action répétée |
| Diagnostiquer | Diagnostiquer un souvenir faux ou périmé | Origine retrouvée |
| Concevoir | Concevoir une politique de rétention | Effacement prouvé sur demande |

## Chapitre 16. MCP : serveurs, clients et autorisation

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les rôles et primitives de MCP | Schéma hôte, client et serveur complété |
| Expliquer | Expliquer un échange MCP message par message | Trace réelle annotée |
| Développer | Développer un serveur et un client conformes | Interopérables avec une implémentation tierce |
| Diagnostiquer | Diagnostiquer un échec d'autorisation ou de transport | Cause trouvée dans les échanges |
| Concevoir | Concevoir l'exposition sûre d'un service | Modèle de menace et droits minimaux |

## Chapitre 17. Systèmes multi-agents et A2A

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les organisations multi-agents | Associer organisation et besoin |
| Expliquer | Expliquer les rôles distincts de MCP et A2A | Cas mixtes correctement répartis |
| Développer | Développer une délégation de tâche entre agents | Suivi, annulation et échec gérés |
| Diagnostiquer | Diagnostiquer une perte d'information entre agents | Message fautif identifié |
| Concevoir | Décider entre un et plusieurs agents | Décision fondée sur qualité et coût mesurés |

## Chapitre 18. Interfaces agentiques et validation humaine

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les états qu'une interface d'agent doit montrer | Liste complète pour un cas donné |
| Expliquer | Expliquer le flux d'événements AG-UI | Séquence annotée |
| Développer | Développer une console d'approbation | Aucune action sans décision enregistrée |
| Diagnostiquer | Diagnostiquer une interface désynchronisée | Événement perdu ou doublé identifié |
| Concevoir | Concevoir une validation humaine utile | Seuils et informations justifiés |

# Partie V. Moteurs de workflow

## Chapitre 19. Workflows No-Code et Low-Code

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les types de déclencheurs et de nœuds | Associer besoin et nœud |
| Expliquer | Expliquer le modèle d'exécution de chaque plateforme | Prévoir le sort d'une donnée en erreur |
| Développer | Réaliser un même workflow sur six plateformes | Le jeu de tests commun passe |
| Diagnostiquer | Diagnostiquer un workflow en échec partiel | Donnée fautive retrouvée et rejouée |
| Concevoir | Choisir entre No-Code, Low-Code et code | Grille à onze critères remplie avec preuves |

## Chapitre 20. Exécution durable et orchestration distribuée

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les modèles d'orchestration | Associer modèle et besoin |
| Expliquer | Expliquer la reprise par rejeu | Prévoir l'état après une panne donnée |
| Développer | Développer un workflow durable avec compensation | Arrêt brutal sans perte ni doublon |
| Diagnostiquer | Diagnostiquer un workflow non déterministe | Instruction fautive trouvée |
| Concevoir | Choisir un moteur d'orchestration | Décision argumentée sur un cas réel |

# Partie VI. Qualité, sécurité et mise en production

## Chapitre 21. Évaluation et tests des systèmes IA

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les niveaux de test d'un système IA | Pyramide complétée |
| Expliquer | Expliquer les biais d'un LLM-juge | Biais mesuré sur un exemple |
| Développer | Développer une évaluation automatisée en CI | Régression volontaire bloquée |
| Diagnostiquer | Diagnostiquer un écart non significatif | Intervalle de confiance calculé |
| Concevoir | Concevoir un jeu d'évaluation | Représentatif, documenté et séparé |

## Chapitre 22. Observabilité des LLM et des agents

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les signaux à collecter | Liste priorisée pour un agent |
| Expliquer | Expliquer une trace distribuée | Reconstituer un parcours depuis ses spans |
| Développer | Instrumenter une application de bout en bout | Chaque réponse reliée à sa trace et à son coût |
| Diagnostiquer | Diagnostiquer un incident à partir des signaux | Cause prouvée sans lire le code |
| Concevoir | Concevoir des alertes utiles | Chaque alerte appelle une action |

## Chapitre 23. Sécurité des applications agentiques

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les menaces propres aux agents | Associer dix scénarios à leur catégorie |
| Expliquer | Expliquer pourquoi l'injection n'a pas de correctif unique | Défense en profondeur argumentée |
| Développer | Développer des contrôles indépendants du modèle | Les attaques du laboratoire échouent |
| Diagnostiquer | Diagnostiquer une exfiltration | Chemin reconstitué depuis les journaux |
| Concevoir | Concevoir un modèle de menace | Risques classés et contrôles attribués |

## Chapitre 24. Gouvernance, conformité et gestion des risques

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les textes et normes applicables | Associer obligation et texte |
| Expliquer | Expliquer le classement par niveau de risque | Six systèmes classés et justifiés |
| Développer | Rédiger le dossier de risques d'un système | Dossier complet et traçable |
| Diagnostiquer | Repérer une non-conformité | Cinq écarts trouvés dans un dossier fictif |
| Concevoir | Concevoir une gouvernance proportionnée | Rôles, registre et revues définis |

## Chapitre 25. Déploiement, CI/CD, Kubernetes et GPU

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les objets Kubernetes utiles | Rôle de chacun énoncé |
| Expliquer | Expliquer la réconciliation GitOps | Prévoir l'effet d'une modification manuelle |
| Développer | Déployer la plateforme par GitOps | Déploiement complet depuis un dépôt vide |
| Diagnostiquer | Diagnostiquer un déploiement bloqué | Cause trouvée avec les événements |
| Concevoir | Concevoir une reprise après sinistre | Objectifs RPO et RTO tenus en exercice |

# Partie VII. Cycles opérationnels de l'IA

## Chapitre 26. MLOps : du jeu de données au réentraînement

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer étapes et artefacts du cycle MLOps | Cycle redessiné avec ses retours |
| Expliquer | Expliquer dérive des données et dérive du concept | Distinguer les deux sur des courbes |
| Développer | Développer un pipeline du jeu de données au service | Reproductible depuis un commit |
| Diagnostiquer | Diagnostiquer un écart entre entraînement et service | Variable fautive trouvée |
| Concevoir | Concevoir une politique de réentraînement | Déclencheurs, contrôles et retour arrière définis |

## Chapitre 27. Fine-tuning et adaptation des modèles

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les méthodes d'adaptation | Associer méthode et objectif |
| Expliquer | Expliquer LoRA avec des matrices | Nombre de paramètres calculé à la main |
| Développer | Adapter un petit modèle | Gain mesuré sur un jeu séparé |
| Diagnostiquer | Diagnostiquer surapprentissage et oubli | Courbes interprétées correctement |
| Concevoir | Choisir entre prompt, RAG et fine-tuning | Arbre de décision appliqué à cinq cas |

## Chapitre 28. LLMOps : exploiter une application LLM

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer étapes et artefacts du cycle LLMOps | Cycle complété avec ses retours |
| Expliquer | Expliquer ce qui change par rapport au MLOps | Cinq différences illustrées |
| Développer | Développer la livraison continue d'une application LLM | Changement évalué, déployé puis annulé |
| Diagnostiquer | Diagnostiquer une dégradation sans changement de code | Levier fautif isolé |
| Concevoir | Concevoir le versionnement de tous les composants | Toute réponse est rejouable |

## Chapitre 29. AgentOps : exploiter des agents autonomes

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les niveaux d'autonomie et leurs contrôles | Échelle complétée |
| Expliquer | Expliquer pourquoi évaluer la trajectoire et non la seule réponse | Deux trajectoires comparées |
| Développer | Développer simulation, arrêt et annulation | Dérapage arrêté dans le délai fixé |
| Diagnostiquer | Diagnostiquer un échec d'agent par rejeu | Décision fautive retrouvée |
| Concevoir | Concevoir la montée en autonomie d'un agent | Critères mesurables à chaque palier |

## Chapitre 30. AIOps : l'IA au service de l'exploitation

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les étapes d'un cycle AIOps | Cycle complété |
| Expliquer | Expliquer quand un seuil statique ne suffit plus | Exemple chiffré |
| Développer | Développer détection et corrélation | Incident regroupé en une seule alerte |
| Diagnostiquer | Diagnostiquer une cause racine à partir de preuves | Hypothèses écartées avec justification |
| Concevoir | Choisir les cycles Ops d'un projet | Matrice et arbre de décision défendus |

# Partie VIII. Spécialisations (options)

## Chapitre 31. Agents de développement et pilotage de navigateur

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les familles d'agents de développement | Classement argumenté |
| Expliquer | Expliquer comment un agent comprend un dépôt | Étapes retrouvées dans une trace |
| Développer | Développer un agent de revue de code | Précision et rappel mesurés |
| Diagnostiquer | Diagnostiquer une correction fausse mais convaincante | Test révélateur écrit |
| Concevoir | Concevoir l'usage encadré de ces agents en équipe | Règles et contrôles définis |

## Chapitre 32. IA multimodale : vision, audio, image, vidéo

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les tâches multimodales et leurs modèles | Associer tâche et famille |
| Expliquer | Expliquer comment une image devient des jetons | Calcul du nombre de jetons d'une image |
| Développer | Développer un assistant voix et image | Latence totale mesurée par étape |
| Diagnostiquer | Diagnostiquer une transcription erronée | Cause séparée entre son, langue et modèle |
| Concevoir | Concevoir un usage responsable | Consentement et signalement prévus |

# Partie IX. Synthèse

## Chapitre 33. Projet d'ingénierie et soutenance

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les livrables et critères du projet | Plan de travail validé |
| Expliquer | Expliquer ses choix devant un jury | Réponses étayées par des mesures |
| Développer | Développer une plateforme complète et testée | Déploiement depuis un clone neuf |
| Diagnostiquer | Diagnostiquer un incident surprise | Service rétabli et retour d'expérience rédigé |
| Concevoir | Concevoir une architecture justifiée | Qualité, coût et risques arbitrés |

# Partie X. Panorama du marché

## Chapitre 34. Acteurs, plateformes et agents IA du marché

| Niveau | L'étudiant sait… | Critère de réussite |
|----|------------|------------|
| Connaître | Citer les quatre couches du marché et leurs principaux acteurs | Classer douze produits sans confusion de couche |
| Expliquer | Expliquer pourquoi un même éditeur occupe plusieurs couches | Séparer modèle, plateforme et agent pour trois éditeurs |
| Développer | Développer un outil de veille et de choix | Les tests communs passent, un dépôt archivé est détecté |
| Diagnostiquer | Diagnostiquer la disparition d'un modèle ou d'un produit | Distinguer retrait, panne et refus d'accès |
| Concevoir | Concevoir un choix d'acteur justifié et réversible | Grille, sensibilité et plan de sortie présentés |
