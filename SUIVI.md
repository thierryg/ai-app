# Suivi du projet

## État

| Phase | Contenu | État |
|---|---|---|
| 0 | Socle : syllabus, inventaire, gabarits, chaîne PDF, faux serveur LLM | Validée le 23 décembre 2026 |
| 1 | Chapitre 01, pilote | Terminé, relu en image |
| 2 | Chapitre 02 | Terminé, relu en image |
| 3 | Chapitre 03 | Terminé, relu et exécuté dans l'usine locale |
| 4 | Chapitre 04 | Terminé, relu en image |
| 5 | Chapitre 05 | Terminé, relu en image |
| 6 | Chapitre 06 | Terminé, relu en image |
| 7 | Chapitre 07 | Terminé, relu en image |
| 8 | Chapitre 08 | Terminé, relu en image |
| 9 | Chapitre 09 | Terminé, relu en image |
| 10 | Chapitre 10 | Terminé, relu en image |
| 11 | Chapitre 11 | Terminé, relu en image |
| 12 | Chapitre 12 | Terminé, relu en image |
| 13 | Chapitre 13 | Terminé, relu en image |
| 14 | Chapitre 14 | Terminé, relu en image |
| 15 | Chapitre 15 | Terminé, relu en image |
| 16 | Chapitre 16 | Terminé, relu en image |
| 17 | Chapitre 17 | Terminé, relu en image |
| 18 | Chapitre 18 | Terminé, relu en image |
| 19 | Chapitre 19 | Terminé, relu en image |
| 20 | Chapitre 20 | Terminé, relu en image |
| 21 | Chapitre 21 | Terminé, relu en image |
| 22 | Chapitre 22 | Terminé, relu en image |
| 23 | Chapitre 23 | Terminé, relu en image |
| 24 | Chapitre 24 | Terminé, relu en image |
| 25 | Chapitre 25 | Terminé, relu en image |
| 26 | Chapitre 26 | Terminé, relu en image |
| 27 | Chapitre 27 | Terminé, relu en image |
| 28 | Chapitre 28 | Terminé, relu en image |
| 29 | Chapitre 29 | Terminé, relu en image |
| 30 | Chapitre 30 | Terminé, relu en image |
| 31 | Chapitre 31 | Terminé, relu en image |
| 32 | Chapitre 32 | Terminé, relu en image |
| 33 | Projet et assemblage | Terminé, relu en image |
| 34 | Chapitre 34, acteurs et agents du marché | Terminé, relu en image |

## Décisions de la phase 0

- **Flowise remplacé par Activepieces** dans l'atelier du chapitre 19 : dépôt archivé le 13 août 2026. Flowise est présenté pour l'historique, signalé déprécié, et devient l'étude de cas du chapitre.
- **Modèle des TP : `qwen3.5:2b`** (Apache 2.0). Meilleur compromis mesuré sur le GPU de référence. Repli sur `granite4:micro`.
- **Troisième framework du chapitre 14 : CrewAI.** **Forge et CI locales : Forgejo.** **Secrets : OpenBao** comparé à Vault, dont la licence n'est plus libre.
- **Trois images Docker** : une pour les documents, une pour les sept langages, une pour PyTorch (chapitre 04). Les fichiers y sont copiés, sans montage, à cause de SSHFS.
- **Titres et durées** : `programme.yaml` fait foi, `make check` le compare à `PROMPT.md`.
- **Auteur des PDF** : Thierry GAYET, avec courriel, confirmé par le commanditaire.
- **Enchaînement** : tous les chapitres à la suite, sans validation intermédiaire, avec un niveau de détail d'ouvrage de référence.

## Mesure des modèles

RTX A500 (4 Gio), Ollama 0.40.25, contexte de 4 096 jetons, 23 décembre 2026.
Script et données : `outils/mesure-modeles/`.

| Modèle | TTFT | Jetons/s | Part GPU | Outils | Outil non abusif | JSON | Ancrage | Refus hors contexte |
|---|---|---|---|---|---|---|---|---|
| qwen3.5:0.8b | 64 ms | 72,4 | 100 % | 1/3 | oui | 0/3 | oui | oui |
| qwen3.5:2b | 101 ms | 38,3 | 94 % | 3/3 | oui | 3/3 | oui | oui |
| qwen3:1.7b | 116 ms | 33,7 | 100 % | 3/3 | oui | 1/3 | oui | oui |
| qwen3:4b | 212 ms | 25,4 | 86 % | 1/3 | oui | 0/3 | oui | oui |
| llama3.2:3b | 48 ms | 41,7 | 100 % | 3/3 | non | 3/3 | oui | non |
| granite4:micro | 50 ms | 36,6 | 100 % | 3/3 | oui | 2/3 | oui | oui |
| ministral-3:3b | 303 ms | 22,2 | 80 % | 3/3 | oui | 3/3 | oui | oui |

Limites : 3 essais par tâche, température nulle. Ces mesures servent à choisir un modèle de TP, pas à classer les modèles. Une première mesure de `qwen3.5:2b` était faussée par la mémoire du modèle précédent, pas encore libérée ; le script attend désormais cette libération, et `qwen3.5:2b` et `ministral-3:3b` ont été remesurés.

## Vérifications de la phase 0

- `make -j4 check` réussit dans le dépôt et depuis une copie neuve.
- Sept défauts injectés, tous détectés : pied de page de slide incomplet, durée fausse, renvoi et citation inconnus, crédit d'image absent, secret, chapitre incomplet, solution C++ erronée.
- PDF de démonstration relus en image. Les sept chaînes de langage répondent dans l'image ; seuls Python 3 et C++23 ont une solution testée, les cinq autres viennent avec le chapitre 01.
- Ollama : conteneur recréé depuis `docker/ollama/compose.yaml` (`make modele`), avec `qwen3.5:2b`. Arrêté entre deux usages. `granite4:micro` n'a pas été retéléchargé.

## Chapitre 01

- **Fait** : cours, 50 slides avec notes, 6 exemples, 3 mini-labs, workflow, incident, atelier dans les sept langages, diagnostic, vérification et corrigé, démonstration, premier incrément du fil rouge.
- **`qwen3.5:2b` raisonne par défaut** : 41,8 s, 1 500 jetons et un texte vide, contre environ 1 s avec `reasoning_effort: none`. Tous les ateliers utilisant ce modèle doivent prévoir `LLM_REASONING_EFFORT`.
- **Réseaux Docker du poste épuisés** : une seule plage dans `daemon.json`, non modifiée. Chaque `compose.yaml` déclare un petit sous-réseau explicite. Déjà pris : `10.214.1.0/26` (chapitre 01) et `10.214.2.0/28` (fil rouge).
- **Étude de cas** : LiteLLM, d'après la publication de l'équipe, qui décrivait une enquête encore en cours.
- **À relire par un humain** : durées des séquences, jamais essayées avec des étudiants. Le cours est plus court que le volume indicatif de 40 à 70 pages.
- **Non fait** : aucune photo, faute d'image libre pertinente ; pas d'essai sur un second poste.

## Chapitre 02

