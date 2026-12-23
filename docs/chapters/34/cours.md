# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitres 01 et 02 : appel d'une API HTTP, lecture de JSON |
| Place conseillée | après le chapitre 12, avant la partie sur les agents |
| Chapitres liés | 05 (inférence), 13 et 14 (agents et frameworks), 19 (No-Code), 31 (agents de code), 32 (voix) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les quatre couches du marché et leurs principaux acteurs | Classer douze produits sans confusion de couche |
| Expliquer | Expliquer pourquoi un même éditeur occupe plusieurs couches | Séparer modèle, plateforme et agent pour trois éditeurs |
| Développer | Développer un outil de veille et de choix | Les tests communs passent, un dépôt archivé est détecté |
| Diagnostiquer | Diagnostiquer la disparition d'un modèle ou d'un produit | Distinguer retrait, panne et refus d'accès |
| Concevoir | Concevoir un choix d'acteur justifié et réversible | Grille, sensibilité et plan de sortie présentés |

# Le problème

Votre direction vous envoie un message : « Un concurrent utilise des agents IA. Choisissez-en un d'ici vendredi. » En pièce jointe, une liste de cent cinquante noms, trouvée en ligne.

Vous commencez à lire. OpenAI, LangGraph, Manus, Ollama, n8n, Devin. Sont-ils concurrents ? Faut-il en choisir un seul ? Vous vérifiez ensuite quelques lignes au hasard :

- **AutoGen**, conseillé pour débuter : son dépôt est archivé.
- **Windsurf** : l'adresse renvoie vers un autre produit, Devin Desktop.
- **Continue** : le site annonce son rachat par Cursor.
- **NeMo Agent Toolkit** : NVIDIA a déclaré sa fin de vie.

La liste n'a que quelques mois. Elle mélange des choses qui ne se comparent pas, et une partie est déjà fausse.

**La question de ce chapitre** : comment s'orienter dans un marché qui change plus vite que vos projets, et choisir sans se retrouver piégé ?

::: attention
Tous les faits de ce chapitre ont été relevés le **23 décembre 2026**. Certains seront périmés quand vous le lirez. C'est pourquoi l'atelier vous fait construire l'outil qui les revérifie.
:::

# Concepts

## Quatre couches, et non une liste

**La question.** Entre Claude, LangGraph et Claude Code, lequel est le meilleur ?

La question n'a pas de sens. C'est comme demander s'il vaut mieux un moteur, une chaîne de montage ou un taxi.

**L'intuition.** Le moteur produit la force : c'est le **modèle**. La chaîne de montage sert à construire des véhicules : c'est la **plateforme**. Le taxi vous emmène à destination : c'est l'**agent**. La route et le carburant forment l'**infrastructure**. L'image a une limite : un taxi ne change pas de moteur en roulant, alors qu'un agent bien conçu peut changer de modèle.

