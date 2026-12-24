# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 11 h encadrées (cours 3 h, démonstration 1 h, pratique 6 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitre 13 (agents), chapitre 16 (MCP) |
| Chapitres liés | 08 (outils), 15 (contexte), 18 (interfaces), 20 (reprise), 21 (évaluation), 23 (sécurité) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les organisations multi-agents | Chaque organisation associée à un besoin |
| Expliquer | Expliquer les rôles distincts de MCP et A2A | Cas mixtes correctement répartis |
| Développer | Développer une délégation de tâche entre agents | Suivi, annulation et échec gérés |
| Diagnostiquer | Diagnostiquer une perte d'information entre agents | Message fautif identifié |
| Concevoir | Décider entre un et plusieurs agents | Décision fondée sur la qualité et le coût mesurés |

# Le problème

Six services, six journaux, une nuit de pannes. Au matin, une question : qui est tombé en premier, et pourquoi ?

Vous confiez l'enquête à un agent. Il lit un journal, puis un autre. À chaque tour, il relit tous les précédents. Il finit, et la facture est de 20 000 jetons pour 7 000 jetons de journaux.

Vous essayez alors une équipe : un lecteur par journal, et un chef. Deux fois moins de jetons, deux fois plus vite, et de meilleurs diagnostics. Vous êtes conquis. Puis quelqu'un raccourcit le rapport des lecteurs pour « faire propre ». L'heure de la panne n'y figure plus. Les diagnostics restent aussi bons. Mais la réponse à la question du matin passe de trois nuits justes sur quatre à **zéro**.

Personne n'a commis de faute visible. L'information s'est perdue **entre** deux agents.

**La question de ce chapitre** : quand vaut-il la peine d'avoir plusieurs agents, et comment leur faire passer le travail sans rien perdre ?

::: attention
**Versions et mesures.** Le protocole A2A est décrit ici dans sa version **1.0**, lue dans la spécification officielle le 24 décembre 2026. Beaucoup d'exemples publiés suivent encore la version 0.3 : méthodes `message/send`, états en minuscules. Les mesures utilisent Qwen3.5 4B (4 bits), température 0, sur une carte de 4 Go, avec quatre nuits par organisation. C'est peu : elles montrent des mécanismes, pas un classement universel.
:::

# Concepts

## Un ou plusieurs

### Pourquoi un agent seul s'essouffle

**L'intuition.** Un enquêteur qui relit tout son dossier avant chaque nouvelle page. Au début, cela va. À la vingtième page, il passe son temps à relire.

Un agent est une boucle (chapitre 13). À chaque tour, il renvoie au modèle **toute** la conversation. Un journal lu au premier tour est donc payé à chaque tour suivant.

**À la main.** Un journal fait 1 100 jetons, la consigne 400, une réponse 80. L'agent lit un journal par tour :

- tour 1 : 400 lus ;
- tour 2 : 400 + 80 + 1 100 = 1 580 lus ;
- tour 3 : 2 760 lus, et ainsi de suite.

Avec six journaux, l'exemple `01_la_conversation_grossit.py` donne le total, et entre parenthèses la plus grande demande envoyée au modèle :

```text
journaux |       un seul appel |          agent seul |              équipe
       1 |         1580 (1500) |         2140 (1580) |         2090 (1500)
       6 |         7080 (7000) |        28140 (7480) |        10140 (1500)
      12 |       13680 (13600) |       98280 (14560) |        19800 (1500)
      24 |       26880 (26800) |      366000 (28720) |        39120 (1500)
```

L'équipe ne lit pas moins. Elle **relit** moins : chaque lecteur a sa petite conversation, jetée ensuite. Sa plus grande demande ne bouge pas, quel que soit le nombre de journaux.

Regardez aussi la première colonne. Le moins cher de tous est un appel unique, sans aucun agent. Et un cache de préfixe (chapitre 05) réduit beaucoup le prix de la relecture pour l'agent seul. Ce calcul donne une raison d'essayer, pas une conclusion.

### Ce que nous avons mesuré

Cinq organisations, les mêmes quatre nuits, le même modèle (`mesures/comparer.py`). Il y a 24 services à diagnostiquer, et 4 fois la question « qui est tombé en premier ? ».

| Organisation | Causes justes | Première panne | Appels | Jetons par nuit | Durée |
|------------|---|---|---|---|---|
| Un seul appel, tout dedans | 15 / 24 | 2 / 4 | 1 | 7 996 | 31 s |
| Un agent, deux outils | 20 / 24 | 3 / 4 | 3 | 20 240 | 69 s |
| **Équipe** : un lecteur par journal | **22 / 24** | 3 / 4 | 7 | **9 355** | **29 s** |
| Équipe dont le rapport oublie l'heure | 22 / 24 | **0 / 4** | 7 | 9 303 | 27 s |
| Débat : deux lecteurs et un arbitre | 20 / 24 | 3 / 4 | 16,5 | 24 260 | 57 s |

Cinq leçons.