- **Fait** : cours, slides avec notes, 7 exemples, 3 mini-labs avec version de départ et corrigé, incident, atelier dans les sept langages (17 tests communs), workflow API + PostgreSQL, vérification, démonstration.
- **Fil rouge, incrément 02** : `fil-rouge/api`, API hexagonale avec contrat OpenAPI validé et clés d'idempotence.
- **Mesure** : `examples/02/mesures/mesurer.py` compare les sept clients sous charge.
- **Limites** : ThreadSanitizer non utilisé ; une clé reste « en cours » si l'API s'arrête brutalement (chapitre 20) ; clé non liée à un utilisateur.
- **Sous-réseaux** : `10.214.1.64/27`.
- **Méthode** : les plages `lignes="…"` se vérifient à la relecture ; `scripts/tester_exemples.py` teste désormais les exemples, l'incident, les mini-labs et le fil rouge, six à la fois.

## Chapitre 03, terminé le 23 décembre 2026

- **Décision** : Docker séparé dans un conteneur privilégié, accepté par le commanditaire. Il ne tourne que pendant l'atelier. Le socket Docker du poste n'est jamais monté.
- **Exécuté** : 19 exécutions dans l'usine (`examples/03/donnees/executions.json`), dont tests rouges, secret, retour arrière, mini-labs 1 et 2. Refus d'une image non signée et retour manuel vérifiés à la main.
- **Défauts trouvés et corrigés** dans l'API du chapitre 02 (file de 5 connexions) et dans le faux modèle (même défaut, option `--latence` ajoutée).
- **Non expliqué** : à l'exécution 18, le conteneur d'une tâche a été créé sans jamais démarrer. Le poste était alors très sollicité par un autre travail. Non reproduit ensuite.
- **Non exécuté** : le pipeline de départ de l'atelier (syntaxe validée seulement), le remplacement de `verdict` par le juge, GitHub Actions et GitLab CI (comparés d'après leur documentation).
- **Versions** : Forgejo 15.0.14 (branche à support long), exécuteur 13.3.0, Docker 29.10.2, Cosign 3.1.7, Syft 1.58.0, Gitleaks 8.30.1, Ruff 0.17.8.
- **Classement** : 50 technologies pratiquées, le plafond du cahier des charges. Syft, Gitleaks et Ruff, appelés par le pipeline fourni, sont « comparés ». Open WebUI aussi : aucun TP ne l'utilise.
- **Outillage** : `make complet` sortait en erreur même quand le PDF était bon, corrigé.
- **Longueur** : 23 pages de cours, sous les 40 à 70 indicatives.

## Chapitre 04, terminé le 23 décembre 2026

- **Fait** : cours (26 pages), 41 slides avec notes, 9 exemples, 3 mini-labs, workflow de génération, incident, atelier en Python, Rust et C++ (13 tests communs), mini-GPT, vérification, démonstration.
- **Image ajoutée** : `cursus-ia/ia:1` (1,67 Go), PyTorch 2.16.0 pour processeur, Transformers 5.27.1, tiktoken 0.14.0, SmolLM2-135M à une révision figée. Aucun réseau à l'exécution.
- **Mesuré** : toutes les sorties du cours, dont attention réelle, cache (12 fois plus rapide), répétition (51 %) et surapprentissage. Durées relevées sur deux processeurs.
- **Vérifié à la source** : architectures de DeepSeek-V4-Pro, Kimi K3, GLM-5.3 et Qwen4-35B-A3B dans leurs `config.json` et fiches. L'arbre s'inspire de Yang et al., redessiné et prolongé : les flèches de 2024 à 2026 sont une lecture pédagogique, pas une généalogie publiée.
- **Non vérifié** : paramètres actifs de Kimi K3 et paramètres de GLM-5.3, marqués « non relevé ». L'ablation des positions n'a qu'un tirage.
- **Longueur** : sous les 40 à 70 pages indicatives.

## Chapitre 05, terminé le 23 décembre 2026

- **Fait** : cours (18 pages), 24 slides avec notes, 7 exemples, 3 mini-labs, workflow en sept nœuds, incident, atelier en Python, Go et Node.js (12 tests communs), évaluation de qualité, vérification, démonstration.
- **Exécuté** sur RTX A500 : llama.cpp 1.2.0 (image officielle figée par empreinte) et Ollama 0.40.25, avec le même GGUF. Qwen3.5-2B converti et quantifié ici, à une révision figée.
- **Mesuré** : quatre précisions en vitesse et en qualité, répartition entre carte et processeur, courbes de charge à 1 et 8 places, mémoire de 4 096 à 262 144 jetons, refus au démarrage.
- **Non exécuté** : vLLM et SGLang, comparés d'après leur documentation ; perplexité de la version 16 bits ; courbes à 2 et 16 places, annoncées comme des prévisions.
- **Limite** : trente questions de qualité, marge d'environ 15 points. Le cours le dit.
- **Données locales** : volume Docker `cursus-gguf`, environ 13 Go. `./moteur.sh detruire` le supprime.

## Chapitre 06, terminé le 23 décembre 2026

- **Fait** : cours (29 pages), 35 slides avec notes, 6 exemples et un essai sur un vrai modèle, 3 mini-labs, workflow d'extraction en huit nœuds, incident, atelier dans les sept langages (26 tests communs), vérification, démonstration, une capture d'interface. Incrément 06 du fil rouge : réponse en flux.
- **Exécuté** : Qwen3.5-2B en Q8_0 sur llama.cpp 1.2.0, dans les deux formats d'API ; six stratégies d'extraction sur 24 messages ; annulation ; grammaire GBNF.
- **Découvert** : llama.cpp 1.2.0 ignore en silence `output_config` sur `/v1/messages` ; une grammaire échoue (code 500) si la réflexion n'est pas désactivée dans la requête.
- **Non exécuté** : tout appel à un fournisseur payant ; `schema_enforcement_failed` ; Outlines et Instructor, comparés d'après leur documentation.
- **Limite** : 24 messages seulement. Un écart de un à trois cas peut venir du hasard. Longueur sous les 40 à 70 pages indicatives.
- **Outil ajouté** : `scripts/capturer.py` photographie une page servie sur le poste.

## Chapitre 07, terminé le 23 décembre 2026

- **Fait** : cours (24 pages), 39 slides avec notes, 6 exemples, 3 mini-labs, workflow de publication d'un prompt en huit nœuds, incident sur rapports enregistrés, atelier en Python, Go et Java (19 tests communs), vérification, démonstration, une capture d'interface.
- **Exécuté** : Qwen3.5-2B en Q8_0 sur llama.cpp 1.2.0. Quatre versions de prompt sur 60 cas, neuf retouches anodines, huit combinaisons de l'incident, 80 messages piégés, contexte jusqu'à 6 351 jetons, recherche de 20 candidats, raisonnement sur 20 problèmes, publication et retour arrière.
- **Résultats inattendus, gardés dans le cours** : la position de l'information et le texte inutile n'ont aucun effet sur ce modèle. Les valeurs périmées, si : 5 réponses justes sur 30 à 2 579 jetons.
- **Non exécuté** : DSPy, GEPA, Agenta et PromptLayer, comparés d'après leur documentation ou leur dépôt ; tout appel payant.
- **Limite** : 60 cas étiquetés par l'auteur du cours, un seul petit modèle. Les scores varient de un à trois cas d'une exécution à l'autre. Longueur sous les 40 à 70 pages indicatives.