![Quatre couches qui s'appuient les unes sur les autres](diagrams/couches.dot){#fig:couches width=72%}

| Couche | Ce qu'elle fait | Ce qu'elle ne fait pas | Test rapide |
|------|--------|--------|--------|
| Fournisseur de modèle | calcule une réponse à partir de messages | n'exécute aucune action chez vous | a-t-il entraîné le modèle ? |
| Plateforme | fait tourner la boucle, gère l'état et les outils | ne contient pas de modèle propre | peut-on y construire *son* agent ? |
| Agent | poursuit un but, prêt à l'emploi | n'est pas fait pour en créer d'autres | l'utilise-t-on sans rien construire ? |
| Infrastructure | fournit calcul, service ou recherche | ne décide de rien | les autres couches s'y appuient-elles ? |

: Quatre couches et quatre tests {#tbl:couches}

### Les trois premières couches en quarante lignes

Rien ne vaut un programme pour voir les frontières. Ici, le fournisseur est simulé. Il ne sait faire qu'une chose : lire des messages et répondre.

```{include="examples/34/exemples-cours/02_trois_couches.py" lignes="5-12"}
```

La plateforme possède la boucle. C'est **elle** qui exécute l'outil, jamais le modèle.

```{include="examples/34/exemples-cours/02_trois_couches.py" lignes="15-25"}
```

L'agent n'est qu'un réglage : un but et des outils choisis.

```{include="examples/34/exemples-cours/02_trois_couches.py" lignes="28-31"}
```

L'exécution montre un tour d'outil, puis la réponse :

```text
  tour 1 : etat_du_depot({"nom": "Flowise"}) -> archivé
Ne choisissez pas Flowise : son dépôt est archivé. (2 tours)
```

![Qui parle à qui pendant une question](diagrams/boucle.puml){#fig:boucle width=100%}

::: arret
Dans la [](#fig:boucle), un outil supprime un fichier par erreur. Quelle couche en est responsable : le fournisseur, la plateforme ou l'agent ?
:::

::: reponse
Le modèle a **demandé** la suppression, mais n'a rien exécuté. La plateforme l'a exécutée. C'est donc là que se placent les contrôles. L'agent, lui, n'aurait pas dû recevoir cet outil : c'est une erreur de réglage. Deux couches ont failli, et aucune n'est le modèle.
:::

::: {.minilab titre="n° 1, classer des produits dans la bonne couche (30 min)"}
Dossier `examples/34/mini-labs/1-couches`. La version de départ attribue une seule couche à chaque produit. Six tests décrivent des cas réels, dont un éditeur présent partout. Faites-les passer.
:::

## Pourquoi un même nom apparaît partout

**La question.** « Nous utilisons OpenAI. » Que savez-vous après cette phrase ?

Presque rien. S'agit-il de l'API, de l'assistant ChatGPT, de l'agent Codex ou du framework Agents SDK ? Les données envoyées, le prix et le contrat diffèrent à chaque fois.

Notre catalogue contient 178 fiches. Le programme `01_couches.py` cherche les éditeurs présents dans plusieurs couches :

```text
Un éditeur, plusieurs couches :
  Alibaba Cloud         agent, fournisseur, plateforme
  Amazon Web Services   agent, fournisseur, infrastructure
  Anthropic             agent, fournisseur, plateforme
  ByteDance             agent, plateforme
  Cloudflare            infrastructure, plateforme
  Google                agent, fournisseur, plateforme
  Hugging Face          infrastructure, plateforme
  Meta                  fournisseur, plateforme
  Microsoft             agent, infrastructure, plateforme
  Mistral AI            agent, fournisseur
  Moonshot AI           agent, fournisseur
  NVIDIA                infrastructure, plateforme
  OpenAI                agent, fournisseur, plateforme
```

Un éditeur descend ou monte dans les couches pour une raison simple : celui qui possède l'agent choisit le modèle utilisé. Un fournisseur de modèles a donc intérêt à proposer son propre agent, et un éditeur d'agent à négocier avec plusieurs fournisseurs.

::: retenir
Ne dites jamais « nous utilisons X ». Dites « nous utilisons **tel produit** de X, à **telle couche** ».
:::

**Le mot « ouvert » cache aussi trois réalités.**

| Terme | Ce que vous recevez | Exemple de question à poser |
|--------|------------|------------|
| Code ouvert (*open source*) | le code, sous une licence libre | la licence permet-elle un usage commercial ? |
| Poids ouverts (*open weights*) | les paramètres du modèle, souvent sans les données d'entraînement | quelle est la licence de **ce** modèle, dans **cette** version ? |
| Source disponible | le code, avec des restrictions d'usage | ai-je le droit de l'offrir comme service ? |

: Trois degrés d'ouverture {#tbl:ouverture}

Un même éditeur peut passer de l'un à l'autre. Meta a publié les poids de ses modèles Llama. En avril 2026, elle a présenté Muse Spark dans son assistant et dans un aperçu privé de son API. La stratégie d'un éditeur n'est pas une garantie.

## Deux formats d'API à connaître

**La question.** Changer de fournisseur, est-ce seulement changer d'adresse ?

Parfois. Beaucoup de serveurs comprennent le format **Chat Completions**, créé par OpenAI : Ollama et vLLM, par exemple. OpenAI le maintient, mais recommande désormais son API **Responses** pour les nouveaux projets. Anthropic utilise le format **Messages**, qu'Ollama comprend également.

Voici la même demande d'outil dans deux formats :

```{include="examples/34/exemples-cours/03_deux_dialectes.py" lignes="4-11"}
```

| Élément | Chat Completions | Messages |
|--------|------------|------------|
| Consigne générale | un message de rôle `system` | un champ `system` à part |
| Longueur maximale | facultative | `max_tokens` obligatoire |
| Appel d'outil | liste `tool_calls` | bloc `tool_use` dans `content` |
| Arguments | une **chaîne** contenant du JSON | un **objet** JSON |
| Résultat d'outil | un message de rôle `tool` par résultat | des blocs `tool_result` dans un message `user` |
| Fin normale | `finish_reason: "stop"` | `stop_reason: "end_turn"` |

: Correspondance entre deux formats {#tbl:formats}

Deux petites fonctions suffisent pour revenir à une forme commune :

```{include="examples/34/exemples-cours/03_deux_dialectes.py" lignes="14-24"}
```

```text
Chat Completions -> ('', [('call_1', 'etat_du_depot', {'nom': 'Flowise'})])
Messages         -> ('', [('toolu_1', 'etat_du_depot', {'nom': 'Flowise'})])
```

C'est exactement l'**adaptateur** du chapitre 02. Le domaine reçoit un texte et une liste d'appels. Il ignore qui les a produits.

::: panne
Un étudiant convertit une conversation contenant deux appels d'outil simultanés. Il envoie chaque résultat dans son propre message `user`. Que manque-t-il ?
:::

::: reponse
Au format Messages, les résultats d'appels simultanés se placent **ensemble**, dans un seul message `user`. Les séparer brise la correspondance entre les demandes et les réponses.
:::

::: {.minilab titre="n° 2, traduire un appel d'outil entre deux formats (30 min)"}
Dossier `examples/34/mini-labs/2-dialectes`. Complétez `vers_messages`. Les tests couvrent la consigne, les arguments à décoder et les résultats simultanés.
:::

::: attention
Un format compatible ne garantit pas un comportement identique. Les modèles diffèrent par leur obéissance aux schémas, leurs limites et leurs options. Après tout changement, relancez **vos** évaluations (chapitre 21).
:::

## Le paysage, usage par usage

Les tableaux suivants sont produits à partir de l'inventaire du cursus. La colonne « État » vient de GitHub pour les projets à dépôt public. « Service » désigne un produit commercial : son activité ne se mesure pas de l'extérieur. « Non relu » signale une page officielle qui a refusé notre lecture automatique.

**Comment les lire ?** Ne les apprenez pas. Repérez les catégories, puis revenez-y quand un besoin se présente.

### Les fournisseurs de modèles

<!-- acteurs fournisseur-modele : Fournisseurs de modèles -->

**Ce qui les distingue vraiment** n'est pas un classement de performance, qui change chaque mois. Ce sont quatre questions stables : les poids sont-ils disponibles ? Où sont traitées les données ? Quel préavis avant le retrait d'un modèle ? Le modèle réussit-il *vos* cas ?

### Les agents généralistes

Un agent généraliste reçoit un objectif en langage courant et enchaîne les étapes : chercher, lire, écrire un document.

<!-- acteurs agent-generaliste : Agents généralistes et assistants -->

::: question
Pourquoi ne pas confier toute l'entreprise à un agent généraliste ?
:::

Parce qu'un agent très général reçoit des droits très larges. Son travail est aussi plus difficile à vérifier. Le chapitre 23 montre ce qui arrive quand un agent lit une page web malveillante avec accès à vos fichiers.

### Les agents de développement

<!-- acteurs agent-code : Agents de développement -->

C'est la catégorie la plus mouvante : rachats, changements de nom et arrêts s'y concentrent. Trois formes coexistent : dans l'**éditeur**, dans le **terminal**, ou **à distance**, l'agent travaillant seul avant de proposer une modification. Le chapitre 31 les compare sur des défauts connus.

### Les agents de recherche et d'analyse documentaire

<!-- acteurs agent-recherche : Agents de recherche -->

Pour donner cette capacité à *votre* agent, on utilise plutôt une API de recherche :

<!-- acteurs recherche-web : Recherche web pour agents -->

### Les agents d'entreprise

Ces agents vivent dans un logiciel que l'entreprise possède déjà : gestion commerciale, ressources humaines, support informatique.

<!-- acteurs agent-entreprise : Plateformes d'agents d'entreprise -->

**Leur force** est l'accès direct aux données et aux droits existants. **Leur limite** est la dépendance : l'agent ne sort pas facilement du logiciel. Le vrai choix a souvent été fait des années plus tôt, avec le logiciel lui-même.

### Les agents métier

<!-- acteurs agent-metier : Agents métier spécialisés -->

### Les agents vocaux

<!-- acteurs agent-vocal : Agents vocaux -->

Un agent vocal enchaîne trois modèles : la parole devient texte, le texte devient réponse, la réponse devient parole. Certaines sociétés vendent un maillon, d'autres la chaîne entière. La contrainte principale est le délai : au téléphone, une seconde de silence se remarque. Le chapitre 32 en construit un.

### Les agents qui pilotent un navigateur ou un ordinateur

<!-- acteurs navigateur : Pilotage de navigateur et d'ordinateur -->

Certains de ces outils sont des bibliothèques d'automatisation classiques, sans IA. Elles restent préférables quand la page est connue d'avance : plus rapides, moins chères, prévisibles.

### Les frameworks pour programmer ses agents

<!-- acteurs framework-agent : Frameworks d'agents -->

Le chapitre 14 réalise le même agent avec trois d'entre eux. Remarquez les états « archivé » : plusieurs listes en ligne recommandent encore ces projets.

### Les plateformes visuelles

<!-- acteurs no-code : Plateformes No-Code et Low-Code -->

Le chapitre 19 traite un même problème avec plusieurs d'entre elles. **Flowise** y figure pour l'historique : son dépôt a été archivé le 13 août 2026.

### L'infrastructure

<!-- acteurs runtime-local,serving : Exécuter un modèle soi-même -->

<!-- acteurs hebergement : Hébergement de modèles et d'agents -->

::: retenir
Une plateforme d'entreprise, un framework et un agent de code ne sont pas en concurrence. On compare **à l'intérieur** d'une couche, et pour **un usage** donné.
:::

## Que valent les informations publiques ?

**La question.** Un éditeur affirme que son agent est « autonome et sûr ». Comment le vérifier ?

L'**AI Agent Index**, réalisé par des chercheurs du MIT et d'autres universités, a examiné 30 agents déployés, à partir d'informations publiques et d'échanges avec les éditeurs [@staufer2026index]. Son édition 2025 constate :

| Constat | Mesure |
|------------------|--------|
| Agents sans résultat publié de leurs tests internes de sécurité | 25 sur 30 |
| Agents sans test par un tiers | 23 sur 30 |
| Agents dont le produit est entièrement fermé | 23 sur 30 |
| Agents compatibles avec MCP | 20 sur 30 |
| Agents publiant une fiche de sécurité propre à l'agent | 4 |

: Quelques résultats de l'AI Agent Index 2025 {#tbl:index}

L'étude note aussi que presque tous dépendent de trois familles de modèles : GPT, Claude et Gemini.

**Comment lire ces chiffres ?** « Aucun résultat publié » ne signifie pas « aucun test ». Mais vous ne pouvez pas décider à partir d'une information que vous n'avez pas. Demandez-la au fournisseur, par écrit.

## Vivant, archivé ou inconnu ?

**La question.** Un projet a 50 000 étoiles. Est-il vivant ?

Les étoiles s'accumulent et ne disparaissent presque jamais : elles mesurent le passé. Regardez plutôt deux faits : le dépôt est-il **archivé** ? Quand a eu lieu le **dernier envoi** de code ?

```{include="examples/34/exemples-cours/04_vitalite.py" lignes="7-13"}
```

```text
langchain-ai/langgraph      2026-12-22      actif
FoundationAgents/MetaGPT    2026-01-21      peu actif
NVIDIA/NeMo-Agent-Toolkit   2026-12-08      archivé
depot/injoignable           aucune réponse  inconnu
```

La dernière ligne est la plus importante. Une forge qui ne répond pas ne prouve **rien**. Sans quota disponible, GitHub renvoie un code 403. Un programme pressé en conclut que le projet a disparu, et vous fait abandonner un outil en parfaite santé.

::: retenir
« Je n'ai pas pu vérifier » est un résultat. Ne le transformez ni en « oui », ni en « non ».
:::

::: {.minilab titre="n° 3, interpréter la réponse d'une forge (30 min)"}
Dossier `examples/34/mini-labs/3-vitalite`. La version de départ déclare mort tout projet dont la réponse n'est pas 200. Corrigez-la : dépôt déplacé, quota épuisé, panne, corps inattendu.
:::

## Le cycle de vie d'un modèle

Un modèle distant n'est pas un fichier que vous possédez. Il sera retiré un jour.

![Les étapes de la vie d'un modèle](diagrams/cycle-vie.puml){#fig:vie width=100%}

Anthropic documente ces quatre étapes et annonce un préavis d'au moins 60 jours pour ses modèles publics. Après le retrait, l'API renvoie une erreur 404 `not_found_error`. Les plateformes partenaires peuvent appliquer un autre calendrier. Chaque fournisseur a ses propres règles : lisez-les **avant** de choisir.

::: {.incident titre="le modèle a été retiré pendant la nuit (30 min)"}
Dossier `examples/34/incident`. L'assistant répond « service surchargé », mais la page d'état du fournisseur est verte. Trouvez l'erreur que le programme cache.
:::

## Choisir : éliminer, noter, puis douter

![Trois questions pour s'orienter](diagrams/choix.dot){#fig:choix width=100%}

« Données exportables » signifie : vos données ont-elles le droit de sortir de l'entreprise ? Le schéma donne une direction, pas un nom. Pour choisir dans une couche, procédez en trois temps.

**1. Éliminer.** Certains critères ne se compensent pas. Une excellente ergonomie ne rachète pas un projet abandonné.

**2. Noter** ce qui reste, avec des poids décidés **avant** de voir les notes. Sinon, on ajuste les poids jusqu'à obtenir le favori.

```{include="examples/34/exemples-cours/05_grille.py" lignes="13-27"}
```

Calculons la note de A à la main, avec les poids 5, 2 et 3 :

$$\frac{5 \times 5 + 2 \times 2 + 3 \times 5}{5 + 2 + 3} = \frac{44}{10} = 4{,}4$$

```text
A : note 4.4  retenu
B : note 4.0  retenu
C : note 5.0  projet archivé
D : note 4.5  données hors de l'entreprise
classement : A 4.4, B 4.0
```

C obtient la meilleure note, et il est pourtant éliminé. D aussi. Sans critères éliminatoires, vous auriez choisi un projet mort.

**3. Douter.** Les poids sont une opinion. Le gagnant change-t-il si on les modifie un peu ?

```text
variation du poids  -2 -1  0 +1 +2
reprise              A  A  A  A  A   stable
prise_en_main        A  A  A  A  B   FRAGILE
outils               A  A  A  A  A   stable
```

A gagne presque partout. Mais si la prise en main compte deux points de plus, B l'emporte. Le choix dépend donc d'une question précise : *l'équipe est-elle débutante ?* Voilà ce qu'il faut discuter en réunion, pas les décimales.

::: arret
Votre collègue propose d'ajouter le critère « popularité », avec un poids de 4. Que répondez-vous ?
:::

::: reponse
Demandez quel risque ce critère mesure. S'il s'agit de trouver de l'aide ou de recruter, notez cela directement. La popularité mélange aussi l'effet de mode et l'ancienneté.
:::

## Pouvoir partir

**La question.** Demain, votre fournisseur double ses prix ou ferme. Quels services perdez-vous ?

![Une dépendance cachée sous trois services](diagrams/dependances.dot){#fig:dependances width=92%}

Dans la [](#fig:dependances), l'entreprise croit utiliser trois outils indépendants. Tous reposent sur le même modèle. Un court programme le révèle :

```{include="examples/34/exemples-cours/07_dependances.py" lignes="14-18"}
```

```text
sans modèle principal  : résumé de réunions, revue de code
sans modèle de secours : aucun service perdu
sans agent vocal       : résumé de réunions
sans framework         : assistant support
```

L'assistant support survit, car il a un modèle de secours. Les deux autres services tombent ensemble. Remarquez que personne n'avait *choisi* cette concentration : elle vient des produits achetés.

| Ce qui vous retient | Question à poser avant de signer | Précaution |
|--------|------------|------------|
| Format de l'API | qui d'autre comprend ce format ? | un adaptateur (chapitre 02) |
| Prompts réglés pour un modèle | combien de cas à retester ? | un jeu d'évaluation à vous |
| Workflows dessinés dans l'outil | peut-on les exporter, et les relire sans l'outil ? | garder la logique critique en code |
| Données et historique | dans quel format, à quel coût ? | un export régulier, réellement ouvert |
| Outils et connecteurs | sont-ils liés à la plateforme ? | MCP (chapitre 16) |

: Cinq liens et cinq précautions {#tbl:sortie}

**Le coût de la réversibilité.** Prévoir un remplaçant pour tout doublerait le travail. Réservez cet effort aux éléments dont la disparition arrête un service important.

# Architecture

L'atelier construit un **observatoire** : un outil en ligne de commande qui choisit et surveille.

| Élément | Rôle | Dépend de |
|--------|------------|--------|
| `donnees/catalogue.json` | les fiches datées des acteurs | l'inventaire du cursus |
| `besoin.json` | la couche cherchée, les poids et vos notes | vos essais |
| commande `choisir` | élimine, note, classe, explique | les deux fichiers |
| commande `veiller` | compare le catalogue à l'état réel | l'API d'une forge |
| `workflows/veille` | enchaîne relevé, décision humaine et publication | l'observatoire |

: Les éléments de l'observatoire {#tbl:elements}

**Trois choix d'architecture.**

- **Les notes viennent de vous**, jamais de l'outil. Une note absente écarte le candidat avec sa raison. L'outil n'invente rien.
- **Le code de sortie porte le résultat** : 0 rien à signaler, 1 changement, 2 mauvais usage, 3 vérification incomplète. Un planificateur peut donc décider sans lire le texte.
- **La veille ne modifie pas le catalogue.** Elle propose. Une personne décide.

# Workflow complet

![La veille hebdomadaire, avec validation humaine](diagrams/workflow.dot){#fig:workflow width=100%}

| Nœud | Entrée | Traitement | Sortie | Erreur possible | Reprise |
|------|------|--------|------|--------|--------|
| Planifier | calendrier | lance le relevé chaque lundi | commande | machine arrêtée | relancer à la main |
| Relever | catalogue | une requête par dépôt | relevé, code 0 à 3 | quota épuisé, forge en panne | code 3, relancer plus tard |
| Changement ? | code de sortie | aiguillage | branche | code 2 | corriger l'entrée |
| Proposer | relevé | ajoute la source à chaque changement | propositions | relevé absent | refaire le relevé |
| Décider | proposition | une personne ouvre la source | `accepter` ou `refuser` | décision oubliée | la publication refuse |
| Publier | décisions | applique les changements acceptés | nouveau catalogue | décision manquante | décider, puis relancer |

: Le workflow, nœud par nœud {#tbl:workflow}

Chaque étape écrit un fichier : `releve.json`, puis `propositions.json`, puis `catalogue.json`. On peut donc s'arrêter le lundi et décider le mardi. L'écriture passe par un fichier provisoire, renommé à la fin : une coupure ne laisse jamais un fichier à moitié écrit.

```{include="examples/34/workflows/veille/veille.py" lignes="25-29"}
```

Voici un essai réel, sur dix dépôts. Nous avons volontairement noté MetaGPT « actif » dans une copie du catalogue :

```text
$ python3 veille.py relever vieux.json suivi ; echo "code $?"
code 1
$ python3 veille.py proposer vieux.json suivi
MetaGPT : actif -> peu actif  (https://github.com/FoundationAgents/MetaGPT)
1 à valider, 0 non vérifié(s)
$ python3 veille.py publier vieux.json suivi
décision manquante : MetaGPT
```

La publication a refusé d'avancer sans décision. Après `decider suivi MetaGPT accepter`, elle réussit.

Pour lancer le relevé chaque lundi à 7 heures avec cron :

```text
0 7 * * 1  cd /srv/observatoire && python3 veille.py relever catalogue.json suivi
```

# Technologies

| Besoin | Choix du cours | Autre possibilité | Quand préférer l'autre |
|--------|--------|--------|------------|
| Tenir le catalogue | un fichier JSON versionné avec Git | une base de données | plusieurs personnes modifient en même temps |
| Interroger la forge | API REST de GitHub | API GraphQL | des centaines de dépôts en peu de requêtes |
| Planifier | cron | n8n (chapitre 19), pipeline CI (chapitre 03) | notifications, historique des exécutions |
| Décider | une grille courte et des essais | un cabinet spécialisé | enjeu contractuel important |

: Choix technologiques {#tbl:choix}

**Pourquoi pas un agent IA pour cette veille ?** Parce que l'état d'un dépôt est un fait structuré, fourni par une API. Un programme de cent lignes le lit sans erreur et presque sans coût. Un modèle serait utile pour une autre tâche : résumer une annonce rédigée en texte libre, avec relecture.

# Référence technique

## Commandes de l'observatoire

| Commande | Effet |
|------------|------------|
| `observatoire choisir CATALOGUE BESOIN` | classe les candidats et explique chaque écart |
| `observatoire veiller CATALOGUE` | compare le catalogue à la forge |

: Commandes {#tbl:commandes}

| Variable | Défaut | Rôle |
|--------|--------|------------|
| `GITHUB_API` | `https://api.github.com` | adresse de la forge, remplacée dans les tests |
| `GITHUB_TOKEN` | vide | jeton facultatif, jamais affiché |
| `SEUIL_JOURS` | 180 | âge au-delà duquel un projet est « peu actif » |
| `AUJOURD_HUI` | date du jour | date fixée, pour des tests reproductibles |

: Variables {#tbl:variables}

| Code | Signification |
|----|--------------|
| 0 | au moins un candidat, ou aucun changement |
| 1 | aucun candidat, ou changement détecté |
| 2 | mauvais usage ou fichier illisible |
| 3 | aucun changement vu, mais vérification incomplète |

: Codes de sortie {#tbl:codes}

## API REST de GitHub : `GET /repos/{compte}/{projet}`

| Champ ou en-tête | Sens |
|----------|------------|
| `archived` | dépôt en lecture seule |
| `pushed_at` | date du dernier envoi, toutes branches confondues |
| `full_name` | nom actuel, qui révèle un déplacement |
| `license.spdx_id` | identifiant de licence, ou `NOASSERTION` si GitHub ne la reconnaît pas |
| `x-ratelimit-remaining` | requêtes restantes |
| `x-ratelimit-reset` | heure de remise à zéro, en secondes depuis 1970 |

: Champs utiles {#tbl:github}

| Réponse | À conclure |
|------|------------|
| 200 | lire `archived`, `pushed_at` et `full_name` |
| 301 | dépôt déplacé : suivre `Location` |
| 404 | supprimé, ou devenu privé |
| 403, 429 | quota ou refus : **ne rien conclure**, cesser d'insister |
| 5xx, silence | panne : ne rien conclure |

: Interpréter une réponse {#tbl:reponses}

Quota sans jeton : 60 requêtes par heure et par adresse IP. Avec un jeton personnel : 5 000 par heure.

## Raisons d'arrêt d'une réponse

| Signification | Chat Completions, `finish_reason` | Messages, `stop_reason` |
|--------|--------|--------|
| Fin normale | `stop` | `end_turn` |
| Longueur atteinte | `length` | `max_tokens` |
| Appel d'outil | `tool_calls` | `tool_use` |
| Séquence d'arrêt | `stop` | `stop_sequence` |
| Refus ou filtrage | `content_filter` | `refusal` |

: Équivalences utiles à un adaptateur {#tbl:arrets}

L'API Messages ajoute d'autres valeurs, dont `pause_turn` : un long tour, côté serveur, est à poursuivre. Un adaptateur doit prévoir une valeur inconnue et ne pas la confondre avec une fin normale.

## Vocabulaire du cycle de vie

| Terme | Effet pour vous | Action |
|------|------------|------------|
| Actif | utilisation normale | noter la date de retrait minimale, si elle est publiée |
| Ancien (*legacy*) | plus d'amélioration | prévoir un essai du successeur |
| Déprécié | fonctionne encore, retrait daté | migrer avant la date |
| Retiré | les requêtes échouent | trop tard : repli déclaré |
| Archivé, pour un dépôt | plus aucune correction, même de sécurité | ne pas commencer, planifier la sortie |

: Cycle de vie {#tbl:cycle}

## Fiche d'un acteur

Copiez cette fiche pour tout candidat sérieux. Une case vide est une question à poser.

| Rubrique | À relever |
|--------|------------------|
| Identité | éditeur, produit exact, couche, version, date du relevé |
| Accès | API, logiciel à installer, service seulement |
| Licence | du code, des poids, conditions commerciales |
| Données | lieu de traitement, durée de conservation, usage pour l'entraînement |
| Dépendances | modèles et hébergeurs utilisés par le produit |
| Cycle de vie | politique de retrait, préavis, dernier envoi |
| Sécurité | tests publiés, tests par un tiers, attestations |
| Coût | unité facturée, plafond possible, coût de sortie |
| Sortie | export, format, remplaçant identifié |

: Fiche d'évaluation {#tbl:fiche}

# Sécurité

- **Un agent acheté est un compte de plus dans votre système.** Donnez-lui sa propre identité et les droits minimaux, comme à un nouvel employé.
- **Vérifiez l'adresse exacte du projet.** Un nom proche peut désigner un paquet malveillant. Partez du site officiel, pas d'un résultat de recherche.
- **Un dépôt archivé ne reçoit plus de correctif.** Une faille découverte demain y restera.
- **Un nom de domaine peut changer de mains.** Après un rachat ou une fermeture, une ancienne adresse d'installation devient un risque.
- **Le jeton de la forge est un secret.** Pour des dépôts publics, un jeton sans aucun droit suffit : il augmente seulement le quota.
- **Demandez où vont les données.** Un agent d'entreprise peut transmettre vos textes à un fournisseur de modèle que vous n'avez pas choisi.

# Coûts et performance

Il serait imprudent d'imprimer des prix : ils changent trop souvent. Retenez plutôt **ce qui est facturé**.

| Couche | Unité habituelle | Coût souvent oublié |
|------|--------|------------|
| Fournisseur | jetons lus et produits | l'historique renvoyé à chaque tour |
| Plateforme gérée | utilisateur, exécution ou opération | les exécutions en échec |
| Agent | abonnement ou crédits | la relecture humaine |
| Infrastructure | heure de GPU ou durée de calcul | les machines qui attendent |

: Ce qui est facturé {#tbl:couts}

**Un calcul à la main.** Un agent effectue 6 tours. Chaque tour relit tout l'historique, qui commence à 1 000 jetons et grossit de 500 par tour. Total lu :

$$1\,000 + 1\,500 + 2\,000 + 2\,500 + 3\,000 + 3\,500 = 13\,500 \text{ jetons}$$

C'est plus de treize fois la question de départ. Un agent coûte donc bien davantage qu'un simple échange avec le même modèle. Le chapitre 09 étudie les caches qui réduisent cette facture.

# Étude de cas

::: {.cas titre="Gemini CLI remplacé par Antigravity CLI, mai et juin 2026"}
Gemini CLI est l'agent de Google pour le terminal. Les faits proviennent de l'annonce de Google [@google2026antigravity] et de l'état du dépôt relevé le 23 décembre 2026.
:::

**Le contexte.** Le projet est un succès. L'annonce cite plus de 100 000 étoiles, 6 000 contributions intégrées et des centaines de contributeurs. Son code est libre.

**L'annonce.** Le 19 mai 2026, Google regroupe ses efforts dans Antigravity et présente Antigravity CLI. Les fonctions les plus importantes sont conservées, mais Google prévient que l'équivalence ne sera pas complète au départ.

**L'échéance.** Le 18 juin 2026, Gemini CLI cesse de répondre aux particuliers, gratuits ou abonnés. Cela laisse **30 jours**. Les clients d'entreprise et les détenteurs d'une clé d'API payante gardent leur accès.

**Ce que voit notre outil.** Le 23 décembre 2026, le dépôt n'est pas archivé et son dernier envoi date de la veille. L'observatoire répond : *actif*. C'est exact, et pourtant trompeur pour un particulier.

| Fait | Leçon |
|------------|------------|
| Projet libre et très populaire | ni la licence ni les étoiles ne protègent l'accès à un **service** |
| Le code reste disponible | l'agent est libre, mais le modèle derrière est distant |
| Accès maintenu pour une partie des clients | le contrat compte autant que la technique |
| Trente jours de délai | votre plan de sortie doit tenir dans ce temps |
| État « actif » dans notre relevé | un indicateur automatique ne voit que ce qu'il mesure |

: Du récit aux notions {#tbl:cas}

**Que faire ?** Compléter la veille automatique par une lecture mensuelle des annonces des produits dont vous dépendez réellement. Ils sont rarement plus de cinq.

::: retenir
Pour un agent, trois choses peuvent s'arrêter séparément : le **code**, le **modèle** et le **service** qui les relie.
:::

# Erreurs classiques

| Symptôme | Cause | Diagnostic | Correction |
|--------|--------|--------|--------|
| On compare un modèle et un framework | couches confondues | appliquer les quatre tests | comparer dans une même couche |
| Le meilleur du classement échoue sur vos cas | évaluation générale, besoin précis | tester 30 cas réels | jeu d'évaluation à vous |
| L'outil choisi n'est plus maintenu | liste ancienne recopiée | lire `archived` et `pushed_at` | veille planifiée |
| Tous les projets sont déclarés morts | quota de la forge épuisé | regarder le code HTTP | traiter 403 comme « inconnu » |
| « Service surchargé » en continu | modèle retiré, erreur masquée | journaliser le code reçu | repli déclaré et alerte |
| Trois services tombent ensemble | même modèle sous trois produits | dessiner les dépendances | secours pour l'essentiel |
| Le favori gagne toujours | poids fixés après les notes | analyse de sensibilité | poids décidés avant |
| Migration sans fin | logique enfermée dans l'outil | tenter un export | logique critique en code |

: Symptôme, cause, diagnostic, correction {#tbl:erreurs}

# Synthèse

- Le marché se lit en **quatre couches** : fournisseur, plateforme, agent, infrastructure.
- Un même éditeur occupe souvent plusieurs couches. Nommez toujours le **produit**.
- Le modèle demande, la plateforme **exécute**. Les contrôles se placent donc dans la plateforme.
- Deux formats d'API dominent. Un **adaptateur** évite d'en dépendre.
- Les étoiles mesurent le passé. Regardez l'archivage, le dernier envoi et les **annonces**.
- « Non vérifié » n'est ni vivant, ni mort.
- On **élimine**, on **note**, puis on **doute** des poids.
- Avant de choisir, écrivez comment vous **partirez**.

# Glossaire

<!-- glossaire -->

# Références en ligne

- AI Agent Index, édition 2025 : <https://aiagentindex.mit.edu/>
- Passage de Gemini CLI à Antigravity CLI : <https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/>
- Annonce de Muse Spark par Meta : <https://ai.meta.com/blog/introducing-muse-spark-msl/>
- Cycle de vie des modèles d'Anthropic : <https://platform.claude.com/docs/en/about-claude/model-deprecations>
- Appels d'outils au format Messages : <https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview>
- Raisons d'arrêt au format Messages : <https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons>
- De Chat Completions à Responses : <https://developers.openai.com/api/docs/guides/migrate-to-responses>
- Formats compris par Ollama : <https://docs.ollama.com/api/openai-compatibility> et <https://docs.ollama.com/api/anthropic-compatibility>
- Quotas de l'API de GitHub : <https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api>
- API des dépôts de GitHub : <https://docs.github.com/en/rest/repos/repos>
