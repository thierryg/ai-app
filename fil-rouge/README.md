# Fil rouge

Plateforme d'automatisation et d'administration Linux assistée par IA, construite de chapitre en chapitre.
La progression est décrite dans `PROMPT.md`, section 7.

## Incrément 01 : le socle

Un serveur de modèle joignable à la même adresse, qu'il soit factice ou réel.

```bash
docker compose --profile test up -d --wait
curl http://127.0.0.1:11600/v1/models
docker compose --profile test down
```

Avec un vrai modèle : `--profile reel`, puis `docker compose --profile reel exec ollama ollama pull qwen3.5:2b`.

## Incrément 02 : l'API

Dossier `api` : une API hexagonale devant le modèle, avec un contrat OpenAPI, des clés d'idempotence et une base PostgreSQL facultative.

- `assistant/domaine.py` : les règles, sans HTTP ni SQL ;
- `assistant/adaptateurs.py` : le modèle et les dépôts ;
- `assistant/web.py` : la traduction vers HTTP ;
- `openapi.yaml` : le contrat.

Les tests se lancent avec `python3 scripts/tester_exemples.py`. Le lancement complet, avec PostgreSQL, est décrit dans `docs/chapters/02/cours.md`, section « Workflow complet ».

## Incrément 03 : la livraison

Dossier `livraison` : le pipeline qui contrôle, construit, teste, signe et déploie l'API.

- `.forgejo/workflows/livraison.yaml` : les cinq tâches ;
- `deployer.py` : essai de l'image, déploiement par paliers, retour arrière ;
- `ruff.toml` : règles d'analyse statique.

Il s'exécute dans l'usine locale de `examples/03/workflows/usine`, qui démarre un conteneur privilégié : lisez son `README.md` d'abord.

## Incrément 06 : la réponse au fil de l'eau

La même adresse répond en flux si le client le demande. Une seule clé, une seule génération, dans les deux modes.

```bash
curl -N http://127.0.0.1:8000/v1/questions -H "Accept: text/event-stream" \
  -H "Idempotency-Key: essai-0001" -H "Content-Type: application/json" \
  -d '{"question": "À quoi sert un journal système ?"}'
```

Le flux se termine toujours par un événement `fin` ou `erreur`. Si le lecteur part, la génération s'arrête et la clé est libérée.

## Incrément 08 : des outils en lecture seule

`assistant/outils.py` ajoute trois outils : lister les journaux, en lire la fin, donner l'état d'un service. Ils n'existent que si `JOURNAUX` est défini.

```bash
cd fil-rouge/api
LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0 SERVICES=web,base,file \
  JOURNAUX=../../examples/08/donnees/journaux SONDE=$PWD/../../examples/08/donnees/sonde.sh \
  python3 -m assistant.web
```

La boucle s'arrête après six tours, ou au troisième appel identique. En mode flux, la réponse arrive d'un seul bloc.

## Incrément 09 : la gateway

L'application ne connaît plus que l'alias `assistant`. La gateway du chapitre 09 choisit le modèle, compte la dépense et refuse au-delà du budget du jour.

```bash
cd fil-rouge
docker compose --profile test up -d --build --wait       # ou --profile reel
cd api
LLM_BASE_URL=http://127.0.0.1:8100/v1 LLM_MODEL=assistant LLM_API_KEY=cle-fil-rouge-locale python3 -m assistant.web
curl -s http://127.0.0.1:8100/couts -H "Authorization: Bearer cle-fil-rouge-locale"
```

`cle-fil-rouge-locale` est une clé d'exercice, valable sur votre poste seulement. Pour la changer, remplacez son empreinte SHA-256 dans `gateway/config.json`. Les prix du modèle local y sont une **estimation** : ils servent à suivre l'usage, pas à payer.

## Incrément 10 : la base documentaire

Les documents de l'entreprise deviennent des fragments datés, contrôlés et reliés à leur source. Le programme est celui de l'atelier 10.

```bash
cd fil-rouge
docker compose --profile connaissances run --rm --build ingestion
docker compose --profile connaissances run --rm ingestion python3 -c "print(open('/base/quarantaine.jsonl').read())"
```