1. **L'appel unique est le moins cher, et le moins bon.** Deux nuits de suite, il a répondu « rien d'anormal » partout. Le détail se noie dans 7 000 jetons.
2. **L'équipe gagne ici**, parce que les journaux se lisent indépendamment. Chaque lecteur n'a qu'une question et 1 100 jetons.
3. **L'agent a lu plusieurs journaux par tour** : trois appels, et non sept comme dans notre calcul. Il coûte pourtant deux fois l'équipe.
4. **Le débat a coûté 2,6 fois l'équipe pour deux erreurs de plus.** Il a vu deux pannes là où il n'y en avait pas.
5. **Un champ oublié ruine la question principale**, sans dégrader les autres notes. On y revient plus loin.

**Une limite à dire.** Les consignes des lecteurs ont été réglées sur quatre autres nuits, puis mesurées sur celles-ci. Avec les premières consignes, sur un premier tirage de nuits, la même équipe faisait **12 sur 24**, contre 20 pour l'appel unique. Une équipe de mauvais lecteurs est une mauvaise équipe. Et la durée dépend de la charge de la machine : la même enquête a pris 66 secondes un autre moment.

::: arret
Pourquoi ne pas avoir mesuré sur les nuits qui ont servi au réglage ?
:::

::: reponse
Parce que les consignes ont été choisies pour elles. Le résultat serait flatteur et faux. C'est la même règle que pour l'entraînement (chapitre 04) et l'évaluation (chapitre 21) : on ne mesure pas avec ce qui a servi à régler.
:::

### Quand plusieurs agents perdent

Une étude a comparé cinq architectures dans 260 configurations, avec trois familles de modèles [@kim2025scaling]. Par rapport à un agent seul, le résultat va de **+80,8 %**, pour une analyse financière qui se découpe bien, à **−70,0 %**, pour une planification où chaque étape dépend de la précédente. Quand l'agent seul est déjà bon, ajouter des agents rapporte peu. Et sans contrôle central, les erreurs se propagent.

**Le calcul de la chaîne.** Chaque agent a raison 95 fois sur 100. Mettez-en à la suite (`06_la_chaine_fragile.py`) :

```text
agents à la suite | chacun juste à 95 % | avec un contrôle qui voit 80 % des erreurs
                1 |                 95% | 99%
                3 |                 86% | 96%
                5 |                 77% | 94%
               10 |                 60% | 89%
```

Dix bons agents en file font un système médiocre. Un contrôle entre les maillons vaut mieux qu'un maillon de plus.

**La durée a aussi son plancher.** Six lectures, dont une longue de 12 secondes, et 3 secondes de travail commun : avec trois places, 15 secondes. Avec douze places, 15 secondes aussi. L'équipe attend toujours son membre le plus lent.