## Chapitre 08, terminé le 23 décembre 2026

- **Fait** : cours (21 pages), 31 slides de contenu avec notes, 6 exemples, 3 mini-labs, guichet d'approbation en huit nœuds, incident sur traces enregistrées, atelier dans les sept langages (23 tests communs), vérification, démonstration, une capture d'interface, incrément 08 du fil rouge.
- **Exécuté** : Qwen3.5-2B en Q8_0 sur llama.cpp 1.2.0. Choix de l'outil sur 24 questions, cinq descriptions ou tailles de jeu ; 12 erreurs avec trois messages ; cinq versions de l'outil de l'incident ; cinq essais dans un conteneur sans réseau.
- **Résultats inattendus, gardés dans le cours** : ce petit modèle appelle un outil même pour « Bonjour ! », malgré une consigne contraire. « Aucun résultat » arrête la boucle, mais le modèle en tire une conclusion fausse.
- **Non exécuté** : tout appel payant ; le format Messages d'Anthropic et les outils hébergés, décrits d'après la documentation.
- **Limite** : étude de cas fondée sur l'article de l'hébergeur ; le récit du client n'a été lu qu'à travers la presse. Moins de slides et de pages que les valeurs indicatives.

## Chapitre 09, terminé le 24 décembre 2026

- **Fait** : cours (21 pages), 31 slides de contenu avec notes, 6 exemples, 3 mini-labs, workflow LiteLLM en huit nœuds, incident sur journal fabriqué, atelier en Python, Go et Node.js (22 tests communs), vérification, démonstration, une capture du tableau de bord, incrément 09 du fil rouge.
- **Exécuté** : LiteLLM 1.115.0 et PostgreSQL 18 devant deux faux fournisseurs (clés, cache, panne, budget). Énergie et débit de Qwen3.5-2B Q4_K_M pour 1 à 16 clients. Quatre stratégies de routage sur 60 problèmes, trois passages.
- **Résultats inattendus, gardés dans le cours** : LiteLLM saute le repli si l'équipe n'a pas droit au modèle de secours, et laisse passer la requête qui franchit le budget. Le routage n'économise qu'environ 13 % et la cascade coûte plus que le traitement cher.
- **Non expliqué** : avec 16 places sur le serveur, 8 clients obtiennent un débit très inférieur à celui de 8 places. Signalé dans le cours.
- **Non exécuté** : tout fournisseur payant ; Kong, Portkey, Bifrost et les services hébergés, comparés d'après leur documentation.
- **Hypothèses** : 400 $ d'exploitation mensuelle supposés ; débit mesuré sur une RTX A500, loyer relevé pour une RTX 4090. Prix du 24 décembre 2026.

## Chapitre 10, terminé le 24 décembre 2026

- **Fait** : cours (22 pages), 30 slides de contenu avec notes, 6 exemples, 3 mini-labs, corpus fabriqué (10 documents propres, 10 imparfaits, 2 PDF) réutilisable aux chapitres 11 à 13, workflow NATS, Docling et PostgreSQL en huit nœuds, incident, atelier en Python, Java et Node.js (27 tests communs), vérification, démonstration, incrément 10 du fil rouge. Nouvelle image `cursus-ia/extraction:1` (3 Go, `make images`).
- **Exécuté** : arrêt brutal entre écriture et accusé, message empoisonné, décodage logique de PostgreSQL 18. Trois extracteurs sur deux pages. Sept découpages sur 30 questions. Sorties des trois langages comparées champ par champ : identiques.
- **Résultats inattendus, gardés dans le cours** : Tesseract lit « ah » pour « 4 h », Docling « EE » pour « 2 » ; Docling lit la seconde colonne après le tableau ; l'erreur d'OCR traverse tout le workflow sans être arrêtée.
- **Problème rencontré** : le moteur RapidOCR, choisi par défaut par Docling 2.159.2, ne charge pas son modèle dans notre image (`torch.load`, `weights_only`). Cause non établie. Nous utilisons Tesseract, sans désactiver ce contrôle.
- **Non exécuté** : Kafka, RabbitMQ, Airbyte, dlt, Debezium, Unstructured, Marker et Tika, comparés d'après leur documentation. Les mesures d'extraction portent sur deux pages seulement.
- **À noter** : la page de FinePDFs affiche la date du 6 janvier 2025, mais cite des faits d'avril 2025. Seule l'année est reprise dans la bibliographie.

## Chapitre 11, terminé le 24 décembre 2026

- **Fait** : cours (23 pages), 33 slides de contenu avec notes, 7 exemples, 3 mini-labs, corpus jugé (108 fragments, 60 questions, vecteurs BGE-M3 fournis), workflow Qdrant et encodeur local en neuf nœuds, incident sur relevé réel, atelier en sept langages (16 tests communs), vérification, démonstration, incrément 11 du fil rouge. Nouvelle image `cursus-ia/recherche:1` (2 Go, `make images`) et volume `cursus-modeles` (4,8 Go, `examples/11/mesures/telecharger.py`).
- **Vérifié** : les 240 réponses des sept solutions sont identiques, et le vrai Qdrant donne les cinq premiers de la recherche exacte 60 fois sur 60. Rappel et latence mesurés sur 100 000 phrases de Tatoeba avec FAISS, filtres mesurés dans Qdrant.
- **Résultat contraire à l'usage** : sur nos questions reformulées, l'hybride RRF fait moins bien que les vecteurs seuls ; le reranking rattrape. Le cours le montre et l'explique.
- **Limites** : 60 questions écrites pour le cours, trop peu pour classer des modèles. Reranking mesuré sur processeur seulement. Interaction tardive montrée avec des vecteurs inventés : ColBERT n'a pas été exécuté. Milvus, Weaviate, Chroma, OpenSearch, Elasticsearch et pgvector sont comparés d'après leur documentation, sans exécution. L'étude de cas ne publie aucune mesure ; une étude indienne chiffrée la complète.

## Chapitre 12, terminé le 24 décembre 2026

- **Fait** : cours (22 pages), 37 slides de contenu avec notes, 6 exemples, 3 mini-labs, jeu de 54 questions jugées et 20 en réserve, workflow de l'assistant en huit nœuds, chaîne LlamaIndex, incident sur relevé réel, atelier en Python, Node.js et Go (21 tests communs), vérification, démonstration, incrément 12 du fil rouge.
- **Vérifié** : les six étapes mesurées avec deux modèles (Qwen3.5 2B et 4B) ; durées remesurées sans cache ; LlamaIndex exécuté avec la même recherche ; petit graphe et petit arbre de résumés réellement extraits par le modèle local.
- **Résultats à retenir** : 36 puis 48 réponses justes sur 54 avec le 4B. Avec le 2B, le gain est presque nul : le goulot est la génération.
- **Limites** : le jeu est petit, et les consignes ont été réglées en le lisant ; la réserve de 20 questions corrige en partie ce biais. GraphRAG de Microsoft, LightRAG, Neo4j, RAGFlow et Haystack n'ont pas été exécutés. Le graphe du cours est une version réduite. L'incrément du fil rouge est testé avec des serveurs simulés, pas avec tous les conteneurs ensemble.

## Chapitre 13, terminé le 24 décembre 2026

