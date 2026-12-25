# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitres 22 (observabilité), 26 (MLOps), 29 (AgentOps) |
| Chapitres liés | 03 et 25 (DevOps), 28 (LLMOps), 33 (projet) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les étapes d'un cycle AIOps | Cycle complété |
| Expliquer | Expliquer quand un seuil statique ne suffit plus | Exemple chiffré |
| Développer | Développer détection et corrélation | Incident regroupé en une seule alerte |
| Diagnostiquer | Diagnostiquer une cause racine à partir de preuves | Hypothèses écartées avec justification |
| Concevoir | Choisir les cycles Ops d'un projet | Matrice et arbre de décision défendus |

# Le problème

Il est 3 h 20. Le téléphone d'Inès sonne. Puis encore. Puis encore :

```text
boutique latence, boutique erreurs, facturation latence, api latence, paiement erreurs,
recherche latence, base latence, base connexions, api erreurs, facturation erreurs…
```

En une heure et demie, **192 alertes**. Six services sur onze. Inès coupe le son. Qui ne le ferait pas ?

Il n'y a pourtant qu'**une** panne. À 3 h 06, quelqu'un a réduit la limite de connexions de la base, de 200 à 20. Tout le reste en découle.

Au chapitre 22, nous avons appris à **voir** nos services. Au chapitre 29, à tenir un agent qui **répare**. Entre les deux, il manque quelqu'un : celui qui lit 192 alertes et dit « c'est la base, voici pourquoi ».

**La question de ce chapitre** : que peut faire un programme de cette nuit-là, et que doit-il laisser à Inès ?

L'**AIOps** (*artificial intelligence for IT operations*) est l'usage de l'IA pour aider à exploiter un système : détecter, regrouper, chercher la cause, proposer. Attention au sens. MLOps, LLMOps et AgentOps exploitent **de l'IA**. AIOps exploite **avec** l'IA.

::: attention
**Tout a été exécuté** le 25 décembre 2026, dans un parc de onze services **simulé**. Nous avons écrit le parc **et** le programme qui l'observe : les bons résultats de ce chapitre disent que la méthode fonctionne, pas qu'elle fera aussi bien chez vous. L'étude de cas donne des chiffres réels, bien plus modestes.
:::

# Concepts

## Un seuil fixe : commencer par là

« Prévenez-moi au-dessus de 200 connexions. » C'est clair, gratuit, et cela suffit souvent. Un disque plein à 95 % est grave à toute heure. Un service qui ne répond plus aussi. **Commencez toujours par un seuil fixe.**

Voyons quand il lâche. La base reçoit 40 connexions la nuit, 200 l'après-midi. Une panne les multiplie par trois (`01_seuil.py`) :

```text
          fausse alerte    panne à 3 h (128)   panne à 11 h (530)
seuil 120 12 h par jour    vue                 vue
seuil 150  9 h par jour    MANQUÉE             vue
seuil 230  0 h par jour    MANQUÉE             vue
```

Trop bas, il crie tout l'après-midi. Trop haut, il dort la nuit avec tout le monde. Aucun nombre ne convient, parce que « normal » **n'est pas un nombre**. C'est une habitude.

