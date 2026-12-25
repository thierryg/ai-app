# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 13 h encadrées (cours 3 h, démonstration 2 h, pratique 7 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Bases d'apprentissage automatique ; chapitres 03 (CI), 10 (données), 21 (évaluation) |
| Chapitres liés | 22 (observabilité), 25 (déploiement), 27 (adapter un modèle), 28 (LLMOps), 30 (AIOps) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer étapes et artefacts du cycle MLOps | Cycle redessiné avec ses retours |
| Expliquer | Expliquer dérive des données et dérive du concept | Distinguer les deux sur des courbes |
| Développer | Développer un pipeline du jeu de données au service | Reproductible depuis un commit |
| Diagnostiquer | Diagnostiquer un écart entre entraînement et service | Variable fautive trouvée |
| Concevoir | Concevoir une politique de réentraînement | Déclencheurs, contrôles et retour arrière définis |

# Le problème

Sofia a construit un modèle qui prévoit quels disques vont se remplir. Il est bon. L'astreinte dort mieux. Sofia change d'équipe.

Huit mois plus tard, les disques des journaux débordent les uns après les autres. Le modèle ne dit rien. Le service répond, vite, sans erreur. Tous les voyants sont verts.

On veut refaire le modèle. Un dossier contient `modele_final_v2_OK.pkl`. Avec quelles données ? Une extraction de mars, ou d'avril. Quels réglages ? Ceux du carnet de Sofia, mais dans quel ordre a-t-elle exécuté les cellules ? Personne ne sait refaire ce fichier. Personne ne sait non plus s'il a été bon un jour.

Un programme ordinaire ne s'use pas. Le même code, les mêmes entrées : la même réponse, dans dix ans. Un modèle, si. Lui n'a pas changé d'un octet. **C'est le monde qui a bougé.**

**La question de ce chapitre** : comment garder un modèle juste quand les données changent ? Et comment savoir qu'il ne l'est plus ?

::: attention
**Tout a été exécuté**, le 25 décembre 2026, avec scikit-learn 1.10.0, MLflow 3.19.0, DVC 3.67.1 et Evidently 0.7.23. Le parc de disques est **simulé** : 200 disques, une mesure par jour. C'est un choix. Pour apprendre à voir une dérive, il faut savoir exactement quand et comment le monde a changé. Vos vrais disques seront moins sages.
:::

# Concepts

## Un cycle, pas une ligne

**MLOps** désigne les pratiques qui gardent un modèle utile, une fois qu'il est en service. On imagine une ligne droite : des données, un modèle, un service. Dessinez plutôt une boucle.