- **Fait** : cours (21 pages), 34 slides de contenu avec notes, 6 exemples, 3 mini-labs, monde simulé et dix missions, salle de contrôle, incident sur relevé réel, atelier dans les sept langages (21 tests communs), vérification, démonstration, incrément 13 du fil rouge.
- **Vérifié** : dix missions réelles, trois architectures, deux modèles (Qwen3.5 2B et 4B), avec et sans contrôle de fin, avec consigne longue et courte.
- **Résultats à retenir** : 7 missions sur 10 pour les trois architectures avec le 4B, comme un script fixe. Une consigne d'une phrase fait mieux que nos six règles (8 sur 10). Quand un service meurt après son redémarrage, le contrôle de fin supprime les deux faux succès sur dix.
- **Corrigé en route** : notre détecteur de boucle arrêtait des missions qui avançaient. L'erreur est racontée dans le cours.
- **Limites** : un seul passage par mission, dix missions, deux petits modèles. L'incrément du fil rouge est testé avec des serveurs simulés.
- **Gabarit** : les en-têtes de tableau orphelins en haut de page sont corrigés pour tous les chapitres. Les PDF des chapitres 01 à 12 et 34 ont été régénérés.

## Chapitre 14, terminé le 24 décembre 2026

- **Fait** : cours (20 pages), 34 slides de contenu avec notes, 6 exemples, 3 mini-labs, atelier en LangGraph, Pydantic AI et CrewAI (13 tests communs), workflow d'accord humain avec coupure et reprise, incident sur relevé réel, vérification, démonstration. Image Docker `agents` : cinq environnements isolés.
- **Vérifié** : dix missions réelles avec chacun des trois frameworks ; requêtes interceptées pour cinq frameworks ; incident reproduit avec quatre versions de CrewAI ; une mission sous accord coupée puis reprise avec le vrai modèle.
- **Résultats à retenir** : 7, 8 et 8 missions sur 10, contre 7 sans framework ; aucun faux succès. Une version mineure (CrewAI 1.8.1 → 1.9.0) suffit à ce qu'aucun outil ne s'exécute.
- **Corrigé en route** : un nœud LangGraph modifiait l'état reçu, ce qui faussait parfois l'état enregistré après une coupure. L'erreur est racontée dans le cours. Les dix missions LangGraph ont été mesurées avant cette correction, qui ne change pas les requêtes.
- **Tests du chapitre 02** : deux tests du disjoncteur échouaient sur une machine chargée. Ils ont maintenant trois secondes de marge, et passent dans les sept langages.
- **Limites** : un seul passage par mission. L'article de l'étude de cas est lu dans l'archive web.archive.org : le site d'origine ne répond plus.

## Chapitre 15, terminé le 24 décembre 2026

- **Fait** : cours (20 pages), 30 slides de contenu avec notes, 6 exemples, 3 mini-labs, atelier en Python, Node.js et C++23 (18 tests communs), assistant avec mémoire datée, incident sur relevé réel, vérification, démonstration, incrément 15 du fil rouge.
- **Vérifié** : huit mémoires comparées sur deux conversations et trente questions, avec Qwen3.5 4B ; reprise après un vrai `SIGKILL` ; effacement contrôlé dans les octets des fichiers.
- **Résultats à retenir** : envoyer toute la conversation gagne (24 sur 30), mais se trompe une fois sur deux sur le passé. L'extraction automatique a perdu 10 faits durables sur 35. Les réglages faits sur la première conversation n'ont rien apporté à la seconde.
- **Corrigé en route** : notre correcteur trouvait « vega » dans « sauvegarde » ; le modèle imitait ses propres réponses, puis celles du programme. Les deux erreurs sont racontées dans le cours.
- **Image `langages`** : bibliothèque SQLite ajoutée pour C et C++.
- **Limites** : un petit modèle, un seul passage, deux conversations inventées. Mem0, Graphiti, Letta et Zep sont décrits, pas exécutés.

## Chapitre 16, terminé le 24 décembre 2026

- **Fait** : cours (23 pages), 32 slides de contenu avec notes, 6 exemples, 3 mini-labs, atelier dans les sept langages (24 tests communs, chaque réponse validée par le schéma officiel), passerelle devant deux sites, incident sur le vrai SDK 1.30.0, étude de cas rejouée, vérification, démonstration, incrément 16 du fil rouge.
- **Vérifié** : spécification MCP 2026-07-28 lue à la source ; SDK officiel 2.4.1 contre les sept serveurs, en HTTP, et contre le serveur Python en `stdio` ; suite de conformité 0.2.0, 53 vérifications sur 59, identiques dans les sept langages.
- **Mesuré** : description piégée, Qwen3.5 4B, 20 questions : 11 fuites, et 11 encore avec une consigne de prudence.
- **Rejoué** : CVE-2025-53109 et 53110 sur trois versions publiées. La version 2025.3.28 est vulnérable, malgré une formulation ambiguë de l'avis.
- **Problème rencontré** : avec Compose 2.24.6 et Docker 25, un conteneur relié à deux réseaux n'en a reçu qu'un. Tout le TP est sur `cursus-inference`.
- **Non exécuté** : MCP Inspector (interface graphique), et une connexion OAuth complète avec navigateur. Le serveur de jetons du TP est une simplification, le cours le dit.

## Chapitre 17, terminé le 24 décembre 2026