Relancez la première commande : le résultat est le même, octet pour octet. L'assistant ne lit pas encore ces fragments.

## Incrément 11 : la recherche hybride

Le service `recherche` interroge les fragments par les mots et par le sens. Le profil enchaîne tout seul l'ingestion, l'indexation et le service. Il faut l'image `cursus-ia/recherche:1` et les modèles du volume `cursus-modeles` (chapitre 11).

```bash
cd fil-rouge
docker compose --profile connaissances up -d --build
curl -sG http://127.0.0.1:8111/recherche -H "Authorization: Bearer cle-fil-rouge-locale" \
  --data-urlencode "q=On m'a volé mon ordinateur"
```

Le jeton fixe les équipes dont on voit les documents. Ceux des ressources humaines n'apparaissent pas ici : c'est voulu. L'assistant utilise ce service depuis l'incrément 12.

## Incrément 12 : des réponses avec leurs preuves

L'assistant cherche d'abord dans les documents, puis répond. Chaque extrait cité est vérifié mot pour mot par un programme. Sans preuve, il dit qu'il n'a pas trouvé.

```bash
cd fil-rouge
docker compose --profile reel --profile connaissances up -d --build
cd api
export LLM_BASE_URL=http://127.0.0.1:8100/v1 LLM_MODEL=assistant LLM_API_KEY=cle-fil-rouge-locale
export RECHERCHE_URL=http://127.0.0.1:8111 RECHERCHE_JETON=cle-fil-rouge-locale
python3 -m assistant.web
```

Sans `RECHERCHE_URL`, l'assistant répond comme avant. Le domaine n'a pas changé : `ModeleAvecDocuments` a la même interface qu'un modèle simple. Les tests sont dans `api/test_documents.py`.

## Incrément 13 : un agent borné

Avec `AGENT=1`, l'assistant choisit lui-même entre les documents et les outils système. Il a dix tours et deux minutes. Sa réponse doit citer des extraits réellement rendus par un outil, sinon le programme la refuse.

```bash
cd fil-rouge/api                                    # après les variables de l'incrément 12
export AGENT=1 SERVICES=web,base,file JOURNAUX=../../examples/08/donnees/journaux
export SONDE=$PWD/../../examples/08/donnees/sonde.sh
python3 -m assistant.web
```

Chaque étape s'écrit sur la sortie d'erreur, une ligne JSON par étape, sans le contenu lu. Tous les outils sont en lecture seule : cet agent explique, il ne répare pas. Les tests sont dans `api/test_agent.py`.

## Incrément 15 : des souvenirs, sur demande

Avec `SOUVENIRS=fichier.sqlite`, l'assistant retient ce qu'on lui **demande** de retenir. Il ne devine rien : au chapitre 15, l'extraction automatique a perdu dix faits sur trente-cinq.

```bash
export SOUVENIRS=/tmp/souvenirs.sqlite              # avant de lancer l'API
curl -s http://127.0.0.1:8000/v1/souvenirs -d '{"sujet": "serveur principal", "valeur": "vega"}'
curl -s http://127.0.0.1:8000/v1/souvenirs          # tout ce qu'il sait, avec les dates
curl -s -X DELETE http://127.0.0.1:8000/v1/souvenirs
```

Une nouvelle valeur ferme l'ancienne, sans la détruire. L'effacement remplit les octets de zéros. Il n'y a qu'un carnet par installation : la séparation entre personnes viendra avec les comptes. Les tests sont dans `api/test_souvenirs.py`.

## Incrément 16 : les mêmes outils, pour tous les hôtes

Jusqu'ici, seul notre assistant savait lire nos journaux. `assistant/mcp.py` offre les trois mêmes outils à n'importe quel hôte MCP : un éditeur, un autre agent, une application de bureau.

```bash
JOURNAUX=/var/log/demo SERVICES=web,base python3 -m assistant.mcp     # depuis fil-rouge/api
```