![Le cycle MLOps. Les flèches rouges sont les plus importantes](diagrams/cycle.dot){#fig:cycle width=78%}

Chaque étape laisse une trace, que l'on peut relire :

| Étape | Ce qu'elle laisse | La panne typique |
|-----|--------|----------|
| Poser la question | une phrase, un coût par erreur | on prédit bien quelque chose d'inutile |
| Collecter | un fichier de mesures, son empreinte | l'unité a changé en amont |
| Préparer | variables et étiquettes, coupées dans le temps | le futur s'est glissé dedans |
| Entraîner, régler | un modèle, la liste des essais | un réglage choisi sur l'examen |
| Évaluer | des mesures, un verdict | une moyenne qui cache un groupe oublié |
| Enregistrer | une version, son origine | « c'est lequel, le bon ? » |
| Déployer | le modèle servi, son nom | le service calcule autrement |
| Superviser | un constat, une décision | on regarde ce qui est facile à mesurer |

Quelques mots, avant d'aller plus loin. Une **variable** (*feature*) est un nombre donné au modèle : le niveau du disque, sa pente. L'**étiquette** (*label*) est la réponse à apprendre : a-t-il saturé ? **Entraîner**, c'est chercher la règle qui relie les deux.

Le modèle lui-même est une petite boîte au milieu d'un grand système : des ingénieurs de Google l'écrivaient déjà en 2015 [@sculley2015debt]. Ce chapitre parle de tout ce qu'il y a autour.

## Poser la question, avant de chercher le modèle

« Prédire la saturation » n'est pas une question. En voici une : *ce disque dépassera-t-il 90 % dans les sept jours qui viennent ?* Un seuil, un horizon, une réponse que l'on pourra vérifier.

Que vaut alors une règle toute bête ? Essayons quatre règles, sans aucun apprentissage (`01_probleme.py`) :

```text
11200 jours de disque, 1228 suivis d'une saturation dans les 7 jours

                    justes  rappel  précision  coût (h)
ne jamais alerter    89.0%    0.00       0.00      4912
alerter à 85 %       92.9%    0.73       0.66      1428
alerter à 75 %       77.7%    0.93       0.32       925
règle de trois       93.7%    0.89       0.65       676
```

Prenez une minute sur la première ligne. Ne **jamais** alerter donne 89 % de réponses justes. C'est normal : neuf jours sur dix, il ne se passe rien. « Notre modèle est juste à 89 % » ne veut donc rien dire.

Deux autres mesures, que vous connaissez depuis le chapitre 21 :

- le **rappel** : sur dix saturations, combien ai-je annoncées ?
- la **précision** : sur dix alertes, combien étaient fondées ?

Et surtout, un **coût**. Avec l'astreinte, nous avons écrit : une saturation manquée coûte 240 minutes, une fausse alerte 15. Ce rapport de un à seize n'est pas une donnée technique. Il se discute avec ceux qui se lèvent la nuit.

::: retenir
La « règle de trois » prolonge simplement la pente des derniers jours. Elle tient en une ligne, et elle est déjà bonne. **Commencez toujours par elle.** Google en fait sa première règle : n'ayez pas peur de lancer un produit sans apprentissage automatique [@zinkevich2026rules]. Si votre modèle ne la bat pas, gardez-la.
:::

## Des données que l'on peut retrouver

Un modèle est l'enfant de trois parents : un **code**, des **données**, des **réglages**. Git garde le premier et le troisième. Il garde mal des fichiers de plusieurs gigaoctets.

L'idée est simple : ranger dans Git l'**empreinte** du fichier, et le fichier ailleurs. Une empreinte est un nombre calculé sur tout le contenu. Un octet change, elle change. **DVC** fait cela. Voyons son cœur en quarante lignes (`03_versionner.py`) :

```{include="examples/26/exemples-cours/03_versionner.py" lignes="19-24"}
```

```text
rien n'a changé
   nettoyer   inchangé
   entraîner  inchangé
le réglage change
   nettoyer   inchangé
   entraîner  exécuté    f294ce85
une ligne en double de plus : le fichier propre est le même
   nettoyer   exécuté    20a7353b
   entraîner  inchangé
```

Le dernier cas est le plus fin. Les données ont changé. Le nettoyage est refait, et donne **le même** fichier. L'entraînement n'a donc aucune raison de repartir. On ne regarde pas les dates : on regarde les contenus.

::: question
Et les données non structurées : images, textes, sons ?
:::

::: reponse
Même mécanisme : un dossier d'images a aussi une empreinte. Il faut en plus versionner les **annotations**, qui changent plus souvent que les images, et la consigne donnée aux annotateurs. Deux personnes qui comprennent la consigne autrement fabriquent deux jeux de données.
:::

::: {.minilab titre="Mini-lab 1 : versionner un jeu de données (30 min)"}
`examples/26/mini-labs/1-version`. Une empreinte pour un dossier, un magasin, un retour en arrière. Le programme de départ utilise la date du dossier : copiez-le, et regardez.
:::

## La fuite : quand le futur entre dans le passé

Voici le même algorithme, sur les mêmes disques. Seule change la façon de le juger (`02_fuite.py`) :

```text
précision moyenne, de 0 à 1
  tirage au hasard des lignes          0.899   les jours voisins sont des deux côtés
  hasard, et la moyenne lissée         0.962   les deux fautes
  le passé puis le futur, mais lissée  0.920   la variable connaît demain
  le passé, un trou, puis le futur     0.820   ce que vous aurez vraiment
```

La **précision moyenne** résume précision et rappel sur tous les seuils : 1 est parfait. Trois lignes promettent plus que la quatrième. **Trois lignes mentent.**

Il y a **fuite** quand le modèle apprend avec une information qu'il n'aura pas au moment de prédire [@sklearn2026pitfalls]. Deux portes d'entrée ici :

- **le découpage**. Tirer les lignes au hasard semble juste. Mais mardi est dans l'entraînement, et mercredi, son jumeau, dans le test. Le modèle reconnaît, il ne prévoit pas ;
- **la variable**. Une « moyenne lissée » centrée sur le jour contient les trois jours suivants. Elle connaît demain.

Le remède au premier point :

![Toujours apprendre avant, juger après, et laisser un trou](diagrams/coupe.dot){#fig:coupe width=92%}

Pourquoi un **trou** ? Parce que l'étiquette de lundi regarde jusqu'à lundi prochain. Sans trou, l'entraînement connaît déjà une partie de la semaine de test. Le trou a la longueur de la question : sept jours.

Le remède au second point est une question, à poser pour chaque variable : **« à six heures du matin, le jour de la prédiction, est-ce que je connais vraiment ce nombre ? »**

::: attention
**La fuite la plus sournoise est la plus polie.** Calculer une moyenne sur tout le jeu avant de le couper, choisir ses variables en regardant tout, remplir les trous avec la médiane générale : à chaque fois, le test a soufflé un mot à l'entraînement. scikit-learn résume : n'appelez jamais `fit` sur les données de test. Son objet `Pipeline` existe pour cela.
:::

::: {.minilab titre="Mini-lab 3 : détecter une fuite de données (30 min)"}
`examples/26/mini-labs/3-fuite`. Quinze lignes de préparation, trois fuites. Les tests changent le futur, et regardent si le passé bouge.
:::

### Un mot sur les magasins de variables

Dans une grande entreprise, vingt modèles utilisent « dépenses du client sur 30 jours ». Vingt calculs, vingt résultats un peu différents. Un **magasin de variables** (*feature store*) calcule chaque variable une fois, la date, et la sert deux fois : l'historique pour entraîner, la dernière valeur pour prédire. Il répond aussi à la question du paragraphe précédent : « quelle était cette valeur, **telle que connue** le 3 mars ? ». Feast est le plus connu des projets libres. Avec un seul modèle, un seul fichier partagé suffit. C'est notre choix.

## Entraîner, et régler sans tricher

Le modèle est une suite de petits **arbres de décision**. Chaque arbre pose quelques questions : « la projection dépasse-t-elle 88 ? », puis « est-ce un disque de journaux ? ». Chaque arbre corrige un peu les erreurs des précédents. On parle de *gradient boosting*. Sur des tableaux de nombres, c'est un premier choix raisonnable, rapide et petit : le nôtre pèse 37 Ko.

Combien d'arbres ? Quelle profondeur ? À partir de quelle note faut-il alerter ? Ce sont les **hyperparamètres** : le modèle ne les apprend pas, on les choisit. Et c'est là que l'on triche sans le vouloir.

> Si vous essayez vingt réglages, et gardez le meilleur **sur le test**, vous avez choisi celui qui a eu de la chance sur ce test-là.

On découpe donc l'entraînement lui-même, plusieurs fois, en marchant dans le temps. C'est la **validation croisée temporelle** :

```{include="examples/26/workflows/pipeline/entrainer.py" lignes="23-27"}
```

```text
 30 arbres, profondeur 2 : seuil 0.06, rappel 0.950, précision 0.564, coût 97575
 30 arbres, profondeur 3 : seuil 0.04, rappel 0.978, précision 0.566, coût 69960
 60 arbres, profondeur 2 : seuil 0.06, rappel 0.958, précision 0.569, coût 88635
 60 arbres, profondeur 3 : seuil 0.04, rappel 0.976, précision 0.578, coût 69255
```

Regardez le seuil : 0,04. Le modèle alerte dès qu'il voit quatre chances sur cent. Cela vous surprend ? Refaites le calcul : manquer coûte seize fois plus que déranger. Il est donc raisonnable de déranger à partir d'une chance sur dix-sept, soit 0,06. La validation a trouvé une valeur voisine. Un seuil de 0,5 serait une opinion, pas un calcul.

Le jeu de test n'a pas encore été ouvert. **Il ne le sera qu'une fois.**

::: {.minilab titre="Mini-lab 2 : comparer deux expériences (30 min)"}
`examples/26/mini-labs/2-essais`. « Mon modèle est meilleur, 305 contre 298. » L'est-il ? Même examen ? Combien de tirages ? Et si changer la graine du hasard faisait bouger autant que changer d'idée ?
:::

## Mesurer : ce que chaque nombre cache

Dix disques, notés par un modèle. Quatre ont vraiment saturé (`04_mesures.py`) :

```text
seuil  alertes  précision  rappel   F1    coût (min)
 0.85       2       1.00    0.50  0.67       480
 0.50       5       0.60    0.75  0.67       270
 0.25       7       0.57    1.00  0.73        45
 0.08       9       0.44    1.00  0.62        75

AUC : 20 paires bien rangées sur 24 = 0.83
erreur absolue moyenne 4.2 jours, RMSE 8.1 jours : une seule grosse erreur suffit
```

- Le **F1** combine précision et rappel, à parts égales. Les deux premières lignes ont le même F1. L'une coûte presque deux fois plus que l'autre.
- L'**AUC** répond à une autre question. Je tire au hasard un disque qui a saturé, et un qui n'a pas saturé. Quelle chance que le premier ait la meilleure note ? Ici, 20 fois sur 24. Elle juge le **classement**, sans parler du seuil.
- Pour prédire un **nombre**, on mesure une distance. La **RMSE** met les écarts au carré : une seule prévision très fausse domine tout.

Voici maintenant notre vrai modèle, sur le test :

```text
modele  rappel 0.979  précision 0.543  F1 0.698  coût 21435
regle   rappel 0.892  précision 0.654  F1 0.755  coût 40590
   base          339 saturations, rappel 1.00, précision 0.78
   fichiers      408 saturations, rappel 0.95, précision 0.34
   journaux        0 saturations, rappel 1.00, précision 0.00
   sauvegardes   481 saturations, rappel 0.99, précision 0.76
AUC 0.9816, écart à l'export 1.1e-16, verdict : accepté
```

::: arret
Le modèle a un **moins bon** F1 que la règle de trois. Faut-il le jeter ? *Non : il coûte moitié moins. Le F1 suppose que les deux erreurs se valent. Ce n'est pas notre cas. Une mesure choisie par habitude aurait éliminé le bon modèle.*
:::

Gardez en tête la ligne « journaux ». Zéro saturation. Une purge automatique vide ces disques à temps. Le modèle a appris : « un disque de journaux ne sature jamais ». C'est vrai. **Aujourd'hui.**

## Le monde bouge : deux dérives, à ne pas confondre

Au jour 300, il arrive quelque chose. Nous avons simulé deux histoires, avec le même modèle en service.

- **Première histoire.** Une équipe zélée décide de vider tout disque qui dépasse 78 %.
- **Seconde histoire.** Une mise à jour du système retire, sans le dire, la purge automatique des journaux.

![Deux mondes changent le même jour. Chaque courbe ne voit qu'une des deux histoires](images/courbes.png){#fig:courbes width=100%}

Première histoire, en orange : les entrées n'ont plus rien à voir avec celles de l'entraînement. Le modèle ne manque pourtant rien, car plus aucun disque ne sature. C'est une **dérive des données** : les entrées changent.

Seconde histoire, en bleu : les entrées se ressemblent. Et le modèle manque 142 à 201 saturations par quinzaine. C'est une **dérive du concept** : la même entrée appelle désormais **une autre réponse**. Un disque de journaux à 80 %, hier, allait être purgé. Aujourd'hui, il va déborder.

::: retenir
**Dérive des données** : on me pose d'autres questions. Peut-être que je sais encore y répondre.

**Dérive du concept** : on me pose les mêmes questions, et mes réponses sont devenues fausses.

La première se voit sans connaître les résultats. La seconde, **non**.
:::

### Mesurer un déplacement

Le **PSI** (*population stability index*) compare deux répartitions. On découpe les valeurs d'entraînement en dix cases égales : 10 % dans chacune. On regarde combien de valeurs récentes tombent dans chaque case. Puis on additionne les écarts :

$$ \text{PSI} = \sum_{\text{cases}} (\text{récent} - \text{attendu}) \times \ln\frac{\text{récent}}{\text{attendu}} $$

Une case attendue à 10 %, reçue à 20 % : $(0{,}2 - 0{,}1) \times \ln 2 = 0{,}07$. L'usage est de s'inquiéter à partir de 0,25. C'est une **habitude**, pas une loi. Et cette mesure a ses pièges, comme les autres (`05_derive.py`) :

```text
décalage    n       PSI    écart KS   p-valeur
    1 pts     500    0.024     0.044     7.1e-01
    1 pts   50000    0.006     0.032     3.6e-22
   10 pts     500    0.588     0.318     9.7e-23
   10 pts      30    1.469     0.376     4.4e-04

rien n'a changé, 30 jours × 20 variables : 27 alertes
```

La **p-valeur** du test KS dit : « si rien n'avait changé, quelle chance de voir un tel écart ? ». Trois leçons :

1. **Deuxième ligne.** Avec 50 000 mesures, un décalage d'un point, sans aucune importance, donne une certitude absolue. Une p-valeur dit « c'est réel », jamais « c'est grave ».
2. **Dernière ligne du tableau.** Avec 30 mesures, le PSI fait plus que doubler, pour le même décalage. Il faut assez de demandes : notre service se tait en dessous de 200.
3. **Dernière phrase.** Vingt variables, un test par jour, un seuil de 5 % : une fausse alerte par jour. En deux semaines, plus personne ne lit ces messages.

## Le même modèle, un autre calcul

Dernière notion, et première cause de panne au démarrage. L'entraînement calcule les variables dans un programme, le service dans un autre. S'ils diffèrent, le modèle reçoit des nombres qu'il n'a jamais vus. C'est le **décalage entre entraînement et service** (*training-serving skew*). Rien ne tombe en erreur. Provoquons-en quatre (`06_decalage.py`) :

```text
2800 demandes, 570 alertes quand le calcul est juste

               alertes  perdues  en trop
fraction             0      570        0
octets             585        1       16
six_heures         550       44       24
role_absent       1155        0      585
```

- `fraction` : l'agent envoie 0,83 au lieu de 83. **Toutes** les alertes disparaissent, en silence.
- `octets` : des gigaoctets au lieu de gibioctets. 7 % d'écart. Presque rien, donc presque introuvable.
- `six_heures` : le service calcule à 6 h, la journée n'est pas finie. À l'entraînement, elle l'était.
- `role_absent` : un champ renommé en amont, remplacé par une valeur « par défaut ». Le code est très propre. Deux fois trop d'alertes.

Deux remèdes. **Un seul calcul** : chez nous, le programme d'entraînement importe les variables **du service** :

```{include="examples/26/workflows/pipeline/commun.py" lignes="7-7"}
```

**Un contrat** : le service refuse une demande qu'il ne comprend pas. Un refus se compte et se voit. Une prévision fausse, non.

# Architecture

## Du parc de disques au service

| Élément | Choix | Pourquoi |
|-----|--------|----------|
| Données et étapes | DVC, au-dessus de Git | une étape ne repart que si son contenu a changé |
| Essais et registre | MLflow, base SQLite | un seul fichier, suffisant pour une équipe |
| Modèle livré | un fichier **JSON** | lisible dans six langages, n'exécute rien à l'ouverture |
| Service | `prevoir`, une demande par ligne | le même calcul sert à entraîner et à servir |
| Surveillance | contrat, entrées, résultats | trois questions, dans cet ordre |

## Pourquoi pas un fichier pickle ?

Le format habituel de Python, **pickle**, n'est pas un format de données. C'est une suite d'instructions. L'ouvrir, c'est **exécuter** ce que son auteur a voulu [@sklearn2026persistence].

Le format **skops** refuse d'exécuter du code. Nous l'avons donc adopté, et voici sa première réponse :

```text
UntrustedTypesFoundException: Untrusted types found in the file: ['sklearn.tree._tree.Tree'].
… scikit-learn indexes into without bounds checking. A malicious file can set these
to out-of-range values: … crash the process (segfault) or read out-of-bounds memory.
```

Il a raison. Un arbre est une liste de renvois : « si oui, allez au nœud 7 ». Un fichier piégé écrit « allez au nœud 900 000 ». Notre service C aurait lu n'importe où dans la mémoire. Chaque version vérifie donc les arbres **avant** de servir :

```{include="examples/26/solution/python3/prevoir.py" lignes="103-104"}
```

Un renvoi doit toujours aller **plus loin** dans la liste. Cette seule règle interdit aussi les boucles sans fin.

## Trois environnements, deux façons de promouvoir

![Que fait-on voyager, le modèle ou le code ?](diagrams/environnements.dot){#fig:env width=100%}

| | Développement | Préproduction | Production |
|---|------|------|------|
| Branche Git | celle de la tâche | `main` | étiquette de version |
| Données | un extrait, sans données personnelles | un jeu figé | les vraies, en lecture seule |
| Contrôle | la barrière d'évaluation | le contrat du service | comparaison avec le champion |
| Qui décide | l'auteur | la machine | **une personne, nommée** |

**Promouvoir le modèle** : on entraîne une fois, et l'on copie le même fichier. Simple, et ce qui est servi est exactement ce qui a été testé. C'est notre choix.

**Promouvoir le code** : chaque environnement entraîne avec ses données. La documentation de MLflow le recommande aux équipes mûres [@mlflow2026registry]. C'est la seule voie si la production est la seule à pouvoir **lire** les vraies données : santé, banque. En échange, le modèle servi n'a jamais été vu ailleurs. Les contrôles doivent donc être automatiques, et sévères.

::: attention
Beaucoup de tutoriels montrent encore les *stages* de MLflow : `Staging`, `Production`. Ils sont **dépréciés** depuis la version 2.9. On utilise des **alias**, comme `champion`, et un nom de modèle par environnement.
:::

# Workflow complet

![Le pipeline. La machine prépare, une personne décide](diagrams/pipeline.dot){#fig:pipeline width=100%}

## Nœud 1 : collecter

L'entrepôt donne les mesures. La première chose est de s'en méfier :

```{include="examples/26/workflows/pipeline/collecter.py" lignes="10-13"}
```

Entraîner sur des fractions au lieu de pourcentages donnerait un modèle… cohérent avec l'erreur. Il aurait d'excellentes notes. Mieux vaut s'arrêter.

## Nœud 2 : préparer

Huit jours de passé par exemple, sept jours de futur pour l'étiquette. Puis la coupe :

```{include="examples/26/workflows/pipeline/preparer.py" lignes="8-9"}
```

```text
entrainement  jours   7 à 222, 43200 exemples, 11.3% saturent
test          jours 230 à 285, 11200 exemples, 11.0% saturent
```

Entre 222 et 230 : le trou.

## Nœud 3 : entraîner

Quatre essais, notés dans MLflow. Puis un dernier entraînement, sur tout le passé, avec les réglages retenus. Le modèle reçoit un nom tiré de son propre contenu, `39b76ee18f`. Deux modèles identiques ont le même nom, sur toute machine.

## Nœud 4 : évaluer ce que l'on livre

Un détail qui change tout : l'évaluation n'utilise pas l'objet Python de l'entraînement. Elle ouvre le **fichier livré**, avec le **programme du service**. L'écart avec l'original est mesuré : 0,0000000000000001.

La barrière a cinq conditions : rappel, précision, **rappel de chaque rôle**, coût inférieur à la règle de trois, export fidèle. Une seule manque, et rien n'est enregistré.

::: panne
**Un piège à 32 bits.** scikit-learn arrondit chaque variable sur 32 bits avant de la comparer, mais pas le seuil. 33,3 devient 33,29999923. Au bord d'un seuil, une version Go ou Rust « plus précise » partirait de l'autre côté de l'arbre. Elle aurait raison en mathématiques, et tort ici : le bon calcul est **celui de l'entraînement**. Un test commun aux six langages fixe ce cas.
:::

## Nœud 5 : le registre

Un **registre de modèles** répond à quatre questions : quelle version, née de quoi, servie où, décidée par qui ?

```text
$ python3 registre.py etat
dev_saturation      v2  modèle 2d02914fb8  commit d768337  données f115c2f47b  candidat
preprod_saturation  v2  modèle 2d02914fb8  commit d768337  données f115c2f47b  champion   contrôle automatique
prod_saturation     v1  modèle 39b76ee18f  commit 65ceae1  données c1bd275059  precedent  alice
prod_saturation     v2  modèle 2d02914fb8  commit d768337  données f115c2f47b  champion   alice
```

![Le registre dans MLflow. Les alias disent qui sert, les étiquettes disent d'où il vient](images/registre.png){#fig:registre width=78%}

Le programme refuse d'enregistrer si un fichier n'est pas dans Git :

```{include="examples/26/workflows/pipeline/registre.py" lignes="57-58"}
```

Ce refus agace. Il agace une fois. Notre propre test est tombé dessus : il avait laissé un dossier de travail.

En production, le candidat affronte le **champion**, sur le même test et avec les mêmes coûts. Il doit le battre, pas l'égaler. Et `--par alice` est obligatoire.

::: question
Peut-on vraiment refaire le modèle, à partir de Git seul ?
:::

::: reponse
Oui, et un test le prouve. On copie le dépôt ailleurs, **sans aucune donnée**, on lance `dvc repro`, et le modèle obtenu porte le même nom. Ici, les données aussi se refont, car elles sont simulées. Dans votre cas, `dvc pull` irait les chercher au magasin.

Une surprise : le fichier `skops`, lui, **diffère** à chaque fois. Il contient l'heure et des adresses de mémoire. Refaire le modèle n'est pas refaire le fichier. Sachez lequel des deux vous promettez. Et sur un autre type de processeur, les derniers chiffres peuvent bouger : nous ne l'avons pas essayé.
:::

## Nœud 6 : superviser

Trois questions, de la plus rapide à la plus sûre :

![Plus la preuve est bonne, plus elle arrive tard](diagrams/retard.puml){#fig:retard width=88%}

Au jour 335, dans nos quatre mondes :

| Monde | Contrat | PSI | Rappel | Décision |
|-----|----|----|------|-----|
| normal | tenu | 0,03 | 0,99 | rien |
| l'agent envoie des fractions | **2 800 refus** | muet | 0,00 | réparer la mesure |
| les disques sont vidés à 78 % | tenu | **1,97** | rien à prévoir | enquêter |
| la purge a disparu | tenu | 0,09 | **0,67** | réentraîner |

Quatre pannes différentes, quatre gestes différents. Regardez la dernière ligne en détail :

```text
2. entrées     PSI le plus haut 0.085 (utilise), alerte à 0.25
3. résultats   rappel 0.67   base 1.00 (77), fichiers 0.97 (94), journaux 0.01 (171), sauvegardes 1.00 (181)
```

0,67 est une moyenne. La vérité est à côté : **0,01** sur les journaux. Le modèle n'a pas un peu baissé partout. Il est devenu aveugle à un endroit.

![Le choix du geste](diagrams/decision.dot){#fig:decision width=100%}

::: attention
**Réentraîner n'est pas un réflexe.** Réentraîner sur des mesures fausses fige l'erreur dans le modèle. Réentraîner dans un monde où plus rien ne sature apprend au modèle à ne jamais alerter. Le jour où l'équipe zélée part en vacances…
:::

## Nœud 7 : réentraîner, sous contrôle

Le programme prend tout l'historique, réserve les dix derniers jours pour juger, relance le pipeline, passe la barrière, et dépose un candidat en préproduction. Puis il **s'arrête** :

```text
Prêt en préproduction. La production attend une personne :
   python3 registre.py promouvoir prod --par VOTRE_NOM

$ python3 registre.py promouvoir prod --par alice
sur le même test : candidat 3915, champion 32175
prod_saturation v2 sert le modèle 2d02914fb8
```

Huit fois moins cher. Le jour 360, la surveillance mesure un rappel de 1,00 sur les journaux. Et si alice s'était trompée, `registre.py retour --par bob` remet le modèle précédent.

### Voir la panne n'est pas pouvoir la réparer

Combien de temps le système a-t-il été aveugle ? Relançons la surveillance jour par jour, après le changement du jour 300 :

```text
jour 305   rappel 0.98   journaux 0.00 (4)     rien
jour 307   rappel 0.97   journaux 0.00 (10)    réentraîner
jour 312   rappel 0.88   journaux 0.00 (41)    réentraîner
jour 335   rappel 0.67   journaux 0.01 (171)   réentraîner
```

Au jour 307, la moyenne est encore superbe. La mesure **par rôle** voit déjà tout. Réentraînons donc au jour 312 :

```text
modele  rappel 0.840  précision 0.593  F1 0.695  coût 14100
regle   rappel 0.913  précision 0.789  F1 0.847  coût 7335
le nouveau modèle ne passe pas la barrière :
   rôle journaux : rappel 0.00 sous 0.60
   ne fait pas mieux que la règle de trois
```

Refusé, et c'est juste. Dix jours pour juger, sept jours de trou : l'entraînement s'arrête avant le jour 300. Le modèle n'a **pas vu un seul exemple** du nouveau monde. Il réapprend l'ancien.

::: retenir
Entre le jour où l'on voit la panne et le jour où l'on peut la réparer, il se passe ici deux à trois semaines. Que fait-on pendant ce temps ? On se replie sur la **règle de trois**. Elle ne sait rien des purges, donc rien ne la trompe : rappel 0,91. Voilà pourquoi le service la calcule à chaque demande. **Gardez toujours un repli qui n'a rien appris.**
:::

::: question
Et si l'alerte marche si bien que l'on vide le disque à temps ?
:::

::: reponse
Alors le disque ne sature pas, et l'alerte passe pour **fausse**. Au prochain entraînement, le modèle apprend qu'il avait tort d'alerter. Plus il est utile, plus il s'abîme. Cette **boucle de retour** se casse en notant les interventions : « disque vidé après alerte » est une étiquette à part. Nos données simulées l'ignorent, les vôtres ne pourront pas.
:::

# Technologies

<!-- acteurs mlops : Suivre, versionner, surveiller -->

| Besoin | Notre choix | Autre choix | Quand changer |
|----|---|-----|-------|
| Versionner données et étapes | DVC | lakeFS, tables Iceberg ou Delta | données partagées entre équipes, plusieurs téraoctets |
| Enchaîner les étapes | `dvc repro` | Kubeflow Pipelines, Airflow, Dagster | étapes sur plusieurs machines, planifiées |
| Suivre les essais | MLflow | Weights & Biases | tableaux partagés sans rien héberger |
| Variables partagées | un fichier commun | Feast | plusieurs modèles, plusieurs équipes |
| Dérive | PSI dans le service | Evidently, NannyML | rapports à lire, beaucoup de colonnes |
| Apprentissage | scikit-learn | XGBoost, LightGBM | millions de lignes |
| Fichier livré | JSON maison | ONNX | tout modèle un peu plus complexe |

**Ce que nous avons pratiqué** : scikit-learn, MLflow, DVC et Evidently, aux versions citées plus haut. Les autres sont décrits d'après leur documentation.

**ONNX** mérite un mot. C'est le format standard pour livrer un modèle hors de Python, et la documentation de scikit-learn le donne comme l'option la plus sûre. Notre JSON maison a une vertu pédagogique : vous pouvez le lire. En production, préférez ONNX.

Trois nouvelles, relevées le 25 décembre 2026 :

- **DVC a changé de mains.** lakeFS a repris le projet en novembre 2025 [@dvc2025lakefs]. Il reste libre.
- **MLflow range désormais ses données dans SQLite** par défaut. L'ancien dossier de fichiers n'évolue plus. Hors de Databricks, il enregistre les modèles scikit-learn en `skops`, et non plus en pickle.
- **Evidently 0.7.23 et pandas 3 ne vont pas ensemble.** `pip` les installe sans protester. L'erreur arrive à l'import. Nous l'avons découvert en ouvrant le rapport, d'où `pandas<3` dans notre image. Installer n'est pas essayer.

## Le même constat, avec Evidently

![Le rapport d'Evidently, quand une équipe vide les disques à 78 %](images/evidently.png){#fig:evidently width=80%}

Un rapport agréable, à partir de deux tableaux. Lisons ses verdicts, avec ses réglages d'origine [@evidently2026drift] :

| Monde | Colonnes en dérive | Verdict | La vérité |
|---|---|---|---|
| normal | 2 sur 6 | pas de dérive du jeu | tout va bien |
| disques vidés | 4 sur 6 | **dérive** | rien n'est manqué |
| purge disparue | 2 sur 6 | pas de dérive du jeu | **un tiers des saturations manquées** |

La première et la dernière ligne sont les mêmes. L'outil n'est pas en faute : il regarde les entrées, et rien d'autre. Il n'a jamais prétendu savoir si votre modèle a raison.

# Référence technique

## Le service : entrée

```json
{"disque": "d012", "role": "base", "capacite_gio": 200,
 "mesures": [{"jour": 285, "utilise_pct": 78.4, "ecrit_gio": 1.9}, "… huit jours au moins"]}
```

Une demande par ligne. Les huit derniers jours comptent, les plus anciens sont ignorés. Premier défaut trouvé, dans cet ordre :

| Code | Raison |
|---|-------|
| `json` | illisible, ou pas un objet |
| `champ` | absent, vide ou d'un mauvais type. `true` n'est pas un nombre |
| `role` | inconnu. Aucune valeur « par défaut » |
| `historique` | moins de huit jours |
| `trou` | jours qui ne se suivent pas |
| `valeur` | hors de 0 à 100, écriture négative, capacité nulle |
| `unite` | huit jours à 1 ou moins : sans doute une fraction |

## Le service : sortie

| Champ | Sens |
|---|------|
| `probabilite` | entre 0 et 1, d'après le modèle |
| `alerte` | au-dessus du seuil **du modèle** |
| `regle` | ce que dirait la règle de trois. Un second avis gratuit |
| `version` | le modèle qui a répondu |

À la fin de l'entrée, un bilan : `lues`, `acceptees`, `alertes`, `refus` par code, `psi` par variable, `etat`.

| État | Condition, dans cet ordre |
|---|------|
| `vide` | aucune demande |
| `contrat` | plus de 5 % de refus |
| `trop_peu` | moins de 200 demandes acceptées |
| `derive` | un PSI à 0,25 ou plus |
| `stable` | le reste |

Code de sortie : 0, ou 2 si le modèle est refusé au démarrage.

## Les variables

| Nom | Calcul, sur huit jours |
|---|-------|
| `utilise` | dernier niveau, en % |
| `pente_1` | écart avec la veille |
| `pente_7` | (dernier − premier) ÷ 7 |
| `hausse_max` | plus forte hausse d'un jour |
| `ecrit_pct` | écriture moyenne des sept derniers jours, en % de la capacité |
| `projection` | `utilise` + 7 × `ecrit_pct` : la règle de trois |
| `role_…` | 1 pour le rôle du disque, 0 pour les autres |

## Le fichier du modèle

| Champ | Contenu |
|---|-------|
| `format`, `version`, `variables` | contrôlés au démarrage |
| `depart`, `pas`, `arbres` | somme = `depart` + `pas` × valeur de chaque arbre ; probabilité = 1 ÷ (1 + e^−somme^) |
| `seuil` | alerte à partir de cette probabilité |
| `reference` | bornes et parts attendues, pour le PSI |

Dans un arbre, `variable` négative désigne une feuille. On va à gauche si la variable, arrondie sur 32 bits, est **inférieure ou égale** au seuil.

## Quelle mesure pour quelle question ?

| Question | Mesure | Ce qu'elle cache |
|-----|---|------|
| Combien ai-je manqué ? | rappel | le nombre de fausses alertes |
| Puis-je croire une alerte ? | précision | ce que j'ai manqué |
| Le classement est-il bon ? | AUC | très flatteuse quand le cas est rare |
| Et quand le cas est rare ? | précision moyenne | le coût |
| Que vaut la décision ? | **coût** | rien, si le coût est juste |
| De combien me trompé-je ? | erreur absolue moyenne | les rares grosses erreurs |
| Les grosses erreurs sont-elles graves ? | RMSE | dominée par une seule |

## Commandes

```bash
examples/26/workflows/pipeline/atelier.sh demarrer     # puis « ouvrir », « interface », « arreter »
dvc repro            # refaire ce qui doit l'être
dvc status           # qu'est-ce qui n'est plus à jour ?
dvc dag              # dessiner les étapes
dvc metrics diff     # comparer les mesures avec le dernier commit
dvc checkout         # remettre les fichiers de la version Git courante
python3 surveiller.py --jour 335 --monde sans_purge --html
```

## Déclencher un réentraînement

La documentation de Google Cloud liste cinq déclencheurs [@google2026mlops] :

| Déclencheur | Convient à | Le risque |
|----|-----|------|
| à la demande | un modèle, une équipe | on oublie |
| au calendrier | un monde qui change lentement | on réentraîne pour rien, ou trop tard |
| à l'arrivée de données | des étiquettes par lots | des données fausses entrent sans contrôle |
| à la baisse des résultats | des étiquettes rapides | il faut déjà avoir perdu |
| au changement des entrées | des étiquettes lentes | beaucoup de fausses alertes |

## Une politique de réentraînement, sur une page

1. **Déclencheur** : un rôle sous 0,60 de rappel, avec dix cas au moins.
2. **Interdictions** : jamais si le contrat est rompu ; jamais à moins de quatorze jours de la dernière promotion.
3. **Données** : tout l'historique, test sur les dix derniers jours.
4. **Contrôles** : la barrière, le contrat, le champion.
5. **Décision** : une personne, nommée.
6. **Retour** : une commande, essayée chaque trimestre.
7. **Repli** : la règle de trois, dès que la panne est vue, jusqu'à la réparation.

# Sécurité

**Un modèle téléchargé est un programme.** Un fichier `.pkl` d'une source inconnue peut tout faire sur votre machine. Exigez `skops`, `safetensors` ou ONNX, et vérifiez les empreintes (chapitre 23).

**Les données d'entraînement sont une porte d'entrée.** Celui qui peut écrire des mesures peut apprendre au modèle à se taire. Notre mesure de rappel par rôle le verrait. Une moyenne, non. Limitez qui écrit, gardez l'empreinte de chaque jeu.

**Le registre met en production.** Celui qui déplace l'alias `champion` change ce que tout le monde reçoit. MLflow démarre **sans authentification** : chez nous, il n'écoute que sur votre poste. Ne l'exposez jamais tel quel.

**Des données personnelles se cachent dans les artefacts.** Un jeu de test versionné, un rapport HTML, un tableau d'essais : autant de copies à effacer quand une personne le demande (chapitre 24). Un historique d'empreintes n'aime pas l'oubli. Pensez-y avant.

# Coûts et performance

Mesuré sur un poste ordinaire :

| Quoi | Combien |
|-----|---|
| Pipeline complet, 58 600 mesures, 17 entraînements | environ 30 s |
| Le même, sans aucun changement | moins de 2 s, rien n'est refait |
| Fichier du modèle servi | 37 Ko |
| Image des outils | 1,4 Go |

- **L'entraînement ne coûte rien ici.** Le travail est autour. C'est vrai de la plupart des modèles sur tableaux.
- **Le vrai coût est l'étiquette.** Chez nous, elle est gratuite : le disque se remplit, ou non. Pour un diagnostic médical, il faut un médecin.
- **Une alerte a un coût**, même juste. Le modèle alerte environ quarante fois par jour, souvent pour les mêmes disques. L'étape suivante n'est pas un meilleur modèle : c'est de regrouper les alertes (chapitre 30).
- **Et si l'on arrêtait ?** La règle de trois coûte deux fois plus en erreurs. Elle ne coûte aucune maintenance. Pour vingt disques, gardez la règle.

# Étude de cas

**Vingt-quatre hôpitaux américains, printemps 2020.** Un modèle du commerce surveille chaque patient hospitalisé, et alerte en cas de risque de sepsis, une réaction grave à une infection. Des chercheurs ont compté ses alertes, trois semaines avant et trois semaines après le premier cas de COVID-19 de chaque système hospitalier [@wong2021sepsis].

| | Avant | Après |
|---|---|---|
| Patients présents, par jour | 10 159 | 6 634 |
| Alertes par jour | 953 | 1 363 |
| Part des patients avec une alerte | 9 % | 21 % |

Un tiers de patients en moins. **43 % d'alertes en plus.** Le modèle, lui, n'avait pas changé.

**Que s'est-il passé ?** Les auteurs avancent une explication : les opérations non urgentes ont été annulées. Les patients restants étaient, en moyenne, plus gravement malades. Ce n'est pas le modèle qui a bougé, c'est la **population** devant lui.

**Qu'a-t-on fait ?** À l'université du Michigan, des infirmières ont signalé trop d'alertes. Les alertes ont été **suspendues** en avril 2020.

**Ce que l'étude ne dit pas**, et ses auteurs l'écrivent : ils n'ont **pas mesuré** si les alertes étaient justes. Peut-être l'étaient-elles davantage. Mais les gestes prévus pour un sepsis bactérien ne convenaient pas forcément à cette nouvelle maladie.

::: {.cas titre="À vous"}
1. Quelle dérive est certaine ? Laquelle est seulement possible ? *Les entrées ont changé, c'est mesuré. La dérive du concept est plausible, et non démontrée : il faudrait les diagnostics.*
2. Qui a donné l'alarme ? *Des personnes, pas un tableau de bord. Prévoyez un bouton « ces alertes ne servent à rien ».*
3. Pourquoi ne pas réentraîner tout de suite ? *Trois semaines de données, une maladie inconnue, et aucune étiquette sûre.*
4. Quel dispositif a servi ? *L'interrupteur. Avez-vous le vôtre, et qui a le droit d'appuyer ?*
:::

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|----|-----|-----|
| Tirer les lignes au hasard | une note que l'on ne reverra jamais | couper dans le temps, avec un trou |
| Annoncer « 89 % de réponses justes » | ne rien faire en donne autant | rappel, précision, coût |
| Choisir le seuil sur le test | un test trop optimiste | le choisir en validation |
| Ne regarder que la moyenne | un groupe entier oublié | une mesure par groupe |
| Remplacer un champ absent par une valeur | des prévisions fausses, sans erreur | refuser, et compter |
| Réécrire les variables dans le service | deux calculs, un modèle perdu | un seul code, ou des cas communs |
| Une alerte par variable et par jour | plus personne ne les lit | surveiller les résultats d'abord |
| Réentraîner dès qu'une courbe bouge | l'erreur entre dans le modèle | contrat, puis enquête, puis réentraînement |
| `modele_final_v2_OK.pkl` | personne ne sait le refaire | un registre, un commit, une empreinte |

## Incident : excellent en validation, mauvais en production

::: {.incident titre="Incident à diagnostiquer"}
**Le signalement.** « Nous n'avons jamais eu un aussi bon modèle. Depuis qu'il est en service, il rate plus d'un disque sur deux. » Dossier : `examples/26/incident`. Trente minutes. Lisez `traces.txt`, formulez une hypothèse, **puis** ouvrez le code.
:::

```text
validation, jours 230 à 285      précision moyenne 1.00   rappel 1.00   précision 0.95
production, à partir du jour 293 précision moyenne 0.48   rappel 0.41   précision 0.90

                 servie  recalculée   lignes différentes
utilise           62.98       62.98                  0%
pente_7            1.13        1.13                  0%
ecrit_pct          1.13        1.13                  0%
pic_15j           62.98      100.00                 84%
```

**Première piste, à écarter** : « le monde a changé ». La validation s'arrête au jour 285, la production commence au jour 293. Rien ne change aussi vite, d'un coup, sans raison. Et une note de **1,00** aurait dû inquiéter avant toute chose. Personne ne prévoit l'avenir à ce point.

**La méthode** : le service note les variables qu'il a **vraiment** utilisées. Une semaine plus tard, on les recalcule avec le programme d'entraînement. Elles devraient être identiques. Trois le sont. `pic_15j` diffère dans 84 % des cas.

**La cause** :

```{include="examples/26/incident/entrainement.py" lignes="17-20"}
```

Le pic sur quinze jours est **centré** : sept jours avant, sept jours après. À l'entraînement, il contient la réponse. En service, les sept jours suivants n'existent pas encore. La fonction prend « ceux qu'elle connaît », sans rien dire.

**Le remède** : regarder seulement en arrière. La validation tombe à 0,78, la production monte à 0,83.

::: retenir
Le modèle réparé a une **moins bonne** note de validation, et il est presque deux fois meilleur dans la vraie vie. Il faudra l'expliquer à ceux qui avaient vu le 1,00. Dites-leur : « l'ancienne note mesurait une tricherie ».
:::

**Ce qui aurait alerté.** Noter les variables servies, dès le premier jour. C'est aussi le conseil de Google : gardez les variables du service, et entraînez avec elles.

# Synthèse

::: retenir
- **Une question, un horizon, un coût.** Puis une règle simple. Puis, peut-être, un modèle.
- **Un modèle a trois parents** : code, données, réglages. Sans les trois, il est orphelin.
- **Le futur se glisse partout.** Coupez dans le temps, laissez un trou, doutez d'une note parfaite.
- **Un seul calcul** pour entraîner et pour servir. Un contrat pour refuser le reste.
- **Dérive des données** : d'autres questions. **Dérive du concept** : d'autres réponses. Seuls les résultats montrent la seconde.
- **Une moyenne cache un oublié.** Mesurez par groupe.
- **La machine prépare, une personne décide**, et le retour arrière est une commande déjà essayée.
:::

Notre modèle apprend en trente secondes. Un grand modèle de langage, non. Peut-on lui apprendre notre métier sans tout refaire ? Et surtout, **faut-il** le faire ? C'est le chapitre 27.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Google, règles de l'apprentissage automatique : <https://developers.google.com/machine-learning/guides/rules-of-ml>
- Google Cloud, niveaux de maturité et déclencheurs : <https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning>
- scikit-learn, pièges courants : <https://scikit-learn.org/stable/common_pitfalls.html>
- scikit-learn, validation temporelle : <https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html>
- scikit-learn, enregistrer un modèle : <https://scikit-learn.org/stable/model_persistence.html>
- MLflow, registre : <https://mlflow.org/docs/latest/ml/model-registry/workflow/>
- MLflow, stockage : <https://mlflow.org/docs/latest/self-hosting/architecture/backend-store/>
- DVC, pipelines : <https://doc.dvc.org/user-guide/pipelines/defining-pipelines>
- Evidently, méthodes de dérive : <https://docs.evidentlyai.com/metrics/explainer_drift>
- Alertes de sepsis dans 24 hôpitaux : <https://pmc.ncbi.nlm.nih.gov/articles/PMC8605481>

Les adresses ont été consultées le 25 décembre 2026.