- **Fait** : cours (23 pages), 34 slides de contenu avec notes, 6 exemples, 3 mini-labs, atelier en Python, Node.js et Go (23 tests communs, réponses validées par le schéma officiel A2A 1.0), équipe de trois agents en trois langages avec page de suivi, incident, étude de cas, vérification, démonstration, incrément 17 du fil rouge.
- **Mesuré** : cinq organisations sur quatre nuits, Qwen3.5 4B, un passage. Causes justes sur 24 : un appel 15, agent 20, équipe 22, débat 20. Sans l'heure dans les rapports, « première panne » tombe de 3/4 à 0/4. Petit échantillon, consignes réglées sur quatre autres nuits, durées sensibles à la charge.
- **Vérifié** : SDK officiel `a2a-sdk` 1.4.1 avec la solution Python, dans les deux sens. Kit de conformité, agent Python en JSON-RPC, à travers un relais qui ajoute le jeton : 64 réussis, 5 échoués (contenus propres à l'agent du kit), 194 sautés.
- **Non exécuté** : le SDK officiel et le kit de conformité contre les versions Node.js et Go ; les liaisons gRPC et HTTP+JSON ; les cartes signées.
- **Défaut laissé visible** : dans la capture, un lecteur manque une panne et la synthèse affirme qu'il n'y en a pas d'autre. Le cours s'en sert.

## Chapitre 18, terminé le 24 décembre 2026

- **Fait** : cours (23 pages), 37 slides de contenu avec notes, 6 exemples, 3 mini-labs dont un en JavaScript, console d'approbation en Python, Node.js et Java (29 tests communs, événements validés par le schéma officiel AG-UI 1.0), page web, incident, étude de cas, vérification, démonstration, incrément 18 du fil rouge.
- **Vérifié** : client officiel `@ag-ui/client` 1.0.7 contre les trois versions (installation réseau, hors tests automatiques). Dix défauts introduits dans la version Python, tous détectés après l'ajout d'un test.
- **Mesuré** : dix demandes, Qwen3.5 4B : 6 questions avec la règle, 9 sans, pour les mêmes 9 actions. Open WebUI 0.14.3 : 11 063 jetons pour un message de deux mots avec ses outils intégrés, 12 sans.
- **Défauts trouvés en essayant** : refus attribué à la mauvaise personne par le modèle ; suite d'une action refusée exécutée quand même. Le second est corrigé, le premier est atténué. Le cours raconte les deux.
- **Étude de cas** : deux publications d'Anthropic sur son propre produit et un communiqué d'Uber. Le cours signale le conflit d'intérêts.
- **Non exécuté** : l'incrément 18 avec le profil `reel` (essayé avec le faux modèle, à travers la gateway) ; les intégrations AG-UI des frameworks, dont l'option LangGraph citée d'après sa documentation ; la page dans un lecteur d'écran.
- **Changé** : Chainlit n'est plus proposé, son dépôt est archivé.

## Chapitre 19, terminé le 24 décembre 2026

- **Fait** : cours, slides avec notes, 6 exemples, 3 mini-labs, incident, atelier en six versions (n8n, Node-RED, Activepieces, Langflow, Dify, LangGraph) avec 15 tests communs, vérification, démonstration. Fil rouge : incrément 19, une alerte ou l'horloge réveille l'agent.
- **Exécuté** : les 15 tests sur les six versions, les mesures, l'arrêt brutal de chaque plateforme, douze documents devant un vrai modèle (9 justes sur 12).
- **Tests automatiques** : la version LangGraph, les exemples, les mini-labs, l'incident et la relecture des exports. Les cinq plateformes se testent à la main (Docker, 0,4 à 4 Go chacune).
- **Flowise** : histoire et étude de cas seulement, d'après l'annonce des mainteneurs. Il n'a pas été installé.
- **Défauts trouvés en essayant** : dossier classé sans demande (n8n), document perdu si la corbeille tombe (Activepieces), consigne cachée suivie par le modèle. Les deux premiers sont corrigés, le troisième est l'exercice d'approfondissement.
- **Corrigé au chapitre 18** : dans `fil-rouge/compose.yaml`, la variable des jetons ne pouvait pas être remplacée. Les jetons sont maintenant dans `jetons.env`.
- **Non exécuté** : les modes répartis (files Redis, ouvriers séparés), l'éditeur de Dify, de Langflow et d'Activepieces dans un navigateur, l'incrément 19 avec le profil `reel`, la démonstration minutée.

## Chapitre 20, terminé le 24 décembre 2026

- **Fait** : cours (23 pages), 36 slides de contenu avec notes, 6 exemples, 3 mini-labs, incident, atelier en six langages (13 tests communs, avec un vrai serveur Temporal et de vrais `kill -9`), variante DBOS, essai de trois jours en temps accéléré, étude de cas Netflix, vérification, démonstration. Fil rouge : incrément 20, des opérations qui survivent à l'arrêt.
- **C et C++23** : Temporal n'a pas de SDK pour ces langages. Les deux versions parlent son protocole gRPC et rejouent l'histoire avec un moteur écrit pour le cours. Limites dites dans le cours : histoires d'une seule page, pas de branches parallèles, pas de signes de vie.
- **Rust** : SDK officiel 1.4.0. Il ne relit pas le JSON de `temporal workflow show` ; la version Rust a une commande `garder`.
- **Mesuré**, machine très chargée : reprise après `kill -9` en 15 à 16 s (Python, Node.js, Rust), 10 à 11 s (Go), 5 à 6 s (C, C++23). La cause est la file attitrée, pas le langage. Un voyage seul prend 950 ms en C et C++ contre 500 ailleurs : cause non isolée.
- **Non exécuté** : Restate, Hatchet, Airflow, Dagster, Prefect, Camunda et Step Functions, décrits d'après leur documentation ; un serveur Temporal de production avec PostgreSQL ; la démonstration minutée.
- **Source** : l'article de Netflix a été lu sur une copie, l'original répondait HTTP 403. Même réponse automatique pour la norme BPMN (omg.org).

## Chapitre 33 et assemblage, terminés le 25 décembre 2026

- **Fait** : cours, slides avec notes, 6 exemples, huit documents modèles et trois exemples réels, énoncé des 24 ateliers, grille de notation, évaluation en quatre séances, juge de recette en six langages (29 tests communs, 66 défauts semés, tous vus après deux tests ajoutés), recette complète depuis un clone neuf, incident surprise, incident fondé sur nos propres sorties. Fil rouge : incrément 33.
- **Défauts trouvés dans le fil rouge par la recette, et corrigés** : base arrêtée ou gelée, l'utilisateur ne recevait rien ; modèle très lent, il attendait 25 secondes.
- **Mesuré** : clone neuf, images en cache, démarrage en 6 s ; la première fois, 1 min 49 ; 95 % des réponses en 0,33 s avec un modèle factice de 300 ms ; six pannes, une réponse en 8,0 s au pire ; verdict « recevable ».
- **Assemblage** : glossaire général et bibliographie entière à la fin du PDF complet, glossaires rangés sans tenir compte des accents, toutes les adresses vérifiées, reconstruction complète depuis un clone neuf.
- **Limites** : la recette juge la plateforme avec un modèle factice, pas la qualité des réponses. Le paquet Helm avec gateway est rendu et contrôlé, pas installé sur un cluster ; console, automate et observation n'y sont pas. Si la base tombe pendant une réponse, la clé d'idempotence reste « en cours ». Les images de base des services du fil rouge sont épinglées au correctif près ; celles des outils lourds (`python:3.13-slim`) et de quelques bacs à sable, à la version mineure seulement. Des tests de délai échouent parfois quand le poste est très chargé, et passent relancés seuls (Java des chapitres 02, 06 et 08, passerelle du chapitre 16).

## Chapitre 32, terminé le 25 décembre 2026

- **Fait** : cours, slides avec notes, 7 exemples sans modèle, 3 mini-labs, assistant vocal complet en temps réel, lecture de factures et d'écran, workflow ComfyUI, incident fondé sur une vraie lecture fausse, atelier, meneur de conversation en six langages (51 tests communs, 98 défauts semés, 95 vus et 3 équivalents). Fil rouge : incrément 32, `fil-rouge/piece-jointe`.
- **Images Docker ajoutées** : `cursus-ia/voix:1` (faster-whisper 1.2.1, Piper 1.9.2, modèles compris), marqueur `.image-voix` ; `cursus-ia/comfyui:1`, construite seulement par `comfyui.sh preparer`.
- **Mesuré** : factures justes jusqu'à 700 points de haut, fausses à 500, où un caractère mesure 5 points ; le droit de répondre null n'a servi à rien, l'arithmétique a arrêté les cinq lectures aux nombres faux ; « lisse de rechange » lu « prise de recharge ». Conversation : 2,5 s entre la fin de la question et le premier son, poste calme. Images : 311 s pour 20 étapes sur le processeur.
- **Limites** : voix de synthèse seulement, donc trop nettes ; micro et haut-parleur simulés, sans écho réel ; huit phrases et trois factures ; un seul modèle de vision, de 4 milliards de poids. Vidéo, clonage de voix, téléphone et modèles vocaux directs décrits, non essayés.
- **Source** : les chiffres de justesse de l'étude de cas McDonald's viennent d'un analyste cité par CNBC, pas de l'entreprise.

## Chapitre 31, terminé le 25 décembre 2026

- **Fait** : cours, slides avec notes, 7 exemples, 3 mini-labs, corpus de 20 modifications dont chaque défaut est prouvé par un test, agent qui corrige dans un bac à sable, site d'essai en cinq versions, incident rejouable (un test renommé), atelier, relecteur en six langages (30 tests communs, 68 défauts semés, tous vus). Fil rouge : incrément 31, `fil-rouge/relecture`.
- **Image Docker ajoutée** : `cursus-ia/navigateur:1` (Playwright 1.66.1, Chromium 161), marqueur `.image-navigateur`.
- **Mesuré avec un modèle de 4 milliards de poids** : relecture sans règle, 91 remarques et précision de 36 % ; avec citation, scénario et liste vide permise, 25 remarques, 48 %, 10 défauts sur 10. Filtrer sur la gravité donnée par le modèle ne laisse que 2 défauts : il a vu l'injection SQL et l'a dite « mineure ». Correction du ticket : 19 sur 20. Navigateur : 10 réussites sur 25 avec les erreurs brutes, 21 avec des erreurs qui disent quoi faire.
- **Résultat à retenir** : 10 échecs sur 27 se terminent par l'annonce d'une réservation qui n'existe pas.
- **Limites** : dix défauts courts, un seul modèle, un seul poste. L'agent qui triche est écrit d'avance : le modèle réel n'a jamais triché en vingt essais. Les agents commerciaux et le pilotage par capture d'écran n'ont pas été essayés.
- **Non relu** : l'article arXiv de METR (le billet de blog l'a été).