![Un jeudi : la panne de 3 h 10 reste sous le seuil, mais sort de l'habitude](images/habitude.png){#fig:habitude width=92%}

::: {.minilab titre="Mini-lab 1 : poser un seuil et compter les faux positifs (30 min)"}
`examples/30/mini-labs/1-seuil`. Quatre cases, deux questions, et parfois une réponse gênante : aucun seuil ne convient.
:::

## Apprendre l'habitude

Que vaut « normal » un lundi à 11 h ? Regardons les lundis précédents, à 11 h. Cela suffit : pas de réseau de neurones, une comparaison avec soi-même. On découpe la semaine en 168 heures, et chacune a sa propre habitude.

Reste un piège. Parmi ces quatre lundis, l'un était un jour de panne (`02_mediane.py`) :

```text
lundis : 100, 104, 98, 480
moyenne 196, écart-type 164
médiane 102, écart habituel 4.4
mesure 300 : à  0.6 écarts-types de la moyenne, à 44.5 écarts habituels de la médiane
```

La moyenne a **appris la panne** : 300 lui paraît banal. La médiane l'ignore. De la même façon, on remplace l'écart-type par l'**écart absolu médian** (MAD) : la médiane des écarts à la médiane. On le multiplie par 1,4826, afin qu'il vaille l'écart-type quand tout est régulier.

::: question
« Et si une série est parfaitement plate ? »
:::

::: reponse
Son écart habituel vaut zéro, et le moindre frémissement devient infini. On met un plancher : ici, 5 % de la valeur centrale. Sans lui, la première nuit calme réveille tout le monde.
:::

::: {.minilab titre="Mini-lab 2 : détecter une anomalie saisonnière (30 min)"}
`examples/30/mini-labs/2-saison`. Cinq cents un dimanche à 3 h, c'est la sauvegarde. Un lundi à 11 h, c'est une panne.
:::

## Pannes rares, alertes fausses

On vous vend un détecteur « juste à 99 % ». Avec 25 mesures toutes les cinq minutes, cela fait 7 200 relevés par jour. Sept sont vraiment anormaux (`03_rares.py`) :

```text
détecteur juste à 99.00% :   72 fausses alertes, et   9% des alertes disent vrai
détecteur juste à 99.99% :    1 fausses alertes, et  91% des alertes disent vrai
```

Neuf alertes vraies sur cent, et le détecteur n'a pas menti. **Plus la panne est rare, plus l'alerte est fausse.** Deux mesures décrivent donc un détecteur, jamais une seule :

- la **précision** : quand il sonne, a-t-il raison ?
- le **rappel** : quand il y a une panne, sonne-t-il ?

Le remède le moins cher est d'attendre. Un relevé sur cent est faux par hasard ? Exigeons-en plusieurs de suite (`04_suite.py`) :

```text
             fausses alertes par mois, pour 25 mesures    panne vue après
1 de suite   2175                                          0 à 5 minutes
2 de suite     25                                          5 à 10 minutes
3 de suite      0                                         10 à 15 minutes
```

Le silence se paie en minutes. Nous avons choisi trois.

::: arret
Votre service rend une erreur sur mille en temps normal. Il passe à deux sur mille. Faut-il réveiller quelqu'un ? *Cela dépend du temps que cela dure. C'est la question du budget d'erreur : l'exemple `07_budget.py` la calcule, et le chapitre 22 l'a posée.*
:::

## Regrouper : la carte, pas l'horloge

192 alertes, combien de pannes ? Première idée : tout ce qui sonne en même temps va ensemble. Mais deux pannes sans rapport peuvent tomber la même minute (`05_regrouper.py`) :

```text
une alerte, un appel : 7 appels
par le temps : [api, base, boutique, entrepôt, facturation, rapports]
par la carte : [entrepôt, rapports]   [api, base, boutique, facturation]
```

Par le temps, l'entrepôt disparaît dans le bruit de la base. Il faut une **carte** : qui dépend de qui. C'est la **corrélation par topologie**.

![Six services souffrent. Tous dépendent, de près ou de loin, de la base](diagrams/carte.dot){#fig:carte width=80%}

Deux services sont liés si l'un dépend de l'autre, ou s'ils s'appuient directement sur le même. Une alerte qui touche deux groupes les fusionne : c'était le même incident.

::: question
« Et si la carte est fausse ? »
:::

::: reponse
Elle le sera. Une dépendance oubliée coupe un incident en deux ; une dépendance morte en colle deux. Tirez-la des traces du chapitre 22, qui montrent qui appelle **vraiment** qui, et non d'un schéma dessiné l'an dernier.
:::

## Le premier qui crie n'est pas le coupable

Tentation suivante : la première alerte désigne la cause. La base tombe, l'api souffre une seconde après, la boutique deux. Mais chaque service est relevé toutes les cinq minutes, à son propre rythme (`06_premier.py`) :

```text
premier à crier : base 34%, api 33%, boutique 32%
```

Un tirage au sort. On cherche donc autre chose : **quel service, s'il était malade, expliquerait tous les autres ?** Et on additionne des indices :

| Indice | Points | Pourquoi |
|------|---|------|
| explique N services sur M | 100 × N / M | une panne descend la carte |
| est lui-même en alerte | + 30 | un malade a des symptômes |
| en alerte 15 minutes après les autres | − 20 | une cause précède |
| changement dans l'heure d'avant | + 40 | beaucoup de pannes suivent une modification |

Les points classent. Ils ne prouvent rien. C'est pourquoi chaque cause garde ses phrases **pour** et **contre** :

```text
cause probable : base, 170 points
  + explique 6 services sur 6
  + en alerte : connexions, latence
  + changement 840 s avant : limite de connexions : 200 → 20
écartée : stockage, 100 points
  + explique 6 services sur 6
  - aucune alerte sur ce service
```

Lisez « stockage ». Il explique tout, lui aussi. Il est écarté pour une **raison**, que vous pouvez contester. Un score nu ne se conteste pas.

::: {.panne titre="Ce qui se passe souvent en même temps"}
Un changement **après** le début de la panne ne l'a pas causée. Cela semble évident. À 3 h 30, avec « nouvelle bannière déployée » en haut de l'écran, cela l'est moins. Notre programme le range toujours dans les « contre ».
:::

## Proposer, sans jouer au héros

Un **runbook** est une procédure écrite d'avance : si ceci, faire cela. Le plus souvent, c'est une phrase dans un wiki. Pour devenir un programme, elle doit répondre à cinq questions :

1. S'applique-t-elle **encore** ? L'alerte date de plusieurs minutes.
2. Qui accepte ?
3. Quel est le geste, **un seul** ?
4. Comment sait-on que cela a **marché** ? Pas par le code de retour : par la mesure.
5. Et sinon, qui appelle-t-on ?

Quand aucune cause ne se détache, ou qu'aucun runbook n'existe, le programme ne propose **rien**, et dit pourquoi. C'est une réponse utile : Inès gagne vingt minutes de recherche, et garde la décision.

::: {.minilab titre="Mini-lab 3 : transformer une procédure en runbook exécutable (30 min)"}
`examples/30/mini-labs/3-runbook`. La phrase du wiki tenait en une ligne. Pourquoi le programme en fait-il vingt ?
:::

# Architecture

## Une nuit, pas à pas

Quatre rôles se partagent la nuit. Un seul d'entre eux touche aux services, et seulement après un « oui ».

![De la panne à la réparation : le programme propose, Inès décide](diagrams/nuit.puml){#fig:nuit width=78%}

| Choix | Pourquoi |
|------|---------|
| Des statistiques pour détecter, pas un modèle de langage | 7 200 relevés par jour, une réponse exacte et gratuite |
| Une carte écrite, versionnée | on peut la relire et la corriger |
| Des preuves à côté des points | une personne doit pouvoir dire non |
| Un geste seulement s'il est écrit d'avance | à 3 h, on n'improvise pas |
| Le veilleur n'a **aucun droit** d'agir | celui qui observe ne répare pas |

## Où placer un modèle de langage ?

Pas à la détection : ce serait lent, cher et approximatif. Pas à la décision : le chapitre 29 a dit pourquoi. Il est utile là où il faut **lire** et **écrire** : résumer des journaux, rédiger l'explication, retrouver un incident semblable. Et ce qu'il écrit se vérifie : une cause prise dans une liste, des preuves numérotées qui existent.

# Workflow complet

![Neuf étapes, et une boucle](diagrams/cycle.dot){#fig:cycle width=100%}

Tout est dans `examples/30/workflows/nuit`. Aucun modèle n'est nécessaire, sauf au nœud 6.

## Nœud 1 : relever

```text
$ python3 parc.py --panne connexions > nuit.jsonl
{"mesure": "connexions", "service": "base", "t": 2729400, "v": 280.27}
{"changement": "limite de connexions : 200 → 20", "service": "base", "t": 2728560}
```

Cinq semaines, 252 000 relevés. Mesures, alertes et **changements** entrent par la même porte. Le troisième est le plus souvent oublié : branchez-y vos livraisons, vos réglages, vos tâches planifiées.

## Nœuds 2 et 3 : apprendre, détecter

```{include="examples/30/solution/python3/veilleur.py" lignes="67-72"}
```

Trop peu de passé ? `None`, et le programme **se tait**. Il ne sait pas encore, et il le dit. Un nouveau service reste donc sans détection pendant ses premières semaines : gardez-lui des seuils fixes.

## Nœud 4 : regrouper

```{include="examples/30/solution/python3/veilleur.py" lignes="86-93"}
```

## Nœud 5 : chercher la cause

```{include="examples/30/solution/python3/veilleur.py" lignes="109-119"}
```

Les candidats ne sont pas seulement les services en alerte, mais **tout ce dont ils dépendent**. Un coupable peut être muet.

## Nœud 6 : expliquer

C'est la seule place du modèle de langage : **choisir dans une liste, citer des preuves numérotées, écrire une phrase**. Un modèle de 4 milliards de poids, sur un poste, a reçu vingt-trois faits. Il répond :

```text
$ python3 expliquer.py connexions
 2. base : connexions, latence anormal à +0 min
 8. changement sur base à -14 min : limite de connexions : 200 → 20
[…]
{"cause": "base", "preuves": [2, 3, 4, 5, 6],
 "phrase": "La base est en alerte avec une baisse drastique des connexions, causant des pannes en cascade […]"}
reproches : aucun
```

La cause est juste. Le programme a vérifié que les preuves existent et parlent de la base. Relisez pourtant la phrase.

::: {.question}
« Une baisse drastique des connexions » ?
:::

::: {.reponse}
Elles ont **augmenté** : 280 au lieu d'une quarantaine. Le fait numéro 2 dit « anormal », sans dire dans quel sens. Le modèle a comblé le trou. Et il n'a pas cité la preuve 8, la plus utile. Aucun contrôle ne pouvait voir l'erreur : il vérifie les numéros, pas le sens. Deux remèdes : donner le sens et la valeur dans les faits, et toujours afficher les preuves **à côté** de la phrase.
:::

Trouve-t-il mieux que nos points ? Vingt-quatre pannes, trois de chaque sorte :

| Qui cherche la cause | Bonne cause | Preuves correctement citées |
|---|--|--|
| Nos points | 20 sur 24 | toutes, par construction |
| Le modèle, avec les faits seuls | 18 sur 24 | 20 sur 24 |
| Le modèle, avec les faits et nos points | 20 sur 24 | 24 sur 24 |

: Programme et modèle, sur les mêmes pannes {#tbl:expliquer}

Match nul ? Regardez **où** ils se trompent. Le modèle rate les trois pannes de la file. Nos points ratent les trois entrepôts muets, que le modèle trouve : il accuse celui dont les autres dépendent et qui ne dit plus rien.

Quand les deux sont d'accord, ils ont raison **16 fois sur 16**. Sur les 8 désaccords, l'un des deux avait raison à chaque fois.

::: {.retenir}
Deux avis différents valent mieux qu'un avis plus sûr de lui. **Leur désaccord est une information** : montrez les deux causes, et ne proposez aucun geste.
:::

Vingt-quatre pannes simulées, un seul modèle : c'est une piste à vérifier chez vous, pas une loi.

## Nœuds 7 et 8 : proposer, vérifier

```text
$ python3 nuit.py connexions
03 h 20  incident ouvert : base, boutique, facturation
03 h 25  cause probable : base, 170 points
           + explique 4 services sur 4
           + en alerte : connexions, latence
           + changement 840 s avant : limite de connexions : 200 → 20
           écartée : stockage, 100 points
03 h 25  proposé : RB-12 connexions épuisées
  agrandir_reserve base
  réparé : base connexions, base latence, de nouveau comme d'habitude

vue en 10 min, comprise en 15 min, rétablie en 30 min (réparé)
```

Si Inès refuse, ou ne répond pas, la panne dure ses quatre-vingt-dix minutes.

::: {.panne titre="Notre premier runbook est tombé dans le piège du chapitre"}
Sa première question était : « y a-t-il plus de 200 connexions ? ». Un seuil fixe, réglé pour le jour. À 3 h, la base en panne en comptait 160. Le runbook a répondu « inutile : les connexions sont redevenues normales », et n'a rien réparé. Nous avions passé une heure à expliquer pourquoi les seuils fixes échouent la nuit. La question est devenue : « est-ce **encore anormal**, à cette heure-ci ? »
:::

Avec la panne « cache », le programme change d'avis sous vos yeux :

```text
03 h 25  aucun geste proposé : aucun runbook pour cache. On appelle l'astreinte.
03 h 30  cause probable : cache, 170 points
03 h 30  proposé : RB-05 cache froid
```

Cinq minutes plus tôt, le cache n'était qu'un suspect muet. Une preuve est arrivée. **Un diagnostic précoce est provisoire** : dites-le à la personne que vous réveillez.

## Nœud 9 : en tirer la leçon

```text
$ python3 retour.py
vue         12 min en moyenne, 6 nuits sur 6
comprise    19 min en moyenne, 6 nuits sur 6
retabli     63 min en moyenne, 6 nuits sur 6

À faire, par quelqu'un, avec une date :
  [migration] entrepot est muet : lui ajouter une mesure
  [version] écrire un runbook pour api, ou décider qu'il n'en faut pas
```

Les trois durées ont des noms : délai de détection (**MTTD**), de diagnostic, de rétablissement (**MTTR**). Une moyenne cache une longue nuit : regardez aussi la pire.

# Que vaut ce veilleur ?

Une bonne nuit ne prouve rien. Huit pannes, douze heures différentes, soit 96 semaines simulées, avec deux changements innocents dans chacune :

| Panne | Alertes → incidents | « Le premier qui crie » | Carte seule | Carte et changements | Geste proposé |
|---|---|---|---|---|---|
| connexions | 192 → 1 | 1/12 | 12/12 | 12/12 | 12 bons |
| disque | 224 → 1 | 1/12 | 12/12 | **10/12** | 10 bons, 2 aucun |
| file | 160 → 1 | 2/12 | 12/12 | 12/12 | 12 bons |
| cache | 80 → 1 | 2/12 | 12/12 | 12/12 | 12 bons |
| version | 64 → 1 | 2/12 | 12/12 | 12/12 | aucun |
| requête | 48 → 1 | 5/12 | 12/12 | 12/12 | aucun |
| muet | 32 → 1 | 0/12 | 0/12 | **0/12** | aucun |
| migration | 32 → 1 | 0/12 | 0/12 | **11/12** | aucun |
| **ensemble** | | **14 %** | **75 %** | **84 %** | aucun mauvais geste |

: La bonne cause est-elle en tête ? 96 semaines simulées {#tbl:mesures}

Quatre leçons :

- **La carte fait l'essentiel.** Sans elle, on tire au sort.
- **Les changements aident quand le coupable se tait** (« migration »), et trompent parfois (« disque » : un changement innocent est tombé sur la base).
- **Ce qui n'est pas mesuré ne sera pas accusé.** L'entrepôt « muet » n'est jamais en tête. Il est pourtant deuxième, avec la mention « aucune alerte sur ce service ».
- **Aucun mauvais geste**, même quand la cause est fausse. Un runbook exige sa propre alerte : c'est cette seconde serrure qui protège.

Et les semaines **sans** panne ?

| Semaine | Seuils fixes (moyenne + 3 écarts-types) | Veilleur | Incidents ouverts à tort |
|---|---|---|---|
| calme | 280 alertes | 0 | 0 |
| jour férié | 271 | 81 | **6** |
| promotion | 988 | 150 | **9** |

: Fausses alertes en une semaine {#tbl:fausses}

::: retenir
**Une anomalie n'est pas une panne.** Le vendredi férié est réellement inhabituel : le programme a raison, et il dérange pour rien. Il lui manque le calendrier, que tout le monde connaît sauf lui. Prévenez-le, comme pour une maintenance.
:::

# Cinq cycles, un incident

Vous avez maintenant vu les cinq. Un même fait, « la limite de connexions est passée de 200 à 20, et la boutique est tombée », ne pose pas la même question à chacun :

| | DevOps | MLOps | LLMOps | AgentOps | AIOps |
|---|---|---|---|---|---|
| Question | qui a livré ce réglage ? | la prévision l'a-t-elle vu ? | l'explication est-elle fidèle ? | le geste était-il permis ? | aurait-on pu le voir plus tôt ? |
| Versionné | code, réglages | données, modèle | consigne, modèle, index | politique, outils | carte, runbooks, réglages |
| Déclencheur | un commit | une dérive | un changement de consigne ou de fournisseur | une mission | une alerte |
| Tests | unitaires, intégration | jeu mis de côté | questions notées | simulation, outils cassés | nuits rejouées |
| Mis en service si | tests verts, revue | meilleur que l'ancien | aucune question perdue | aucun dégât | plus de vraies, moins de fausses |
| Surveillé | erreurs, latence | écart des données | qualité, coût | refus, incidents | précision, rappel, délais |
| Retour arrière | version d'avant | modèle d'avant | ensemble d'avant | défaire, puis descendre d'un niveau | revenir aux seuils fixes |
| Responsable | l'équipe du service | l'équipe données | l'équipe produit | qui signe le niveau | l'astreinte |
| Coût dominant | temps de construction | données étiquetées | jetons | accords, dégâts | attention des personnes |

: Le même incident, vu par les cinq cycles {#tbl:cinq}

![Quels cycles pour ce projet ? Cinq questions, dans l'ordre](diagrams/cycles.dot){#fig:cycles width=100%}

Les quatre premiers **s'empilent** : pas de LLMOps sans DevOps. Le cinquième se pose **à côté**, et sert tous les autres. Et la bonne réponse est parfois « un seul » : un site vitrine n'a besoin que de DevOps.

## La boucle du fil rouge

![Le modèle prévoit, la veille relie, le superviseur juge, une personne décide](diagrams/boucle.dot){#fig:boucle width=100%}

`fil-rouge/veille` relève la santé des services, interroge le modèle du chapitre 26, regroupe, et **propose** au superviseur du chapitre 29. Elle n'a aucun droit d'agir. Un essai le montre : le modèle prévoit que le disque de la base sera plein, la veille propose une purge, le superviseur **refuse**, car la base est hors de son périmètre. Chacun a fait son travail.

# Technologies

| Besoin | Notre choix | Autre choix | Quand changer |
|---|----|------|------|
| Seuils et regroupement | nos règles | Prometheus et Alertmanager (chapitre 22) | tout de suite, en production |
| Détecter l'inhabituel | médiane par heure de la semaine | vmanomaly de VictoriaMetrics, apprentissage de Grafana Cloud | des milliers de séries à suivre |
| Carte des dépendances | un fichier | graphe tiré des traces OpenTelemetry | dès que le fichier ment |
| Chercher la cause | des points et des preuves | modèle de langage qui classe | des centaines de changements par heure |
| Exécuter | un petit moteur | Ansible, Temporal (chapitre 20), superviseur (chapitre 29) | gestes longs ou à plusieurs étapes |

**Alertmanager** sait déjà faire trois choses que l'on réinvente souvent : le **groupement** (des alertes semblables, une seule notification), l'**inhibition** (taire une alerte quand une autre, plus grave, sonne déjà) et les **silences** (se taire pendant une durée). Avec une carte simple, l'inhibition suffit parfois.

**Ce que nous avons pratiqué ici** : nos programmes, dans le parc simulé. Les autres outils de ce tableau sont décrits d'après leur documentation. vmanomaly demande une licence d'entreprise.

# Référence technique

## Les événements du veilleur

| Entrée, une ligne JSON | Effet |
|----------|--------|
| `{"mesure": "latence", "service": "api", "t": 300, "v": 61.2}` | compare à l'habitude ; peut répondre une alerte |
| `{"alerte": "erreurs", "service": "api", "t": 300}` | alerte venue d'ailleurs : rejoint un incident |
| `{"changement": "api 5.12", "service": "api", "t": 300}` | retenu, pour la recherche de cause |
| `{"bilan": true}` | tous les incidents, avec causes et geste |

`t` ne recule jamais. Une ligne fausse donne `{"erreur": "ligne 7 : …"}`, et le veilleur continue.

## Les règles, à la lettre

| Règle | Définition |
|---|--------|
| Case | heure de la semaine : partie entière de `t` / 3600, modulo 168 |
| Passé | les points de la même case, des `memoire` semaines précédentes ; jamais la semaine en cours |
| Centre, échelle | médiane ; plus grand de 1,4826 × MAD, `plancher` × centre, 0,001 |
| Anormal | écart d'au moins `seuil` échelles, en haut **ou en bas** |
| Alerte | dès `suite` relevés anormaux de suite ; annoncée une fois |
| Liés | même service, l'un dépend de l'autre, ou une dépendance **directe** commune |
| Incident | alertes liées, séparées de `fenetre` secondes au plus |
| Candidats | les services en alerte, et tout ce dont ils dépendent |
| Geste | première cause devant la deuxième d'au moins `marge`, et runbook dont l'alerte a sonné |

## Les réglages

```{include="examples/30/donnees/topologie.json" lignes="15-16"}
```

| Réglage | Plus grand, on gagne | on perd |
|---|------|------|
| `seuil` | du silence | les petites pannes |
| `suite` | du silence | cinq minutes par cran |
| `memoire` | de la stabilité | la vitesse d'adaptation à une nouvelle habitude |
| `fenetre` | des incidents entiers | deux pannes voisines se confondent |
| `marge` | de la prudence | des gestes utiles : 46 bons gestes avec 10 points, 27 avec 40 |

## Alerter sur le budget d'erreur

Les alertes du veilleur disent « c'est inhabituel ». Celles-ci disent « les utilisateurs souffrent ». Pour un objectif de 99,9 % sur trente jours, le *SRE Workbook* de Google [@google2018alerting] conseille :

| Geste | Fenêtre longue | Fenêtre courte | Vitesse | Budget consommé |
|---|---|---|---|---|
| réveiller | 1 heure | 5 minutes | 14,4 | 2 % |
| réveiller | 6 heures | 30 minutes | 6 | 5 % |
| ouvrir un ticket | 3 jours | 6 heures | 1 | 10 % |

La **vitesse** est le rapport entre les erreurs mesurées et les erreurs permises. À 14,4, le budget d'un mois disparaît en cinquante heures. La fenêtre courte sert à **arrêter** l'alerte dès que c'est réparé.

## Que surveiller, sur le veilleur lui-même ?

| Signal | Alerte de départ | Premier geste |
|----|---|-------|
| précision des réveils | sous 50 % sur un mois | relever `suite`, relire les cinq dernières fausses alertes |
| pannes signalées par un utilisateur | 1 | quelle mesure manquait ? |
| causes corrigées par l'astreinte | 30 % | la carte est-elle à jour ? |
| gestes refusés | 20 % | le runbook a vieilli |
| alertes tues par une maintenance | le double de l'habitude | que cache cette fenêtre ? |
| plus aucun relevé | 15 minutes | le veilleur est peut-être mort : qui le surveille ? |

## Commandes

```bash
cd examples/30/workflows/nuit
python3 parc.py --panne disque > nuit.jsonl
TOPOLOGIE=../../donnees/topologie.json python3 ../../solution/python3/veilleur.py < nuit.jsonl
python3 nuit.py PANNE [--refuser]       # connexions, disque, file, cache, version, requete, muet, migration
python3 retour.py
python3 evaluer.py --essais 12          # quatre minutes
LLM_BASE_URL=… LLM_MODEL=… python3 expliquer.py connexions
```

# Sécurité

- **Les alertes sont des entrées, donc une attaque possible.** Qui peut inventer « la file ne répond plus » peut la faire redémarrer. Le service du fil rouge exige un jeton pour tout événement.
- **Un journal d'application peut contenir une consigne** pour le modèle qui le résume (chapitre 23). Le modèle n'a ici ni outil, ni droit : il choisit dans une liste.
- **Une fenêtre de maintenance est une cachette.** Tout ce qui s'y passe est tu. Un attaquant patient agira le dimanche à 3 h. Comptez les alertes tues, et regardez ce nombre.
- **La télémétrie parle** : noms internes, adresses, parfois des données de clients. Avant de l'envoyer à un service extérieur, relisez le chapitre 24.
- **Le veilleur n'a aucun droit d'agir.** Il propose. Un autre programme juge, une personne accepte.

# Coûts et performance

- **Détecter est presque gratuit** : 252 000 relevés, cinq semaines de parc, trois secondes en Python.
- **La mémoire grandit avec les séries**, pas avec les pannes. Mille services de vingt mesures font vingt mille habitudes de 168 cases. Méfiez-vous des étiquettes à valeurs infinies : une série par utilisateur, et tout s'effondre.
- **Ce qui coûte, c'est l'attention.** Dix fausses alertes par nuit, et la onzième, la vraie, ne sera pas lue.
- **Le vrai prix est l'entretien** : la carte, les runbooks, le calendrier. Sans responsable, tout cela ment au bout de six mois.

# Étude de cas

::: {.cas titre="Meta, juin 2024 : un modèle qui trouve la cause, quatre fois sur dix"}
Une très grande base de code, des milliers de changements, une enquête qui s'ouvre. Lequel est en cause ? Meta décrit un système en deux temps [@meta2024rca]. Des **règles** réduisent les milliers de changements à quelques centaines : qui possède ce code, qui l'appelle ? Puis un **modèle de langage**, affiné sur d'anciennes enquêtes, en retient cinq.
:::

![Les règles d'abord, le modèle ensuite, une personne à la fin](diagrams/meta.dot){#fig:meta width=100%}

**Le résultat annoncé : 42 %.** Lisons la phrase entière. Dans 42 % des enquêtes rejouées, avec les seules informations disponibles **au début**, la vraie cause figurait **parmi les cinq** propositions. Donc, près de six fois sur dix, elle n'y était pas.

Est-ce mauvais ? Non, si l'on demande le bon service : lire cinq changements au lieu de plusieurs centaines. Oui, si l'on imagine un agent qui annule tout seul le premier de la liste.

**Le risque est nommé** par les auteurs : le système peut suggérer de fausses causes et égarer les ingénieurs. Leur parade est la même que la nôtre : des résultats que l'on peut refaire à la main, et **se taire** quand la confiance est faible.

Deux autres repères, pour rester humble :

- **RCACopilot**, chez Microsoft [@chen2023rcacopilot] : exactitude jusqu'à 0,766 sur un an d'incidents. Mais il s'agit de prédire la **catégorie** de la cause, après une collecte de diagnostics écrite pour chaque type d'alerte.
- **OpenRCA**, un banc d'essai public [@xu2025openrca] : 335 pannes de trois logiciels d'entreprise, 68 Go de télémétrie. Le meilleur modèle testé alors en résolvait **11,34 %**.

::: attention
42 %, 76,6 %, 11,34 % : ces trois nombres ne se comparent pas. Cinq réponses permises, une catégorie, une cause exacte. Quand on vous présente un taux, demandez toujours : **de quoi, parmi combien, et avec quelles informations ?** Nos 84 % viennent d'un parc que nous avons construit.
:::

Les auteurs du livre SRE de Google écrivaient, bien avant ces modèles, qu'ils évitaient les systèmes « magiques » qui apprennent les seuils ou devinent la causalité [@ewaschuk2016monitoring]. Leur critère reste le bon : une page qui sonne doit demander un geste, tout de suite, à une personne.

::: arret
1. Votre direction lit « 42 % » et veut brancher l'annulation automatique. Que répondez-vous ? *La cause est parmi cinq propositions, quatre fois sur dix. En annuler une au hasard casserait surtout des changements innocents.*
2. Pourquoi mesurer avec les informations du **début** de l'enquête ? *Après coup, tout est évident. C'est au début que l'on a besoin d'aide.*
3. Quelle est, dans notre programme, la pièce qui correspond aux règles de Meta ? *La carte : elle élimine sans rien deviner.*
:::

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|------|------|------|
| Commencer par l'IA | un détecteur opaque de plus | seuils fixes d'abord, sur ce qui touche les utilisateurs |
| Apprendre sur des jours de panne, avec une moyenne | la panne devient normale | médiane et MAD |
| Regrouper par l'heure | deux pannes, un seul nom | la carte |
| Accuser le premier qui crie | un tirage au sort | qui explique les autres ? |
| Un score sans raisons | personne n'ose le contredire | pour, contre, écartées |
| Un runbook sans vérification | « redémarré avec succès », et toujours en panne | regarder la mesure |
| Oublier les jours fériés | neuf incidents un jour de promotion | un calendrier |
| Juger sur une belle nuit | la suivante sera différente | rejouer des dizaines de nuits |

## Incident : la détection réagit à la maintenance hebdomadaire

::: {.incident titre="Dimanche 25 octobre 2026, 4 h"}
**Le signalement.** Sept services en alerte, 84 alertes, Inès réveillée. À 5 h, tout rentre dans l'ordre, seul. « Une panne éclair », note le compte rendu. Dossier : `examples/30/incident`. Trente minutes.
:::

**Première piste, à écarter** : une vraie panne courte. Elle a duré une heure, à la minute près. Les pannes n'ont pas de montre.

**Deuxième piste** : la sauvegarde du dimanche. Oui, mais elle passe toutes les semaines, et la fenêtre de maintenance est là pour cela. Pourquoi ce dimanche-ci ?

**L'indice** est une heure plus tôt. À 2 h 10 UTC, sept services vont **trop bien** :

```text
02 h 10   base latence                12.4      61.7    -10.9
02 h 10   stockage latence             4.3      32.2    -17.4

alertes tues par la fenêtre de maintenance : 70
incident de 03 h 00 à 03 h 55 : 84 alertes, 7 services
```

Le veilleur attendait la sauvegarde, et elle n'est pas venue. La fenêtre a fait taire 70 alertes « trop calme ». Personne ne regarde ce nombre.

![Une heure de Paris, deux heures UTC](diagrams/incident.dot){#fig:incident width=100%}

**La cause.** La sauvegarde part à 4 h, **heure de Paris**. La fenêtre a été écrite en septembre : « 2 h UTC ». C'était vrai en septembre. Dans la nuit du 25 octobre, la France passe à l'heure d'hiver, et 4 h à Paris devient 3 h UTC.

**Première correction** : calculer la fenêtre à l'heure de Paris. Rejouons :

```text
$ python3 jouer_incident.py --fenetre
incident de 02 h 10 à 02 h 55 : 70 alertes, 7 services
astreinte réveillée
```

L'alerte a seulement changé d'heure ! La fenêtre n'était pas seule à connaître 2 h UTC. **L'habitude apprise aussi**, et elle attendra la sauvegarde à cette heure-là pendant quatre semaines encore.

**Deuxième correction** : garder les deux fenêtres, l'ancienne et la nouvelle, le temps que la mémoire se renouvelle. L'astreinte dort. Le prix : deux heures sans yeux le dimanche.

**Pour ne plus y penser** : que la sauvegarde **annonce** elle-même son début et sa fin, comme un changement. Une horloge devine, un événement sait. Et que son **absence** soit une alerte à part entière : une sauvegarde qui n'a pas tourné mérite mieux qu'un silence.

::: retenir
Un système qui apprend garde des copies cachées de vos anciennes décisions. Corriger le réglage ne suffit pas : demandez-vous **qui d'autre l'a appris**.
:::

# Synthèse

::: retenir
- **Seuil fixe d'abord.** L'habitude ensuite, quand « normal » dépend de l'heure.
- Médiane et MAD : une journée folle ne doit rien apprendre.
- Une alerte rare est souvent fausse : précision **et** rappel.
- Regrouper par la **carte**. Le premier qui crie n'est pas le coupable.
- Des preuves pour et contre, plutôt qu'un score.
- Un runbook vérifie avant, agit une fois, vérifie après, puis appelle.
- Une anomalie n'est pas une panne. Un calendrier vaut un modèle.
- DevOps, MLOps, LLMOps, AgentOps s'empilent ; AIOps les sert tous.
:::

La boucle est fermée : la plateforme se regarde, prévoit, relie, propose, et une personne décide. Les chapitres 31 et 32 ouvrent deux spécialités, le code et les sens. Le chapitre 33 vous confie l'ensemble.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Meta, l'IA au service de l'enquête : <https://engineering.fb.com/2024/06/24/data-infrastructure/leveraging-ai-for-efficient-incident-response/>
- RCACopilot : <https://arxiv.org/abs/2305.15778>
- OpenRCA : <https://iclr.cc/virtual/2025/poster/32093> et <https://github.com/microsoft/OpenRCA>
- Google SRE, surveiller des systèmes répartis : <https://sre.google/sre-book/monitoring-distributed-systems/>
- Google SRE, alerter sur les objectifs : <https://sre.google/workbook/alerting-on-slos/>
- Alertmanager : <https://prometheus.io/docs/alerting/latest/alertmanager/>
- Signaux OpenTelemetry : <https://opentelemetry.io/docs/concepts/signals/>
- vmanomaly : <https://docs.victoriametrics.com/anomaly-detection/>
- Grafana Cloud, outils d'IA : <https://grafana.com/docs/grafana-cloud/machine-learning/>

Les adresses ont été consultées le 25 décembre 2026.