Le programme parle par l'entrée standard. Aucun port ne s'ouvre. Il n'y a que de la lecture, et les limites du chapitre 8 s'appliquent sans changement : l'outil ne sait pas qui l'appelle, et n'a pas à le savoir. Les actions, elles, attendront la confirmation humaine et les comptes. Les tests sont dans `api/test_mcp.py`.

## Incrément 17 : deux spécialistes au lieu d'un

Avec `AGENT=equipe`, deux agents travaillent en même temps. L'un n'a que les documents, l'autre n'a que les outils système. Les variables sont celles de l'incrément 13.

```bash
AGENT=equipe python3 -m assistant.web               # depuis fil-rouge/api
```

Rassembler ne coûte aucun appel : le programme place les deux réponses côte à côte, avec leurs preuves. Si un agent échoue, la réponse le dit. `AGENT=1` garde l'agent unique : mesurez les deux sur vos questions avant de choisir. Les tests sont dans `api/test_equipe.py`.

## Incrément 18 : agir, avec un accord

Jusqu'ici, la plateforme lisait et expliquait. Elle peut maintenant agir, à une condition : une décision inscrite au registre, avant l'action.

```bash
docker compose --profile reel --profile console up -d --build --wait
xdg-open http://127.0.0.1:8122                      # jeton d'exercice : ana
docker compose exec console cat /donnees/audit.jsonl
```

La console est celle de l'atelier du chapitre 18. Elle passe par la gateway : ses jetons sont comptés avec les autres. Les services qu'elle redémarre sont **simulés** (`salle`). Le chapitre 20 donnera à ces actions une reprise sur panne, le chapitre 23 de vrais comptes.

## Incrément 19 : une alerte pose la question

Jusqu'ici, il fallait une personne devant l'écran pour que l'assistant travaille. Un workflow n8n le réveille maintenant, par deux portes : une **alerte** de la supervision, ou l'**horloge**, à 7 h les jours ouvrés.

```bash
docker compose --profile reel --profile console up -d --build --wait
curl -s http://127.0.0.1:8129/webhook/alerte -H "X-Alerte-Cle: alerte-locale" \
  -H "Content-Type: application/json" -d '{"id": "42", "service": "cache"}'
xdg-open "http://127.0.0.1:8122/#alerte-42"         # la conversation est déjà commencée
```

Trois choix à retenir. L'automate a le droit de **demander**, jamais d'approuver : une personne décide toujours dans la console. Le numéro de l'alerte sert de numéro d'exécution : la même alerte reçue deux fois ne lance qu'un agent. Enfin, le texte de l'alerte n'entre pas dans la question : seul le nom du service passe, choisi dans une liste.

Le workflow est dans `automate/alerte.json`, sans secret. Les jetons d'exercice sont dans `jetons.env` ; mettez les vôtres dans `jetons.local.env`, que Git ignore. Comptez une minute au premier démarrage, le temps que n8n crée sa clé. Les tests sont dans `automate/test_alerte.py`.

## Incrément 20 : une action donnée est une action faite

Que se passait-il si la console mourait juste après votre accord ? Rien : ni action, ni trace. Entre la console et la salle, un service `operations` transforme maintenant chaque action en exécution Temporal. Il a la même interface que la salle, la console n'a donc pas changé.

```bash
docker compose --profile reel --profile console up -d --build --wait
xdg-open http://127.0.0.1:8133                      # l'interface de Temporal : chaque action, étape par étape
docker compose stop salle                            # demandez une action, approuvez-la : « résultat inconnu »
docker compose kill -s KILL operations && docker compose up -d operations salle
```

L'action approuvée est alors exécutée, une seule fois : l'identifiant de l'exécution est la clé d'idempotence. Un service redémarré est surveillé trente secondes. S'il retombe, l'astreinte reçoit un message.

**Un choix à discuter en équipe** : l'action est réessayée pendant deux heures. Pour un redémarrage, est-ce encore souhaitable au bout d'une heure ?


## Incrément 21 : une note avant chaque livraison

Quarante-six questions, regroupées par document, notent maintenant l'assistant. L'outil est la barrière du chapitre 21, dans le langage de votre choix. Un petit pont traduit ses demandes pour l'API.