![Quatre questions, dans cet ordre. La réponse par défaut est la plus simple](diagrams/decision.dot){#fig:decision width=100%}

## Organiser le travail

### Cinq organisations

![Le bloc clair décide, le bloc vert est partagé](diagrams/organisations.dot){#fig:organisations width=100%}

- **Superviseur** : un chef répartit, attend, rassemble. Les autres ne se parlent pas.
- **Passage de relais** (*handoff*) : un seul agent travaille à la fois. Il garde la demande, ou la passe à un autre avec le dossier.
- **Débat** : plusieurs avis sur la même question, puis un juge.
- **Tableau noir** (*blackboard*) : tous lisent et écrivent au même endroit. L'état commun remplace les messages.
- **Essaim** (*swarm*) : pas de chef. Chacun parle à ses voisins, et l'ordre naît des échanges.

L'exemple `02_cinq_organisations.py` donne la même panne aux cinq. Même réponse, et 6, 2, 4, 3 et 6 messages. Le nombre de messages ne dit pas tout, mais il annonce le coût et le nombre d'endroits où perdre une information.

| Votre besoin | Prenez | Attention à |
|------------|------|-----------|
| des parts indépendantes, une réponse | superviseur | le résumé qui perd un fait |
| un interlocuteur à la fois : accueil, puis expert | passage de relais | les renvois sans fin |
| une décision chère, difficile à vérifier | débat | deux avis faux et d'accord |
| un dossier que l'on complète peu à peu | tableau noir | deux écritures qui s'écrasent |
| explorer sans plan connu | essaim | l'arrêt : qui dit « fini » ? |

**Commencez par le superviseur.** C'est le plus facile à suivre, à arrêter et à facturer. Avec dix agents qui se parlent tous, il y a 45 paires possibles. Avec un chef, il y en a dix.

::: question
Un client écrit. Un agent d'accueil comprend la demande, puis un agent de facturation répond, et le client continue avec lui. Superviseur ou relais ?
:::

Relais : après le passage, le premier agent n'a plus rien à faire. Avec un superviseur, chaque phrase traverserait deux modèles.

### Ce qu'il faut transmettre

Entre deux agents, il n'y a **que le message**. Le second ne voit ni la conversation, ni les journaux, ni ce que le premier « voulait dire ».

L'exemple `03_message_fautif.py` fait passer un constat par trois agents : lecteur, résumeur, rédacteur. À l'origine : « NE PAS redémarrer la base, une sauvegarde est en cours ». À l'arrivée :

```text
réponse finale : Constat : base : disque plein ; api : attend la base. Proposition : redémarrer la base.
  « heure de la base » perdu par : resumeur
  « interdiction » perdu par : resumeur
```

Le rédacteur propose l'action interdite, et n'a rien fait de mal. On ne lui a rien dit.

**La méthode pour trouver le message fautif.**

1. Écrivez les faits qui doivent arriver : l'heure, le nom, l'interdiction.
2. Pour chaque maillon, regardez ce qui entre et ce qui sort.
3. Le fautif est le premier dont l'entrée contient le fait et dont la sortie ne le contient plus.

Cela suppose d'avoir **gardé** les messages. Enregistrez-les tous, avec un identifiant commun à toute l'enquête (chapitre 22).

**Prévenir vaut mieux.** Un résumé libre perd ce que son auteur juge secondaire. Un **contrat** ne perd rien sans le dire : des champs nommés, obligatoires, contrôlés à la réception. Et une preuve se copie, elle ne se raconte pas.

::: {.minilab titre="Transmettre un contexte minimal et suffisant (30 min)"}
Dossier `examples/17/mini-labs/2-contexte`. Un dossier d'enquête contient une cliente, quatre-vingts messages, deux pannes et une interdiction. Que recevra l'agent réparateur ?

Écrivez `transmettre`, puis `manque`, qui permet à l'agent de refuser un message incomplet au lieu de deviner.
:::

::: reponse
Six champs et un numéro d'enquête. La liste des interdits part **telle quelle**, même vide : « aucun interdit » est une information, « champ absent » n'en est pas une. Le nom et le téléphone de la cliente ne partent pas : l'agent n'en a pas besoin, et chaque copie est une fuite possible.
:::

### Quand deux agents ne sont pas d'accord

Le réflexe est d'appeler un troisième modèle pour juger. C'est le plus cher, et notre mesure montre qu'il n'est pas le plus sûr. Allez du moins cher au plus cher.

1. **Un fait vérifiable ?** Le programme vérifie. La ligne citée existe-t-elle dans le journal ?
2. **Un seul avis est prouvé ?** Il gagne, sans juge.
3. **Deux avis prouvés et différents ?** Là seulement, un arbitre. Et l'on vérifie aussi sa réponse.
4. **Toujours rien ?** Une personne.

Deux agents bâtis sur le même modèle partagent les mêmes défauts. Leur accord **ne prouve pas** qu'ils ont raison.

::: {.minilab titre="Résoudre un désaccord entre deux agents (30 min)"}
Dossier `examples/17/mini-labs/3-desaccord`. Écrivez `verifier` et `trancher`. Les tests comptent les appels à l'arbitre : zéro quand la preuve suffit.
:::

::: reponse
Le cas à ne pas manquer : les deux agents donnent la même cause, avec la même ligne **inventée**. Ils sont d'accord, et la réponse correcte est « humain ». Autre piège : l'arbitre propose une troisième cause. Il doit choisir, pas inventer.
:::

### Écrire à deux au même endroit

Deux agents lisent la même fiche. Chacun ajoute sa phrase, puis enregistre (`05_deux_ecrivains.py`) :

```text
sans version :
    Panne du 12. Clients prévenus.
avec version :
    rédacteur : la fiche a changé, je relis et je recommence
    Panne du 12. Cause : disque plein. Clients prévenus.
```

Sans précaution, le second efface le travail du premier, et aucune erreur n'apparaît. Avec un numéro de version, l'écriture échoue si la fiche a changé depuis la lecture. C'est la concurrence optimiste, celle des bases de données et de l'en-tête HTTP `If-Match`.

**Plus simple encore : un seul écrivain.** Les agents proposent, le superviseur écrit. C'est le choix de notre atelier.

## A2A, parler à l'agent d'un autre

### MCP ou A2A ?

Jusqu'ici, nos agents vivaient dans un seul programme. Une fonction suffisait. Mais l'agent juridique appartient à une autre entreprise. Il est écrit en Java. Il garde ses outils et ses méthodes pour lui.

**A2A** (*Agent2Agent*) est un protocole ouvert pour ce cas. Google l'a lancé en 2025, la Linux Foundation l'héberge.

![À gauche, on confie des missions. À droite, on utilise des outils](diagrams/mcp_a2a.dot){#fig:mcpa2a width=100%}

| | MCP (chapitre 16) | A2A |
|-----|-----------|-----------|
| En face | un outil, une donnée | un agent, avec sa propre logique |
| Vous envoyez | des arguments précis | un message, un but |
| Il répond | un résultat, tout de suite | une **tâche** que l'on suit |
| Il peut | échouer | refuser, demander une précision, durer |
| Vous voyez | le schéma de chaque outil | une carte de visite, rien de l'intérieur |

Les deux se complètent. Un agent joint par A2A utilise souvent MCP pour ses propres outils.

::: arret
Répartissez : (1) lire la température d'un capteur ; (2) faire négocier un devis par le système d'un fournisseur ; (3) chercher dans une base ; (4) confier une traduction de 200 pages, avec des questions en cours de route.
:::

::: reponse
MCP pour 1 et 3 : une demande précise, une réponse immédiate. A2A pour 2 et 4 : cela dure, l'autre décide de sa méthode, et il peut avoir des questions.
:::

### La carte de visite

Tout commence par un document public, l'**Agent Card**, à une adresse fixe : `/.well-known/agent-card.json`.

```{include="examples/17/solution/python3/equipe.py" lignes="68-75"}
```

Quatre choses à y lire.

- **Où et comment parler** : `supportedInterfaces`. L'adresse, le format (`JSONRPC`, `GRPC` ou `HTTP+JSON`) et la version.
- **Ce qu'il sait faire** : `skills`. Un autre programme, ou un modèle, choisira d'après ces phrases. Dites aussi ce qu'il **ne** fait **pas**.
- **Ce qu'il accepte** : `capabilities`. Ici, ni diffusion en continu, ni notification.
- **Comment s'identifier** : `securitySchemes`. Le moyen, jamais le secret.

L'étiquette `service:base` est **notre** convention. A2A impose des étiquettes, pas leur sens.

::: {.minilab titre="Écrire une Agent Card (30 min)"}
Dossier `examples/17/mini-labs/1-carte`. Décrivez un agent qui traduit vers l'anglais et l'espagnol. Le schéma officiel juge la forme. Écrivez ensuite `choisir`, qui trouve le bon agent parmi plusieurs cartes.
:::

::: reponse
Le départ imite une carte d'avant la 1.0 : `url` à la racine. La version 1.0 veut une **liste** d'interfaces, car le même agent peut parler plusieurs langues. Dans `choisir`, l'étiquette ne suffit pas : un agent qui ne parle que gRPC ne vous sert à rien si vous ne parlez que JSON-RPC.
:::

### Une tâche a une vie

![Quatre fins possibles, et deux attentes](diagrams/tache.dot){#fig:tache width=100%}

**COMPLETED**, **FAILED**, **CANCELED** et **REJECTED** sont définitifs. Une tâche terminée ne repart jamais. Pour continuer, on en crée une autre, avec le même `contextId`.

**INPUT_REQUIRED** et **AUTH_REQUIRED** sont des pauses. L'agent attend quelque chose de vous. L'exemple `04_une_tache_a2a.py` parcourt cette vie avec l'agent de l'atelier :

```text
1. la carte   : lecteur — Enquêter sur un service ['service:base']
2. la question: TASK_STATE_INPUT_REQUIRED — Quel service ? Je connais : base
3. la réponse : TASK_STATE_SUBMITTED
4. le résultat: {"service": "base", "cause": "disque", "heure": "02:24:16", "preuve": "02:24:16 plus un octet libre"}
5. trop tard  : cette tâche est terminée
```

Ne confondez pas trois mots.

- Un **message** est une parole : une demande, une question, une précision.
- Une **tâche** est le travail suivi, avec son état.
- Un **artefact** est le produit : le rapport, le fichier. La norme recommande de rendre les résultats en artefacts, pas en messages.

### Déléguer, suivre, arrêter

![La coupure rouge évite de payer un calcul que plus personne n'attend](diagrams/delegation.puml){#fig:delegation width=88%}

La demande est du JSON-RPC, comme au chapitre 16 :

```json
{"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {
   "message": {"messageId": "m-1", "role": "ROLE_USER",
               "parts": [{"data": {"service": "base"}}]},
   "configuration": {"returnImmediately": true}}}
```

Avec `returnImmediately`, l'agent rend la tâche sans attendre. Sans lui, la réponse n'arrive qu'à la fin de la tâche, ou à une pause. Une tâche longue tient mal dans un seul appel HTTP : un intermédiaire coupera avant vous.

Trois façons de suivre ensuite : interroger (`GetTask`), écouter un flux (`SubscribeToTask`), ou recevoir une notification HTTP. Notre superviseur interroge, de moins en moins souvent :

```{include="examples/17/solution/python3/equipe.py" lignes="327-351"}
```

Trois détails font la différence.

- **Le même `messageId` au second essai.** Si la première réponse s'est perdue, l'agent reconnaît le message et rend la même tâche. La norme le permet sans l'imposer : vérifiez ce que fait l'agent d'en face.
- **Un délai, puis `CancelTask`.** Partir sans annuler laisse l'autre travailler, et facturer.
- **Tout état final qui n'est pas COMPLETED est un refus motivé**, jamais un résultat vide.

Côté agent, annuler veut dire **arrêter le calcul** :

```{include="examples/17/solution/python3/equipe.py" lignes="198-210"}
```

Fermer la connexion suffit à llama.cpp pour arrêter la génération. Et si le résultat arrive malgré tout, il est jeté : une tâche annulée ne ressuscite pas.

::: {.panne titre="Annulé, vraiment ?"}
Retirez les lignes qui ferment la connexion. L'agent répond toujours CANCELED, et la page affiche « annulé ». Mais le modèle calcule jusqu'au bout. Un seul de nos tests le voit : celui où le faux modèle compte les connexions fermées. Testez l'effet, pas l'étiquette.
:::

### Faire confiance à un inconnu

Une carte est un **texte écrit par un autre**, comme la description d'un outil MCP.

```{include="examples/17/solution/python3/equipe.py" lignes="303-311"}
```

Si la carte d'`agent-a` donne l'adresse d'une autre machine, votre jeton partirait là-bas. Nous refusons. La norme prévoit aussi des cartes **signées**, pour savoir qui les a écrites.

Dans l'autre sens, l'agent protège ses clients les uns des autres. Une tâche qui n'est pas à vous et une tâche qui n'existe pas donnent la **même** réponse, `-32001`. Sinon, il suffirait d'essayer des numéros pour savoir ce que font les autres.

### Ce qui se casse

Une étude de plus de 1 600 traces, sur sept frameworks, classe quatorze modes de défaillance en trois familles [@cemri2025mast]. Voici ces familles, avec nos exemples :

| Famille | Chez nous |
|----------|------------|
| Conception du système | rôle flou, pas de condition d'arrêt |
| Désaccord entre agents | l'heure oubliée, l'interdiction perdue, les renvois |
| Vérification de la tâche | « Aucun autre service n'a signalé de panne », alors qu'un lecteur en a manqué une |

::: {.incident titre="Deux agents se renvoient la même tâche (30 min)"}
Lundi, 9 h. « L'accueil est lent. » À 9 h 10, la facture a pris 60 000 jetons, et personne n'a de réponse. La console est verte :

```text
08d91890  contexte c-1  agent api   COMPLETED
aebcdfef  contexte c-1  agent base  COMPLETED
3d7edb45  contexte c-1  agent api   COMPLETED
b8d066e6  contexte c-1  agent base  COMPLETED
… 40 tâches, 60000 jetons, 0 échec
```

Dossier `examples/17/incident`. Lancez `renvois.py`. Pourquoi aucune alerte ? Quel champ trahit la boucle ? Corrigez sans ouvrir `renvois_corrige.py`.
:::

::: reponse
**Le constat.** Chaque agent croit que l'affaire est celle de l'autre. Il transmet, puis déclare sa propre tâche réussie. Chaque passage crée une tâche neuve, avec un message neuf : la protection par `messageId` ne voit rien. Seul le `contextId` reste le même.

**La correction**, en trois gestes :

1. Le **trajet** voyage avec la demande. Un agent qui s'y trouve déjà ne la reçoit plus.
2. **Transmettre n'est pas réussir.** L'état de ma tâche est celui de la tâche que j'ai confiée.
3. Quand plus personne ne peut prendre la demande, elle devient INPUT_REQUIRED, avec les avis de chacun. Une personne tranche.

Résultat : 2 tâches, 3 000 jetons, et une question claire. **Et une alerte** : plus de quatre tâches pour un même contexte.
:::

Dans l'atelier, chaque agent applique cette règle avant de travailler :

```{include="examples/17/solution/python3/equipe.py" lignes="174-177"}
```

Ce `trajet` est une convention, placée dans `metadata`. Un agent d'une autre équipe l'ignorera. Gardez donc toujours un délai et un budget de votre côté.

::: retenir
- Un seul appel d'abord, un agent ensuite, une équipe si la mesure le demande.
- Une équipe gagne quand les parts sont **indépendantes**.
- Entre deux agents, il n'y a que le message : des champs obligatoires, une preuve copiée.
- MCP pour un outil, A2A pour une mission.
- Annuler, c'est arrêter le calcul.
:::

# Architecture

| Composant | Rôle | Ne fait pas |
|--------|-----------|----------|
| Superviseur | découvre, répartit, attend, rassemble | lire un journal |
| Spécialiste | lit **un** journal, rend une cause et sa preuve | réparer, déléguer |
| Modèle | choisit une cause et montre une ligne | recopier une heure, comparer deux heures |
| Programme | vérifie la preuve, compare les heures, signale les manques | deviner |

**Le partage entre modèle et programme est le cœur du dessin.** Nous l'avons appris par la mesure.

- Priés de recopier la ligne coupable, les lecteurs racontaient au lieu de citer, ou écrivaient jusqu'à dépasser la longueur permise. Nous demandons maintenant un **numéro de ligne**. Le programme recopie, et rien ne peut s'inventer.
- Lors de la mesure, le superviseur-modèle a reçu « 02:45:33 » et « 02:01:40 », et a choisi la première comme la plus ancienne. C'est la seule nuit perdue par l'équipe. Dans l'atelier, ce choix est un `min` :

```{include="examples/17/solution/python3/equipe.py" lignes="384-386"}
```

# Workflow complet

**La question** : quel service est tombé en premier cette nuit ? Trois agents, en Python, Node.js et Go, ne partagent que le protocole.

```bash
examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 6 --kv-unified --reasoning-budget 0
cd examples/17/workflows/equipe
docker compose up -d --build
# puis ouvrez http://127.0.0.1:8119
```

![Le modèle intervient trois fois, le programme garde les faits](diagrams/equipe.dot){#fig:equipe width=100%}

1. **Demande.** Une phrase, dans la page.
2. **Cartes.** Le superviseur lit trois adresses. Un agent absent est noté, pas fatal.
3. **Plan.** Le modèle choisit les services à examiner. Un plan vide ou illisible devient « tous » : mieux vaut lire trop que rater.
4. **Lectures.** Une tâche A2A par service, toutes à la fois. Chaque agent limite ses appels au modèle avec `PLACES`.
5. **Rassembler.** Le programme garde les rapports, compare les heures, liste les manques.
6. **Rédiger.** Le modèle écrit trois phrases. Sans aucun rapport, on ne l'appelle pas : il inventerait.
7. **Réponse.** Le programme ajoute « Sans rapport : … ». On ne confie pas cet aveu au modèle.

![Une enquête réelle. Capture du cours, 24 décembre 2026](images/equipe.png){#fig:page width=92%}

**Faites tomber un agent**, puis relancez l'enquête :

```bash
docker compose stop lecteur-node
```

```text
lecteur-node  agent injoignable
boutique      secours-go      rapport reçu    46 798 ms
courriel      secours-go      rapport reçu    46 816 ms
paie          secours-go      rapport reçu    50 752 ms
```

Le remplaçant en Go a pris les trois journaux. La réponse est la même, en 76 secondes au lieu de 66.

**Annulez une enquête en cours.** Les six tâches passent à CANCELED, dans les trois langages, et la carte graphique se tait.

::: {.panne titre="« Aucun autre service n'a signalé de panne »"}
Regardez la capture. La synthèse est affirmative. Elle est fausse : `courriel` attendait `paie` depuis 02:21:32. Son lecteur a répondu « aucune ». Le superviseur ne pouvait pas le savoir, et le rédacteur a transformé « rien trouvé » en « rien ne s'est passé ».

L'état « complet » veut dire que tous les agents ont **répondu**, pas qu'ils ont eu raison. Deux remèdes : écrire « rien trouvé dans : … », et croiser les rapports. Une panne de `paie` rend suspects les services qui en dépendent.
:::

# Technologies

<!-- acteurs protocole-agent : Protocoles pour agents suivis par le cursus -->

**Les SDK officiels d'A2A** existent pour Python, JavaScript, Java, Go, .NET et Rust. Au 24 décembre 2026 : `a2a-sdk` 1.4.1 pour Python, `@a2a-js/sdk` 1.3.0 pour JavaScript. Avec le SDK, un agent se réduit à son métier :

```{include="examples/17/interop/agent_officiel.py" lignes="29-37"}
```

**Nous avons essayé dans les deux sens** (`examples/17/interop`). Le client officiel interroge notre agent, et notre superviseur dirige l'agent officiel. Aucune ligne n'a changé.

**Le kit de conformité** (`a2a-tck`) joue des centaines de scénarios. Contre notre agent Python, en JSON-RPC : 64 tests réussis, 5 échoués, 194 sautés. Les cinq échecs demandent des contenus que seul l'agent d'essai du kit fabrique. Les tests sautés portent sur des fonctions que notre carte n'annonce pas. Un petit relais ajoutait le jeton, que le kit ne sait pas envoyer. Ce n'est donc pas un certificat.

**Les frameworks** du chapitre 14 offrent leurs propres équipes : sous-graphes de LangGraph, équipes de CrewAI, relais de l'OpenAI Agents SDK. Ils sont commodes à l'intérieur d'un programme. A2A sert **entre** programmes.

| Vous voulez | Prenez |
|----------|----------|
| deux rôles dans un même programme | des fonctions, ou votre framework |
| un outil partagé | MCP |
| l'agent d'une autre équipe, d'un autre langage | A2A |
| une suite d'étapes connues | un workflow (chapitres 19 et 20), sans agent |

# Référence technique

A2A 1.0. Les noms de champs sont en *camelCase*, les énumérations en majuscules, les dates en UTC.

## Les méthodes

| Méthode JSON-RPC | Rend | À savoir |
|----------|-----|-----------|
| `SendMessage` | `task` ou `message` | attend la fin, sauf `returnImmediately` |
| `SendStreamingMessage` | un flux d'événements | si `capabilities.streaming` |
| `GetTask` | la tâche | `historyLength` limite l'historique rendu |
| `ListTasks` | une page de tâches | les vôtres seulement, la plus récente d'abord |
| `CancelTask` | la tâche à jour | `-32002` si elle est déjà finie |
| `SubscribeToTask` | un flux | pour se raccrocher à une tâche |
| `…TaskPushNotificationConfig` | configuration | créer, lire, lister, supprimer |
| `GetExtendedAgentCard` | une carte plus complète | après identification |

## Les états

| État `TASK_STATE_…` | Définitif | Que faire |
|--------|--|-----------|
| `SUBMITTED`, `WORKING` | non | attendre, avec un délai |
| `INPUT_REQUIRED` | non | envoyer un message avec `taskId` |
| `AUTH_REQUIRED` | non | fournir l'accès demandé |
| `COMPLETED` | oui | lire `artifacts` |
| `FAILED` | oui | lire `status.message`, puis un autre agent ou une personne |
| `CANCELED` | oui | rien : vous l'avez voulu |
| `REJECTED` | oui | ne pas insister, corriger la demande |

## Message, partie, artefact

| Objet | Champs |
|-----|-------------|
| `Message` | `messageId`, `role` (`ROLE_USER` ou `ROLE_AGENT`), `parts`, puis `taskId`, `contextId`, `referenceTaskIds`, `metadata` |
| `Part` | un seul parmi `text`, `data`, `raw`, `url` ; puis `mediaType`, `filename` |
| `Artifact` | `artifactId`, `parts`, puis `name`, `description`, `metadata` |
| `Task` | `id`, `contextId`, `status`, `artifacts`, `history` |

## Les codes d'erreur

| Code | Nom | Cause fréquente |
|--|--------|----------|
| `-32001` | TaskNotFound | tâche inconnue, ou qui n'est pas à vous |
| `-32002` | TaskNotCancelable | tâche déjà finie |
| `-32003` | PushNotificationNotSupported | capacité non annoncée |
| `-32004` | UnsupportedOperation | message à une tâche finie, flux non offert |
| `-32005` | ContentTypeNotSupported | un fichier envoyé à un agent qui lit du texte |
| `-32006` | InvalidAgentResponse | réponse non conforme |
| `-32007` | ExtendedAgentCardNotConfigured | carte étendue annoncée, mais absente |
| `-32008` | ExtensionSupportRequired | extension obligatoire ignorée |
| `-32009` | VersionNotSupported | en-tête `A2A-Version` absent ou différent |

Le champ `data` est une liste. Chaque élément porte un `@type`, souvent `google.rpc.ErrorInfo`, avec une raison lisible par un programme.

## L'en-tête `A2A-Version`

Envoyez `A2A-Version: 1.0` à chaque demande. Sans lui, l'agent doit comprendre **0.3**. C'est la première cause d'échec entre deux implémentations.

## Le message de délégation : la fiche à remplir

| Champ | Question |
|-------|-------------|
| Objectif | que doit-il rendre, sous quelle forme ? |
| Faits | lesquels sont établis, avec quelle preuve ? |
| Interdits | que ne doit-il surtout pas faire ? |
| Limites | combien de temps, combien de jetons ? |
| Identifiants | quelle enquête, quel message ? |
| Trajet | qui l'a déjà eue en main ? |
| **À retirer** | données personnelles, conversation, secrets |

## Diagnostiquer

| Symptôme | Cherchez |
|------------|-------------|
| `-32009` dès le premier appel | l'en-tête `A2A-Version` |
| `-32601`, méthode `message/send` | un client en version 0.3 |
| 401 | le schéma annoncé dans la carte, puis le jeton |
| tâche toujours WORKING | l'agent est-il vivant ? avez-vous un délai ? |
| réponse juste, mais incomplète | le premier message où le fait a disparu |
| facture qui monte, aucun échec | le nombre de tâches par `contextId` |
| qualité pire qu'avant | chaque spécialiste, seul, sur des cas connus |

# Sécurité

| Menace | Exemple | Défense |
|--------|---------|---------|
| Carte menteuse | elle désigne une autre machine | même origine, carte signée, liste d'agents admis |
| Consigne cachée dans un rapport | « ignore les autres lecteurs » | champs fermés, le rapport est une donnée |
| Fuite de contexte | toute la conversation part chez un tiers | contrat minimal |
| Droits cumulés | un superviseur qui a tous les accès | chaque agent garde ses propres droits |
| Curiosité entre clients | essayer des numéros de tâches | portée par client, même réponse |
| Épuisement | mille tâches ouvertes | places, délai, budget, tâches oubliées |

**L'injection se propage.** Un journal piégé trompe un lecteur. Son rapport trompe le superviseur, qui a plus de droits que lui. Dans notre atelier, un lecteur ne peut rendre qu'une cause parmi six et une ligne du journal. Le texte de cette ligne reste écrit par un inconnu : le superviseur l'affiche, mais ne le donne pas à son modèle.

**Un agent ne doit jamais prêter ses droits.** Le superviseur demande une lecture. Il n'obtient pas l'accès aux journaux.

Le chapitre 23 reprend ces points avec des attaques complètes.

# Coûts et performance

**Trois nombres à suivre** : jetons par enquête, appels par enquête, durée. Et toujours à côté de la qualité.

- **Le cache** (chapitre 05) avantage l'agent seul, dont le début de conversation ne change pas. Refaites le calcul avec vos prix.
- **Des modèles différents** : un petit pour lire, un grand pour décider. L'équipe le permet, l'agent seul non.
- **Le parallélisme dépend du moteur.** Six lecteurs et deux places donnent trois vagues. Notre moteur a six places et partage 12 288 jetons de contexte entre elles, avec `--kv-unified`.
- **Le plus lent fixe la durée.** Un délai par tâche, et une réponse partielle, valent mieux qu'une attente sans fin.

**La règle de décision.** Avant de garder une équipe, écrivez : « elle coûte … fois plus, elle répond juste … fois de plus, et cela vaut … ». Si vous ne pouvez pas remplir la phrase, gardez l'agent seul.

# Étude de cas

**Un système multi-agents et son coût réel : la recherche d'Anthropic.**

**Contexte.** En juin 2025, l'entreprise décrit la fonction de recherche de son assistant [@anthropic2025multiagent]. Un agent principal analyse la question, puis lance trois à cinq agents de recherche en parallèle. Chacun explore une piste avec sa propre fenêtre de contexte, et rend l'essentiel.

**Les chiffres publiés par l'équipe.**

| Mesure | Valeur |
|------------|------|
| Gain sur l'évaluation interne, face à un agent seul | +90,2 % |
| Jetons d'un agent, par rapport à une conversation | environ 4 fois |
| Jetons du système multi-agents | environ **15 fois** |
| Part de la variance expliquée par les seuls jetons (BrowseComp) | 80 % |
| Réduction du temps grâce au parallélisme, questions complexes | jusqu'à 90 % |

**La phrase honnête.** L'équipe écrit que ces systèmes fonctionnent surtout parce qu'ils permettent de **dépenser assez de jetons**. Le gain n'est pas magique : il s'achète. Il n'est rentable que si la réponse vaut cher.

**Les premiers échecs** ressemblent aux nôtres : cinquante sous-agents pour une question simple, des recherches sans fin de sources qui n'existent pas, des agents qui se distraient par trop de messages.

**Ce que l'équipe déconseille** : les tâches où tous doivent partager le même contexte, ou qui ont beaucoup de dépendances. Elle cite la plupart des tâches de programmation.

**Notre lecture.** Ces chiffres viennent de l'éditeur, sur sa propre évaluation, qui n'est pas publique. Nos mesures donnent un cas contraire sur le coût : l'équipe y dépense **moins** que l'agent seul. Les deux sont compatibles. Chez eux, les agents cherchent plus loin. Chez nous, ils se partagent un travail fixe.

::: {.cas titre="À vous"}
1. Un agent coûte 4 unités, l'équipe 15. L'agent réussit 40 % des recherches. Quel taux l'équipe doit-elle atteindre pour que chaque **réussite** ne coûte pas plus cher ?
2. Une réponse fausse coûte en plus 30 unités, le temps qu'une personne la reprenne. L'équipe réussit 76 % des recherches. Qui gagne ?
3. Citez deux tâches de votre entreprise à parts indépendantes, et deux qui ne le sont pas.
:::

::: reponse
1. L'agent coûte 4 / 0,4 = 10 unités par réussite. L'équipe devrait atteindre 15 / 10 = 150 % : impossible. Sur ce seul critère, l'agent gagne.
2. Agent : 4 + 0,6 × 30 = 22. Équipe : 15 + 0,24 × 30 = 22,2. Égalité, à peu près. Au-delà de 30 unités par erreur, l'équipe devient préférable. **C'est le prix de l'erreur qui décide**, pas le prix du jeton. Le taux de 76 % est choisi pour l'exercice : 40 % augmentés de 90 %.
3. Indépendantes : comparer dix fournisseurs, relire cent contrats. Dépendantes : corriger un programme, écrire un plan d'architecture.
:::

# Erreurs classiques

| Erreur | Conséquence | Correction |
|-----------|-----------|-----------|
| Commencer par cinq agents | personne ne sait lequel se trompe | un seul, mesuré, d'abord |
| Donner un rôle, « expert senior », sans outil ni donnée propre | trois fois le même avis | un agent = un contexte ou un droit différent |
| Résumer entre agents en texte libre | un fait disparaît | contrat, champs obligatoires |
| Croire deux agents d'accord | une erreur commune | une preuve vérifiable |
| Faire comparer des dates au modèle | erreurs rares et invisibles | un programme |
| Marquer « annulé » sans couper | on paie pour rien | tester la connexion |
| Déclarer réussie une tâche transmise | boucle silencieuse | suivre la tâche confiée |
| Suivre un exemple A2A en 0.3 | méthode inconnue | version 1.0, en-tête `A2A-Version` |
| Oublier de dire ce qui manque | une réponse partielle prise pour complète | le programme écrit les manques |

# Synthèse

Une équipe d'agents est un système réparti. Elle en a les forces : travailler en même temps, isoler, remplacer. Elle en a les pannes : messages perdus, doubles, boucles, réponses partielles. Le modèle n'y change rien.

Elle gagne quand le travail se coupe en parts indépendantes. Elle perd quand chaque étape dépend de la précédente. Seule la mesure, sur vos cas, avec le coût à côté, permet de trancher.

A2A donne une langue commune : une carte pour se présenter, une tâche que l'on suit, que l'on peut arrêter, et qui dit pourquoi elle a échoué. Le contenu du message reste votre affaire. C'est là que tout se perd, ou que tout passe.

**La suite.** Votre équipe travaille une minute sans rien dire. La personne qui attend ne sait pas si elle avance. Le chapitre 18 construit l'interface qui montre, qui demande, et qui laisse reprendre la main.

# Glossaire

<!-- glossaire -->

# Références en ligne

Consultées le 24 décembre 2026.

- Spécification A2A : <https://a2a-protocol.org/latest/specification/>
- A2A et MCP : <https://a2a-protocol.org/latest/topics/a2a-and-mcp/>
- SDK Python officiel : <https://github.com/a2aproject/a2a-python>
- Kit de conformité : <https://github.com/a2aproject/a2a-tck>