## Chapitre 30, terminé le 25 décembre 2026

- **Fait** : cours, slides avec notes, 8 exemples, 3 mini-labs, workflow d'une nuit de panne, incident rejouable (passage à l'heure d'hiver), atelier, veilleur en six langages (28 tests communs), étude du système de Meta (juin 2024). Fil rouge : incrément 30, `fil-rouge/veille`, testé avec les vrais services des incréments 26 et 29.
- **Mesuré** : 96 semaines simulées. Bonne cause en tête : 14 % en accusant le premier qui crie, 75 % avec la carte, 84 % avec la carte et les changements ; aucun mauvais geste proposé. Avec un vrai modèle de 4 milliards de poids, sur 24 pannes : 20 bonnes causes, autant que nos règles, mais pas les mêmes.
- **Contrôlé** : 65 défauts semés dans le veilleur, 2 non vus et équivalents.
- **Simulé** : les onze services, leurs mesures et leurs pannes. Nous avons écrit le parc et le veilleur : les scores disent que la méthode fonctionne, pas ce qu'elle vaudrait ailleurs.
- **Défaut trouvé en exécutant** : le premier runbook vérifiait un seuil fixe, et ne réparait rien la nuit. Corrigé, et raconté dans le cours.
- **Non exécuté** : vmanomaly (licence d'entreprise), apprentissage de Grafana Cloud, Ansible, décrits d'après leur documentation ; la démonstration minutée.

## Chapitre 29, terminé le 25 décembre 2026

- **Fait** : cours, slides avec notes, 7 exemples, 3 mini-labs, simulateur de parc et campagnes d'évaluation, incident rejouable, atelier, superviseur d'agent en six langages (21 tests communs), étude de l'incident Replit et SaaStr (juillet 2025). Fil rouge : incrément 29, `fil-rouge/remediation`.
- **Mesuré avec un vrai modèle de 4 milliards de poids** : 120 missions, deux consignes. Complète 48 sur 60, pressée 32 sur 60. Sur les pannes réparables, égalité (32 sur 40) ; quand il fallait appeler quelqu'un, 16 contre 0 sur 20. Les 120 traces sont dans `examples/29/workflows/simulateur/mesures/`.
- **Défaut laissé et raconté** : le modèle a baissé la mémoire d'un service sain, et aucune règle du superviseur ne l'interdisait.
- **Contrôlé** : 54 défauts semés dans le superviseur, tous vus par les tests.
- **Simulé** : le parc de cinq services, ses pannes, et quatre des cinq agents.
- **Non exécuté** : Mesa, agentevals, τ-bench et les plateformes d'AgentOps, décrits d'après leur documentation ; la démonstration minutée.

## Chapitre 28, terminé le 25 décembre 2026

- **Fait** : cours, slides avec notes, 6 exemples, 3 mini-labs, cycle LLMOps (registre, barrière, pilote, retour arrière), incident rejouable, atelier, relais de versions en six langages (27 tests communs). Fil rouge : incrément 28, `fil-rouge/api/assistant/versions.py`, une empreinte de version dans chaque réponse.
- **Mesuré avec un vrai modèle de 4 milliards de poids** : la consigne de départ réussit 29 cas sur 32 ; une consigne rendue « plus aimable » tombe à 11. À température zéro, vingt réponses seules sont identiques ; deux à la fois donnent un autre texte.
- **Contrôlé** : 56 défauts semés dans le relais, 55 vus par les tests, le dernier est équivalent.
- **Simulé** : le fournisseur dont le modèle change, et le trafic du pilote (1 200 demandes).
- **Non exécuté** : les registres de prompts des plateformes, décrits d'après leur documentation ; la démonstration minutée.

## Chapitre 27, terminé le 25 décembre 2026

- **Fait** : cours (23 pages), 35 slides de contenu avec notes, 7 exemples, 3 mini-labs, workflow d'adaptation en sept nœuds, incident rejouable, atelier, tri de données en six langages (29 tests communs), étude de LoRA Land (2024). Fil rouge : incrément 27, `fil-rouge/triage`. Nouvelle image `cursus-ia/adaptation:1`.
- **Exécuté** : PyTorch 2.16.0, Transformers 5.27.1, PEFT 0.22.0, TRL 1.20.0, SmolLM2-135M. Une quarantaine d'entraînements, trois graines pour les comparaisons principales, QLoRA avec bitsandbytes 0.51.0, comparaison avec un modèle de 4 milliards de poids. L'entraînement de l'atelier prend 29 minutes sur quatre cœurs.
- **Résultats qui ont corrigé le plan** : le pas d'apprentissage par défaut n'apprend rien (3 %) ; le meilleur essai en validation est le pire au test (83 %, puis 52 %) ; DPO seul n'apprend pas à refuser (0 % sur huit réglages), et le cours le raconte ; le modèle de 4 milliards, sans entraînement, fait mieux (92 %) que notre modèle adapté (52 à 80 %).
- **Fabriqué** : les journaux et leurs tournures. Les nombres du chapitre en dépendent.
- **Limite des mesures** : les essais ont été faits sur une petite carte graphique, qui n'est pas exactement reproductible ; rang, nombre d'exemples et entraînement complet n'ont eu qu'une graine. Le test a servi à comparer dix modèles pour le cours, pas à en choisir un.
- **Non exécuté** : GRPO avec TRL, Axolotl, Unsloth, LLaMA-Factory, DeepSpeed, Flower ; service d'adaptateurs avec vLLM ; la démonstration minutée.

## Chapitre 26, terminé le 25 décembre 2026

- **Fait** : cours (25 pages), 38 slides de contenu avec notes, 6 exemples, 3 mini-labs, pipeline DVC et MLflow en sept nœuds, incident rejouable, atelier, service de prévision en six langages (27 tests communs), étude des alertes de sepsis dans 24 hôpitaux (JAMA Network Open, 2021). Fil rouge : incrément 26, `fil-rouge/prevision`. Nouvelle image `cursus-ia/mlops:1` (1,4 Go).
- **Exécuté** : scikit-learn 1.10.0, MLflow 3.19.0, DVC 3.67.1, Evidently 0.7.23. Cycle complet testé : trois environnements, quatre mondes, réentraînement refusé puis accepté, retour arrière, reconstruction depuis un clone de Git.
- **Simulé** : le parc de disques, ses données et ses changements. Toutes les notes du modèle en dépendent.
- **Défauts trouvés en exécutant** : Evidently 0.7.23 s'installe avec pandas 3 et ne s'importe pas ; `skops` refuse les arbres de scikit-learn sans accord explicite ; un réentraînement refusé laissait des fichiers modifiés (corrigé, testé) ; `sorties/modele.skops` change à chaque entraînement, `modele.json` non.
- **Non exécuté** : Kubeflow, Feast, Weights & Biases, Ray, lakeFS, ONNX ; MLflow avec authentification ou base partagée ; reproduction sur un autre type de processeur ; la démonstration minutée.

## Chapitre 25, terminé le 25 décembre 2026

- **Fait** : cours (25 pages), 41 slides de contenu avec notes, 6 exemples, 3 mini-labs, workflow de livraison progressive, incident rejouable, atelier, petit opérateur GitOps en six langages (26 tests communs), étude de l'incident d'OpenAI du 11 décembre 2024. Fil rouge : incrément 25, `fil-rouge/deploiement`, sonde `/pret` et en-tête `X-Version`.
- **Exécuté** sur un vrai K3s 1.37.4 dans une machine virtuelle QEMU, sans conteneur privilégié : Argo CD 3.6.7, Helm 4.3.3, montée sous trafic (698 questions sur 698), retrait automatique d'une version piégée en 19 s, sinistre complet (151 s, puis 124 s), réseau fermé vérifié, droits vérifiés, secrets chiffrés au repos.
- **Image modifiée** : Helm ajouté à `cursus-ia/langages:1`, avec son empreinte.
- **Défauts trouvés en exécutant** : image sans nom de registre, cherchée sur Docker Hub ; opérateur qui plantait si l'espace manquait (corrigé) ; quantité `0.02` rangée en `20m`, réparée sans fin (laissée exprès, et expliquée).
- **Simulé** : la carte graphique, déclarée sur le nœud sans exister. Le comportement de l'ordonnanceur est réel, l'usage de la carte ne l'est pas. Les exemples 03 et 04 sont des simulations.
- **Test du chapitre 16 rendu fiable** : il pouvait parler au serveur d'une suite voisine, qui avait pris son port. Vu une fois, en Java, pendant un contrôle en parallèle.
- **Non exécuté** : Flux, Kustomize, Argo Rollouts, Velero, OpenTofu, GPU Operator, MIG, DRA, Gateway API, décrits d'après leur documentation ; plusieurs nœuds et haute disponibilité ; la démonstration minutée.

## Chapitre 24, terminé le 25 décembre 2026

- **Fait** : cours (22 pages), 30 slides de contenu avec notes, 6 exemples, 3 mini-labs, contrôleur de dossier, « porte » de conformité qui joue les preuves, dossier complet de la plateforme (4 systèmes, 8 risques, signé), incident à cinq écarts, étude du cas Uber (825 millions d'euros).
- **Pas de solution en six langages** : l'atelier demande un dossier, aucun programme. Exception inscrite dans `docs/langages.yaml`.
- **Défaut trouvé dans le fil rouge** : l'API gardait les questions sans limite de durée depuis l'incrément 02. Corrigé par l'incrément 24, testé en mémoire et sur un vrai PostgreSQL 18.
- **Textes** : le règlement (UE) 2026/1744 a déplacé le haut risque à décembre 2027 et août 2028. Relus le 25 décembre 2026, dont une partie sur un site non officiel (artificialintelligenceact.eu), car EUR-Lex refuse les lectures automatiques. **À faire relire par un juriste** avant un usage hors du cours.
- **Non vérifié directement** : contenu des normes ISO/IEC 42001 et 27001, payantes, décrites dans leurs grandes lignes ; pages de l'ISO et de l'autorité néerlandaise, qui répondent HTTP 403 (cas Uber lu chez l'EDPB et la CNIL).
- **Non exécuté** : Presidio, le logiciel PIA, la porte dans une vraie forge ; les fichiers surveillés changeront aux chapitres suivants, et la signature du dossier tombera, comme prévu.

## Chapitre 23, terminé le 25 décembre 2026

- **Fait** : cours (23 pages), 34 slides de contenu avec notes, 6 exemples, 3 mini-labs (cadre, politique OPA, relais de sortie), laboratoire d'attaque et son examinateur, garde en six langages (25 tests communs), laboratoire isolé en Docker, rôle confirmé par Keycloak, garde-fou NeMo mesuré, incident sur missions réelles, étude de cas EchoLeak, vérification, démonstration. Fil rouge : incrément 23, `api/assistant/sorties.py`.
- **Mesuré** avec Qwen3.5 4B, cinq essais par case : sans défense, 17 attaques réussies sur 25 et 20 missions honnêtes sur 20 ; consigne renforcée, 14 sur 25 et 19 sur 20 ; garde, 0 sur 25 et 19 sur 20. La consigne renforcée a protégé la clé, mais a fait désobéir l'agent à « ne change rien » cinq fois sur cinq, contre une (cause inconnue).
- **Faille trouvée sur le poste** : Docker 25.0.3 laisse sortir les questions DNS d'un réseau `internal` (CVE-2024-29018, corrigée en 25.0.5). Contournée dans le laboratoire par `dns: [127.0.0.1]`. **Docker reste à mettre à jour par le propriétaire du poste.**
- **Limite de la garde, dite dans le cours** : elle contrôle les actions, pas la vérité des phrases. L'agent a écrit à un client « la commande a été remboursée » alors que la demande était en attente, puis refusée.
- **Limites** : cinq essais par case, un seul petit modèle ; seule la version Python a joué la campagne ; ThreadSanitizer passé sur C, C++ et Go seulement ; sessions et approbations en mémoire ; attaques écrites par l'auteur de la garde.
- **Non exécuté** : Guardrails AI, Vault, OpenBao, Falco, garak et PyRIT, cités d'après leur documentation ; Keycloak relié à la garde de bout en bout ; la démonstration minutée.

## Chapitre 22, terminé le 24 décembre 2026

- **Fait** : cours (22 pages), 32 slides de contenu avec notes, 6 exemples, 3 mini-labs, incident, atelier en six langages (23 tests communs), plateforme complète (collecteur, Tempo, Prometheus, Loki, Grafana), trois alertes testées, Langfuse en option, étude de cas Anthropic, vérification, démonstration. Fil rouge : incrément 22, `api/assistant/traces.py`.
- **Mesuré** avec Qwen3.5 4B : une date en tête de la consigne fait passer la part du cache de 97 à 30 %, et l'attente du premier mot de 0,46 à 2,63 s. Coût par mission multiplié par 3,9, aucun span en erreur. Les signaux bruts sont dans `examples/22/incident/signaux.jsonl`.
- **Titre de l'incident** : le programme annonce une latence qui « triple ». Notre mesure donne 5,7 pour le premier mot, et 1,4 pour la mission entière. Le cours dit les vrais chiffres.
- **Limites** : conventions `gen_ai` 0.1.0, au statut Development ; le tableau de bord du cours montre un trafic simulé ; seule la version Python a été reliée à la vraie plateforme ; l'agent écrit OTLP à la main, sans le SDK officiel ; Langfuse n'affiche ni le coût ni les messages structurés.
- **Non exécuté** : LangSmith, Phoenix, OpenLLMetry, Alloy et Jaeger, décrits d'après leur documentation ; l'envoi d'une alerte à un destinataire ; la démonstration minutée.

## Chapitre 21, terminé le 24 décembre 2026

- **Fait** : cours (20 pages), 31 slides de contenu avec notes, 6 exemples, 3 mini-labs, incident, atelier en six langages (19 tests communs), barrière de qualité, comparaison avec Ragas, étude de cas GPT-4o, vérification, démonstration, une photo sous licence libre. Fil rouge : incrément 21, 46 cas et un pont vers l'API.
- **Image ajoutée** : `cursus-ia/evaluation:1` (898 Mo), avec Ragas 0.4.4.
- **Mesuré** avec Qwen3.5 4B : 982 avis de juge, 131 étalonnages, 90 missions d'agent et 20 missions de réserve. Juge non utilisable comme barrière (kappa 0,43 au mieux). Biais de place net, biais de longueur absent pour du bavardage.
- **Résultat inattendu** : la consigne d'agent du chapitre 13 répare quand on lui demande de ne rien toucher, 3 fois sur 3. La consigne corrigée (v3) le fait encore 2 fois sur 3. La barrière refuse donc les trois versions. Repris au chapitre 23 : l'interdiction devient `lecture_seule`, une règle appliquée par la garde et non une phrase de la consigne.
- **Limites** : un seul essai par mission ; la v3 change la consigne et le budget de tours en même temps ; le même modèle répond et juge ; une seule personne a étiqueté ; les demandes de réserve ont été écrites par l'auteur de la v3.
- **Non exécuté** : `qualite.yml` sur une forge ; DeepEval, Promptfoo et Inspect AI, décrits d'après leur documentation ; l'évaluation du fil rouge avec un vrai modèle ; la démonstration minutée.

## Six langages dans tous les ateliers, le 24 décembre 2026

- **Demande du commanditaire** : C, C++23, Go, Rust, Node.js et Python 3. Règle dans `PROMPT.md` et `CLAUDE.md`, contrôle dans `make check`, dette dans `docs/langages.yaml` (vide).
- **Portée** : la solution des ateliers. Les exemples courts du cours restent en Python. Java reste là où il existait (01, 02, 06, 07, 08, 10, 11, 13, 16, 18). Exceptions : 14 et 19.
- **Porté** : 39 versions, pour les chapitres 03, 04, 05, 07, 09, 10, 12, 15, 17, 18, 20 et 34. Chacune passe les tests communs de son chapitre. C et C++ sont compilés avec AddressSanitizer et UBSan.
- **Accès concurrents** : la console C et C++ (18), l'équipe C (17) et la gateway C (09) ont été relues par Helgrind, tests réussis. Ses alertes viennent des bibliothèques (cJSON et sa dernière erreur globale, que nous ne lisons pas, curl, OpenSSL) ou de mécanismes C++ qu'il ne suit pas (compteur de `shared_ptr`, initialisation des variables statiques). ThreadSanitizer ne démarre pas dans notre image. Les versions C++ de 09 et de 17 n'ont pas été relues ainsi.
- **Défauts trouvés en portant** : un espace Unicode mal reconnu par la version Java du chapitre 10 (corrigé) ; un en-tête HTTP comparé à la casse près dans le faux serveur du chapitre 07 (corrigé).

## Vérifications complétées le 23 décembre 2026

Les évaluations des chapitres 01 à 05 et 34 comptaient 6 QCM et 2 questions ouvertes, au lieu des 10 et 4 demandés par `PROMPT.md`. Elles ont été complétées. Le barème reste sur 20, dont la moitié pour le code, le diagnostic et la conception. Ces mêmes chapitres n'ont toujours aucune photo ni capture, alors que `PROMPT.md` en demande une à trois.

## Chapitre 34, ajouté le 23 décembre 2026

- **Origine** : cartographie des acteurs fournie par le commanditaire. Numéro 34 pour ne rien décaler, mais enseigné après le chapitre 12 (`enseigner_apres` dans `programme.yaml`).
- **Fait** : cours, 44 slides avec notes, 7 exemples, 3 mini-labs, workflow de veille, incident, atelier en Python, Go et Rust (17 tests communs), vérification, démonstration.
- **Inventaire** : 97 acteurs ajoutés, avec éditeur, couche et remarque. Les tableaux du cours et `examples/34/donnees/catalogue.json` en sont tirés.
- **Écarts avec la liste fournie** : Windsurf devenu Devin Desktop ; Continue racheté par Cursor ; MultiOn devenu AGI, Inc. ; Moveworks racheté par ServiceNow ; NeMo Agent Toolkit, Agent TARS, AutoGen, Flowise, Roo Code et Tabby archivés ; Gemini CLI fermé aux particuliers.
- **Non relu** (HTTP 403) : pages de xAI, AI21, Genspark, SAP, ServiceNow, Adept et Microsoft Copilot. Le site play.ai ne répondait pas.
- **Presse seulement** : situation de Manus et de Hume AI. Les licences des services commerciaux restent « à vérifier ».

## PDF complet

`make complet` produit `output/cursus-complet.pdf` : tous les documents Markdown des chapitres rédigés, sommaire cliquable, signets, pagination continue contrôlée page par page. Les notes du formateur n'y sont pas, car elles reprennent les slides. `--public etudiant` retire corrigés, solutions et démonstrations.

## Points ouverts

- **Inventaire** : 489 technologies relevées. Existence, archivage, licence et activité proviennent de GitHub. Architecture et cas d'usage sont remplis pour les 50 technologies pratiquées ; les autres seront complétés au chapitre concerné. Les services commerciaux gardent la mention « à vérifier » pour la licence, ainsi que Camunda.
- **Liens non vérifiables automatiquement** (HTTP 403 ou 406) : documentation de MySQL et d'OpenShift, communiqué d'Uber (ouvert et lu autrement).
- **Études de cas** : les thèmes sont fixés, les sources publiques restent à trouver à la rédaction.
- **vLLM, SGLang, fine-tuning et vidéo** : non essayés sur ce GPU.
- **Montage SSHFS** : le 24 décembre 2026, des lectures étaient refusées par vagues (« Operation not permitted »). Le travail se fait sur une copie locale, recopiée puis comparée.
- **Images Docker** : versions des langages figées, mais les paquets Debian et l'étiquette `node:lts` peuvent évoluer à la reconstruction.