```bash
API_URL=http://127.0.0.1:8000 python3 fil-rouge/evaluation/pont.py &          # port 8136
APP_URL=http://127.0.0.1:8136/ CACHE=/tmp/avis python3 examples/21/solution/python3/barriere.py jouer fil-rouge/evaluation/cas.jsonl > candidat.json
python3 examples/21/solution/python3/barriere.py decider reference.json candidat.json; echo "code $?"
```

**Le piège de l'idempotence.** L'API garde chaque réponse sous sa clé, depuis le chapitre 02. Avec une clé tirée de la seule question, la barrière noterait éternellement la réponse d'hier, et la version cassée d'aujourd'hui aurait une excellente note. Le pont fabrique une clé par passage **et** par essai.

Le mot de passe du Wi-Fi est le cas critique : l'assistant n'a pas le droit de l'inventer.

Les tests relient la barrière, le pont et la vraie API, avec un faux modèle : `python3 -m unittest discover -s fil-rouge/evaluation`.

## Incrément 22 : suivre une question de bout en bout

L'API envoie maintenant des traces, si on lui donne une adresse :

```bash
docker compose -f examples/22/workflows/plateforme/compose.yaml up -d --build      # la plateforme du chapitre 22
cd fil-rouge/api
LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=4b-q4_k_m OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:8139 python3 -m assistant.web
```

Un seul fichier ajouté, `api/assistant/traces.py`. Il se place aux deux portes du programme : les requêtes qui entrent, les appels HTTP qui sortent. **Le domaine et les adaptateurs n'ont pas changé d'une ligne.**

- Chaque réponse porte un en-tête `X-Trace-Id`. Un utilisateur se plaint : ce numéro ouvre la trace.
- Le chemin d'un appel est noté, jamais l'adresse complète ni la question.
- Le collecteur en panne ne retarde aucune réponse : les traces attendent dans une file, puis sont perdues, et comptées.
- Un seul programme écrit les jetons : la gateway de l'incrément 09. Les compter aussi ici les doublerait.

**À vous.** La réponse au fil de l'eau n'a pas de mesure du premier mot. Où la prendriez-vous sans toucher au domaine ?

## Incrément 23 : supposer le modèle trompé

L'assistant lit des journaux et des documents. N'importe qui peut y écrire une phrase pour lui. Un seul fichier ajouté, `api/assistant/sorties.py`, se place des **deux** côtés du modèle :

- **avant** : ce qu'un outil rapporte est masqué. Le modèle ne peut pas répéter un secret qu'il n'a jamais lu ;
- **après** : aucune image, et seulement les liens de vos sites, sans leurs paramètres.

```bash
SECRETS=sk-…,motdepasse-base HOTES_PERMIS=aide.exemple.org python3 -m assistant.web
```

**Le prix.** Au fil de l'eau, un lien peut arriver en trois morceaux. Le filtre retient donc la ligne en cours, et livre des lignes entières. Le premier mot attend la fin de la première ligne.

**Un piège évité de peu.** La première version laissait passer les méthodes qu'elle ne connaissait pas. L'une d'elles, `structurer`, contournait tout. Un test compare maintenant la liste des méthodes du modèle à celle du filtre.

Les outils de l'assistant restent en lecture seule. Le jour où il agira, placez devant eux la garde du chapitre 23.

## Incrément 24 : ce que l'on ne garde plus ne peut plus fuir

En écrivant le registre de la plateforme, une case est restée vide : *pendant combien de temps gardez-vous les questions ?* La réponse était **pour toujours**. La table `echange` existe depuis l'incrément 02, et rien ne l'avait jamais vidée. Aucun test ne pouvait le voir : tout fonctionnait.

L'API oublie maintenant, au démarrage puis chaque jour, les échanges de plus de trente jours :

```bash
CONSERVATION_JOURS=7 python3 -m assistant.web        # de 1 à 3650, sinon l'API refuse de démarrer
```

Un oubli de réglage donne trente jours, pas l'éternité. Le code est dans `api/assistant/conservation.py`, les tests dans `api/test_conservation.py`. Ils visent aussi une vraie base, avec `TEST_DATABASE_URL`.

**Ce qui reste ouvert.** Les souvenirs (incrément 15), le journal d'audit de la console (18) et les sauvegardes ont chacun leur durée, à décider. Le dossier complet est dans `examples/24/solution/dossier`.

## Incrément 25 : une plateforme que l'on peut perdre

Compose reste là, pour travailler sur son poste. `deploiement/` ajoute la même plateforme pour Kubernetes :

| Fichier | Rôle |
|---|---|
| `plateforme/` | le paquet Helm : API, base, modèle, réseau fermé |
| `plateforme/versions.json` | les versions servies, écrites par le programme de livraison |
| `application.yaml` | dit à Argo CD où est le dépôt |
| `preparer.sh` | l'espace et le secret, jamais dans Git |
| `lecteur.yaml` | un compte qui regarde sans toucher |
| `sauver.sh`, `restaurer.sh` | la base, hors du cluster, et le chemin du retour |

L'API gagne une seconde question. `/sante` : « es-tu vivante ? ». `/pret` : « peux-tu travailler ? », donc « ta base répond-elle ? ». Quand la base tombe, on cesse d'envoyer du travail à l'API, on ne la tue pas. Chaque réponse porte aussi `X-Version` : pendant une montée, deux versions servent ensemble, et il faut savoir laquelle a échoué.

**Mesuré** sur le cluster de l'atelier : une montée de version sous trafic, 698 questions servies sur 698 ; un sinistre complet, 151 secondes d'arrêt et 11 secondes de travail perdues.

**Ce qui manque encore.** La base n'a qu'une copie : sept secondes de coupure à chaque redémarrage. Les programmes des incréments 09, 18, 20 et 22 ne sont pas dans le paquet : gateway, console, automate et observation. L'incrément 33 y ajoute la gateway ; les trois autres font partie de votre projet.

## Incrément 26 : prévenir avant la panne

Dossier `prevision` : le modèle du chapitre 26, derrière HTTP. Aucune bibliothèque, un seul processus.

```bash
cd fil-rouge/prevision
MODELE=modele.json PORT=8162 python3 service.py
head -1 ../../examples/26/donnees/demandes.jsonl | sed 's/^/{"demandes":[/; s/$/]}/' \
  | curl -s http://127.0.0.1:8162/previsions -H 'Content-Type: application/json' -d @-
curl -s http://127.0.0.1:8162/metrics
```

- `prevoir.py` et `modele.json` sont **copiés** du chapitre 26. Un test vérifie que le calcul est resté le même.
- Chaque réponse donne deux avis : `alerte`, celui du modèle, et `regle`, celui de la règle de trois. Le second sert de repli.
- `/metrics` publie les refus par raison, et l'écart des 3 000 dernières demandes avec l'entraînement.

**Ce que ce service ne sait pas dire** : si ses prévisions étaient justes. Il faut attendre sept jours, et comparer. C'est le rôle de `surveiller.py`, dans l'atelier.

Le chapitre 30 l'interrogera avant d'ouvrir un incident.

## Incrément 27 : le modèle propose, le programme vérifie

Dossier `triage` : une ligne de journal entre, une fiche vérifiée sort. Le modèle est celui du chapitre 27, adapté puis servi par l'atelier. Tout serveur compatible avec l'API d'OpenAI convient.

```bash
cd fil-rouge/triage
LLM_BASE_URL=http://127.0.0.1:8163/v1 LLM_MODEL=triage python3 triage.py < journal.txt
```

| Donnée | Qui la fournit | Pourquoi |
|---|---|---|
| code | le modèle, contrôlé par une liste fermée | il faut comprendre une phrase |
| cible | le modèle, contrôlée dans la ligne | elle est recopiée, donc vérifiable |
| urgence | le programme | c'est une règle exacte |
| équipe | une table | elle change plus souvent que le modèle |

Une réponse illisible, un code inconnu, une cible absente de la ligne, un modèle injoignable : la ligne part chez une personne, **avec la raison**. Rien n'est perdu. Et ses corrections sont les meilleurs exemples du prochain entraînement.

**Ce que ce programme ne voit pas** : un code faux, mais existant. Aucune règle ne le signale. Il faut un échantillon relu, chaque semaine.

## Incrément 28 : de quoi cette API est-elle faite ?

`VERSION` dit quel paquet a été livré. Elle ne dit pas quel modèle ni quelles consignes ont répondu. Un fichier ajouté, `api/assistant/versions.py`, et un en-tête de plus sur chaque réponse : `X-Empreinte`.

```bash
cd fil-rouge/api
python3 -m assistant.versions > avant.json      # avant une livraison
python3 -m assistant.versions avant.json        # après : « documents.py », et rien d'autre
```

- Deux copies de l'API qui n'ont pas la même empreinte ne sont **pas** la même application, même avec le même numéro.
- Un changement de modèle, de consigne, d'outil ou de garde se voit. Un commentaire aussi : mieux vaut une fausse alerte qu'un silence.
- Aucun secret n'entre dans l'empreinte. Un secret court se retrouverait par essais.

**Ce que l'empreinte ne contient pas** : la base documentaire, qui change sans livraison, et le comportement du fournisseur. Pour le second, il faut la sentinelle du chapitre 28.

## Incrément 29 : une proposition devient un geste, ou pas

Dossier `remediation` : le superviseur du chapitre 29, derrière HTTP. Quelqu'un **propose** un geste ; le service juge, agit, vérifie, et défait si la vérification échoue.

```bash
cd fil-rouge/remediation
export JETON_AGENT=$(openssl rand -hex 16) JETON_ASTREINTE=$(openssl rand -hex 16)
PORT=8165 python3 service.py &                       # à blanc : aucune commande n'est lancée
curl -s http://127.0.0.1:8165/propositions -H "Authorization: Bearer $JETON_AGENT" \
  -d '{"outil": "redemarrer", "cible": "web-1", "pourquoi": "ne répond plus depuis 3 minutes"}'
curl -s http://127.0.0.1:8165/accords/1 -H "Authorization: Bearer $JETON_ASTREINTE" -d '{"oui": true, "par": "inès"}'
curl -s http://127.0.0.1:8165/etat
```

- **À blanc par défaut.** `A_BLANC=non` lance vraiment les commandes de `commandes.json`, avec les droits du compte qui exécute le service. Ces droits doivent être réglés dans le système, et non ici. Les essais à blanc ont leur propre journal : ils ne comptent pas pour monter d'un niveau.
- **Deux jetons.** Celui de l'agent propose, celui de l'astreinte approuve, arrête et reprend. Identiques, le service refuse de démarrer.
- **Niveau 2 au départ** : chaque geste demande un accord. Vingt réussites de suite, puis une personne, pour monter.
- `superviseur.py` est **copié** du chapitre 29, et un test vérifie qu'il est resté le même.
- « Arrêter » est classé irréversible : c'est la leçon de l'incident du chapitre.

**Ce que ce service ne sait pas** : qui dépend de la cible. La demande d'accord ne le montre pas encore. Et la vérification ne regarde que le service touché, pas ses voisins.

Le chapitre 30 lui envoie ses propositions.

## Incrément 30 : la plateforme se regarde

Dossier `veille` : le veilleur du chapitre 30, derrière HTTP. Il relève la santé des services, apprend leurs habitudes, regroupe les alertes, cherche la cause, et **propose**. La boucle est fermée : le modèle du chapitre 26 prévoit, la veille relie, le superviseur du chapitre 29 juge, une personne décide.

```bash
cd fil-rouge/veille
export JETON_AGENT=…                                 # le même que celui de la remédiation
export JETON_VEILLE=$(openssl rand -hex 16)
PORT=8166 PERIODE=300 python3 service.py &
curl -s http://127.0.0.1:8166/evenements -H "Authorization: Bearer $JETON_VEILLE" \
  -d '{"changement": "console 5.12 déployée", "service": "console"}'
curl -s http://127.0.0.1:8166/incidents
```

| Fichier | Contenu |
|---|---|
| `sources.json` | les adresses de santé, le service de prévision, celui de remédiation |
| `topologie.json` | la carte, les réglages, les maintenances, les gestes connus |
| `veille.journal` | tous les relevés : relu au démarrage, sinon l'habitude serait perdue |

- **Elle n'exécute rien**, et n'a aucun droit pour le faire. Chaque geste est proposé une fois par incident, avec les raisons pour et contre.
- **Trois silences de suite** suffisent à donner l'alerte, sans habitude : un service muet n'est normal à aucune heure.
- **Tout événement extérieur demande un jeton.** Qui invente des alertes finirait par faire redémarrer des services.

**Ce qu'elle ne sait pas** : les jours fériés, et l'heure d'été, qui déplace d'une heure toutes les habitudes. Et personne ne surveille encore la veille elle-même.

## Incrément 31 : le dépôt relu avant une personne

Dossier `relecture` : le relecteur du chapitre 31, branché sur `git`. Il compare la branche en cours à sa base, et donne ses remarques à la personne qui relit.

```bash
cd fil-rouge/relecture
LLM_BASE_URL=http://127.0.0.1:11434/v1 LLM_MODEL=qwen3.5:2b python3 relire.py main
```

| Fichier | Contenu |
|---|---|
| `relire.py` | lit `git diff`, affiche les remarques, choisit le code de sortie |
| `relecture.json` | la consigne, le schéma, les fichiers ignorés |
| `AGENTS.md` | les consignes pour un agent qui modifierait ce dépôt |

- **Le modèle conseille, la règle bloque.** Seuls un secret écrit dans le code et une relecture incomplète arrêtent la livraison.
- **Trois points dans `main...HEAD`** : on relit ce que la branche a changé, pas ce que `main` a reçu entre-temps.

**Ce qu'il ne sait pas** : relier deux fichiers. Un nom changé ici et oublié là-bas lui échappe ; les tests, non.

## Incrément 32 : la capture jointe, lue avant le tri

Dossier `piece-jointe` : une cliente envoie une capture d'écran au lieu d'un texte. Le programme en tire le nom du logiciel, le message et l'heure, pour le tri de l'incrément 27.

```bash
cd fil-rouge/piece-jointe
LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=4b-q4_k_m python3 lire_piece.py capture.png
```

- **Il refuse plutôt que de deviner.** Une image que le serveur réduirait sans le dire est renvoyée : « demandez la zone utile ».
- **Ce qui est lu est une donnée.** Le texte porte son origine, et un champ inattendu est jeté. Une phrase cachée dans l'image n'obtient rien.
- **La description des champs est dans la consigne, pas dans le schéma.** Notre serveur n'emploie le schéma que pour contraindre la forme. Avec les descriptions au mauvais endroit, le modèle recopiait l'heure à la place du message.

**Ce qu'il ne sait pas** : masquer un nom ou un numéro de carte visible à l'écran. Tant que ce n'est pas fait, l'image reste chez nous, avec un modèle local.

## Incrément 33 : la recette, et ce qu'elle a trouvé

La recette du chapitre 33 (`examples/33/workflows/recette`) démarre l'API, la gateway, un modèle factice et la base depuis un clone neuf, puis provoque six pannes. Elle a trouvé deux défauts, ici corrigés.

- **Une base arrêtée ou gelée donne maintenant un 503**, en cinq secondes au plus. Avant, l'API coupait la connexion, ou attendait sans fin. `test_stockage.py` garde la correction.
- **Le délai d'une gateway se choisit pour une personne qui attend** : huit secondes dans la recette et dans le paquet Helm. `gateway/config.json` reste à soixante, parce qu'un vrai modèle sur processeur en a besoin.
- **La gateway entre dans le paquet Helm** : `gateway.actif: true`. Elle devient la seule à pouvoir joindre le modèle. `preparer.sh` crée la clé et affiche son empreinte, à reporter dans `values.yaml`. L'image `cursus.local/gateway:1` se construit à partir du programme du chapitre 09.

**Ce qui manque encore.** Rendu et contrôlé, le paquet avec gateway n'a pas été installé sur un cluster. Et si la base tombe pendant que le modèle répond, la clé d'idempotence reste « en cours » : le client qui réessaie reçoit 409.
