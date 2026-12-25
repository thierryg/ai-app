# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert (option) |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitres 06 (appels de modèles) et 08 (outils) |
| Chapitres liés | 10 (documents), 21 (évaluation), 24 (conformité), 31 (navigateur) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les tâches multimodales et leurs modèles | Tableau tâche et modèle complété |
| Expliquer | Expliquer comment une image devient des jetons | Calcul du nombre de jetons d'une image |
| Développer | Développer un assistant voix et image | Latence mesurée par étape |
| Diagnostiquer | Diagnostiquer une transcription erronée | Cause son, langue ou modèle identifiée |
| Concevoir | Concevoir un usage responsable | Consentement et signalement prévus |

# Le problème

Une cliente appelle le parking. Elle dit : « Ne débitez pas ma carte, je n'ai pas pu entrer. » Le système note :

> I don't forget my card, I don't even remember.

Ce n'est pas une blague : c'est la sortie réelle de notre mini-lab 1. La phrase est bien construite, polie, et sans aucun rapport avec l'appel.

::: question
Un programme classique aurait affiché du charabia, ou une erreur. Pourquoi celui-ci invente-t-il une belle phrase ?
:::

Jusqu'ici, nos modèles lisaient du texte. Le texte ne ment pas sur lui-même : un `7` est un `7`. Une photo floue, un appel dans le vent, une page numérisée, eux, doivent d'abord être **devinés**. Et un modèle qui devine répond toujours quelque chose.

**La question de ce chapitre** : comment donner des yeux, des oreilles et une voix à une application, en sachant quand elle n'a pas bien vu ou pas bien entendu ?

::: attention
**Tout a été exécuté** le 25 décembre 2026, sur un poste : Whisper et Piper sur le processeur, un modèle de vision de 4 milliards de poids sur une carte de 4 Go, Stable Diffusion 1.5 dans ComfyUI. Les voix sont **synthétiques**, donc plus nettes que de vraies personnes : vos résultats seront moins bons. Les images sont dessinées par nos programmes, ce qui permet d'en connaître la vérité. La vidéo n'a pas été essayée.
:::

# Concepts

## Cinq tâches, cinq familles

| Vous avez | Vous voulez | Famille | Exemples |
|---|---|------|------|
| une image | une réponse | vision et langage (VLM) | Qwen-VL, LLaVA, InternVL |
| une image | où est l'objet | détection, découpage | YOLO, Grounding DINO, SAM 2 |
| un son | un texte | transcription | Whisper, Moonshine, Vosk |
| un texte | un son | synthèse vocale | Piper, Kokoro, XTTS |
| un texte | une image, une vidéo | diffusion | Stable Diffusion, FLUX, Wan |

**Multimodal** veut dire : plusieurs sortes de données dans un même modèle. Ne prenez pas le plus gros par réflexe. Pour compter des voitures sur une caméra, un détecteur de quelques mégaoctets va plus vite et se trompe moins qu'un modèle qui sait aussi écrire des poèmes.

## Une image devient des jetons

Souvenez-vous du chapitre 04 : un modèle de langage lit une suite de jetons, chacun représenté par une liste de nombres. Une image n'est pas une suite. Comment faire ?

Prenez une feuille quadrillée. Posez-la sur la photo. Chaque carreau devient un mot.

![Les carreaux entrent dans le modèle à côté des mots de la question](diagrams/jetons.dot){#fig:jetons width=90%}

L'idée est ancienne à l'échelle du domaine : « une image vaut 16 x 16 mots », dit le titre d'un article de 2020 [@dosovitskiy2020vit]. Un an plus tard, CLIP apprend à rapprocher une image et sa légende, sur 400 millions de paires [@radford2021clip]. Les modèles actuels combinent les deux.

**Calculons.** Dans la famille que nous utilisons, un jeton couvre 32 points sur 32. Voici l'écran qui nous servira tout le chapitre, 1 280 points sur 720 :

![L'écran d'un parking imaginaire](images/tableau.png){#fig:tableau width=62%}

```text
1280 / 32 = 40        720 / 32 = 22,5, arrondi ici à 22        40 x 22 = 880 jetons
```

Le serveur en a compté 882 : les 880 carreaux, et deux marques pour dire « ici commence une image » et « ici elle finit ». Le compte est bon.

::: question
« Et une page A4 numérisée ? »
:::

::: reponse
À 300 points par pouce : 2 480 sur 3 508. Le calcul donne environ 8 500 carreaux. Notre modèle n'en accepte pas autant : le serveur a **réduit** l'image, et n'en a gardé que 2 054 jetons. Il ne l'a dit à personne.
:::

C'est le point le plus important de cette section. Presque tous les services réduisent les grandes images. Un texte de 14 points peut en faire 5 à l'arrivée (`01_image_en_jetons.py`) :

```text
image                       jetons   un texte de 14 points devient
capture d'écran               2040   14.0 points
capture d'écran                966    9.8 points
page numérisée à 300 dpi      3975    9.6 points
page numérisée à 300 dpi       962    4.7 points   illisible ?
```

Chez nous, un texte de 7 points se lisait encore ; à 5, le modèle inventait. Avant d'accuser le modèle, regardez **l'image qu'il a reçue**. Ouvrez-la, à sa taille. Vous ne lisez pas ? Lui non plus. Mais lui répondra.

## Un son devient une image

Un son est une longue liste de nombres : la position de la membrane du micro, 16 000 fois par seconde. Illisible. Regardons plutôt **quelles notes** il contient, à chaque instant (`02_son_en_image.py`) :

```text
 2000 Hz |.........+######
 1750 Hz |................
 …
  750 Hz |................
  500 Hz |#######.........
         +----------------> le temps, une seconde
```

Une note grave, un silence, une note aiguë : on le **voit**. Cette image s'appelle un spectrogramme. Whisper, le modèle de transcription le plus répandu, travaille dessus.

![Un modèle qui écoute d'un côté, et écrit de l'autre](diagrams/parole.dot){#fig:parole width=92%}

À droite, le **décodeur** est un petit modèle de langage. Il écrit mot après mot, en regardant le son **et les mots déjà écrits**. Voilà la réponse à notre première question : si le son est mauvais, il continue la phrase avec ce qu'il sait du langage. Il a été entraîné sur 680 000 heures [@radford2022whisper] ; il sait faire de belles phrases.

::: arret
Pourquoi un « oui » d'une demi-seconde coûte-t-il aussi cher à transcrire que trente secondes de parole ? *Whisper reçoit toujours une image de trente secondes, complétée par du silence.*
:::

## Mesurer une transcription

Le **taux d'erreur par mot** (en anglais *word error rate*, WER) compte les mots remplacés, ajoutés ou oubliés, divisés par le nombre de mots vrais. Regardez ces trois transcriptions (`03_taux_d_erreur.py`) :

```text
1 erreurs sur 14 mots,   7%   … dans le parking du porc
2 erreurs sur 14 mots,  14%   euh ne fermez pas la barrière …
3 erreurs sur 14 mots,  21%   Refermez la barrière, il reste une voiture …
```

La deuxième a deux fois plus d'erreurs que la première, et ne gêne personne. La troisième dit **le contraire** de l'original. Un taux moyen ne remplace pas la question utile : le mot qui déclenche l'action est-il juste ?

## Ce qui trompe une oreille

Trois choses : le bruit, la taille du modèle, et les réglages. Huit phrases de parking, deux voix, et un bruit de plus en plus fort (`workflows/assistant/ecouter.py`) :

| Bruit ajouté | `tiny` | `base` | `small` |
|------|---|---|---|
| Aucun | 26 % | 18 % | 10 % |
| Souffle, à 10 décibels sous la voix | 37 % | 28 % | 11 % |
| Souffle, aussi fort que la voix | 94 % | 73 % | 46 % |
| Brouhaha, à 10 décibels sous la voix | 33 % | 22 % | 12 % |
| Brouhaha, à 5 décibels sous la voix | 53 % | 42 % | 14 % |
| Brouhaha, aussi fort que la voix | 93 % | 93 % | 74 % |
| Durée par phrase, sans bruit | 0,9 s | 1,2 s | 4,9 s |

: Mots faux, selon le bruit et la taille du modèle {#tbl:bruits}

Lisez la dernière colonne : le plus grand des trois résiste, et coûte quatre fois plus de temps. Pour un message différé, le choix est vite fait. Pour une conversation, non.

Huit phrases ne font pas un banc d'essai, et la machine travaillait à autre chose pendant la mesure. Retenez l'ordre de grandeur, pas les chiffres.

Et les réglages ? Mêmes sons, brouhaha à 5 décibels, modèle `small` :

| Réglage | Mots faux | « Combien reste-t-il de places au parking du Port ? » devient |
|-----|--|---------|
| Français annoncé | 14 % | combien reste-t-il de place au partout du port ? |
| Langue à deviner | 14 % | la même chose |
| Anglais annoncé | **100 %** | How much space is left in the port? |
| Avec les mots du métier | 11 % | Combien reste-t-il de place au partout du port ? |

La troisième ligne explique notre cliente. On a demandé de l'anglais ; il a rendu de l'anglais. **Un réglage faux ne donne pas une erreur, il donne une phrase.**

Donner les mots du métier (« barrière, abonnement, parking relais ») aide un peu le grand modèle. Avec le plus petit, c'était pire : 57 % au lieu de 46. Mesurez avant d'y croire.

::: {.minilab titre="Mini-lab 1 : transcrire un enregistrement bruité (30 min)"}
`examples/32/mini-labs/1-transcription`. Cinq messages sur un répondeur, quatre réglages mal choisis. Le dernier message ne contient personne.
:::

## Fabriquer une image : enlever du bruit

Voici une idée étrange. Pour apprendre à une machine à dessiner, on lui apprend à **nettoyer**.

Prenez une photo. Ajoutez un peu de neige, comme sur un vieux téléviseur. Demandez au modèle de retrouver la photo. Recommencez avec plus de neige, puis encore plus. À la fin, il sait partir d'une neige totale, et en tirer une image. Laquelle ? Celle que la neige lui suggère, et que votre phrase oriente.

![Deviner, avancer d'un pas, recommencer](diagrams/diffusion.dot){#fig:diffusion width=90%}

Vous pouvez suivre tout le calcul (`04_diffusion.py`). Notre machine ne connaît que trois images, `T`, `L` et `X`, de 25 points. À chaque étape, elle estime laquelle se cache dans le bruit :

```text
bruit  5.00   T  10%   L  22%   X  68%
bruit  3.29   T   3%   L  11%   X  87%
bruit  2.16   T   0%   L   1%   X  99%
bruit  1.42   T   0%   L   0%   X 100%
```

Au premier pas, elle hésite. Le bruit de départ penchait vers `X`, un tout petit peu ; chaque pas renforce ce choix. Changez la **graine**, le hasard du départ, et vous obtenez une autre lettre. Donnez la consigne « L », et le même bruit donne un `L`.

::: question
« Mais une vraie image a un million de points, et il existe plus de trois images ! »
:::

::: reponse
Oui, et c'est tout le travail du réseau de neurones : il **apprend** la devinette que nous avons pu calculer. Et pour que ce soit possible sur une machine ordinaire, la diffusion se fait sur une image réduite, huit fois plus petite de chaque côté, qu'un second réseau agrandit à la fin. C'est la diffusion **latente** [@rombach2022latent].
:::

**Une vidéo** est une suite d'images qui doivent se ressembler. Le modèle nettoie toutes les images **ensemble**, comme un bloc. Cinq secondes à 24 images par seconde, c'est 120 fois plus de points qu'une photo : les durées sont courtes, et les mains qui changent de forme viennent de là.

## Cinq réglages, pas davantage

| Réglage | Effet | Départ |
|---|--------|---|
| Graine | un autre dessin ; la même graine redonne la même image, sur la même machine | notez-la toujours |
| Étapes | trop peu : flou ; au-delà d'un seuil, plus aucun gain | 20 |
| Fidélité à la consigne (*cfg*) | bas : libre ; haut : couleurs brûlées | 7 pour ce modèle |
| Taille | le modèle a appris une taille ; loin d'elle, il dédouble les objets | 512 pour celui-ci |
| Consigne négative | ce que l'on ne veut pas | court |

Voici le même programme, sur le processeur de notre poste, avec Stable Diffusion 1.5. Un seul réglage change à chaque fois :

![Quatre étapes, puis vingt ; une autre graine ; une consigne à peine suivie](images/diffusion.jpg){#fig:essais width=100%}

| Essai | Réglage changé | Ce que l'on voit | Durée |
|---|---|------|---|
| 1 | 4 étapes | une tache rouge qui ressemble à une voiture | 79 s |
| 2 | 20 étapes | la voiture, les arbres, l'aquarelle demandée | 311 s |
| 3 | graine 7 | une autre voiture, un autre point de vue ; la roue est fausse | 316 s |
| 4 | fidélité 1 | la voiture reste, mais la rue, la lumière et l'aquarelle ont changé | 174 s |

Regardez les essais 1 et 4 à côté du 2 : même graine, et la voiture est **au même endroit**. Le bruit du départ avait déjà décidé de la composition, comme notre `X` de tout à l'heure.

Le quatrième essai va presque deux fois plus vite. Avec une fidélité de 1, le modèle ne calcule plus qu'une image par étape au lieu de deux : une avec la consigne, une avec la consigne négative. Le réglage est l'écart entre les deux.

::: {.minilab titre="Mini-lab 3 : construire un workflow d'image dans ComfyUI (30 min)"}
`examples/32/mini-labs/3-comfyui`. Trois fils sont branchés au mauvais endroit. Les quinze premières minutes se font sans rien télécharger.
:::

# Architecture

## Parler avec une machine : une affaire de tours

Deux personnes qui discutent laissent très peu de silence entre leurs phrases. Au-delà d'une seconde, on se demande si l'autre a entendu. Une application vocale doit donc aller vite, et surtout **savoir quand c'est à elle**.

![La personne coupe la réponse, et le modèle doit le savoir](diagrams/tour.puml){#fig:tour height=62%}

Combien de silence attendre avant de répondre ? Trop court, on coupe les gens qui réfléchissent. Trop long, on les ennuie (`06_silence.py`, avec une loi d'hésitations **inventée** pour l'exemple) :

```text
attendre  400 ms : 33% des personnes coupées
attendre  600 ms : 12% des personnes coupées
attendre 1200 ms :  1% des personnes coupées
```

Il n'y a pas de bonne valeur, seulement un choix. On le compense en laissant la personne **reprendre la parole** à tout moment.

## Faire couler, étape par étape

| Façon de faire | Réponse courte | Réponse moyenne | Longue explication |
|------|---|---|---|
| Attendre la fin de chaque étape | 2,0 s | 4,1 s | 9,3 s |
| Dire chaque phrase dès qu'elle est prête | 2,0 s | 2,4 s | 2,8 s |
| Et couper la première phrase à huit mots | 2,0 s | 2,0 s | 2,0 s |

: Temps avant le premier son, calculé par `05_latence.py` {#tbl:couler}

La longueur de la réponse disparaît du calcul. C'est la même idée que le fil de l'eau du chapitre 06 : le total ne change pas, l'attente, si.

## Une seule voix, ou une chaîne ?

| Architecture | Avantage | Inconvénient |
|------|--------|--------|
| **Chaîne** : transcrire, répondre, parler | chaque étape se remplace, se mesure, se relit | les délais s'ajoutent, le ton de la voix est perdu |
| **Modèle vocal direct** : du son au son | plus rapide, entend l'hésitation et le rire | cher, peu de choix, difficile à contrôler et à relire |

Nous prenons la chaîne. Entre deux étapes circule du **texte** : on peut le journaliser, le filtrer, et prouver ce qui a été compris.

# Workflow complet

![Huit étapes, trois modèles](diagrams/chaine.dot){#fig:chaine width=92%}

Le **meneur** décide : c'est lui que vous écrirez (`examples/32/solution`). Il ne contient aucun modèle. Des événements entrent, des ordres sortent. On peut donc le tester en une seconde, sans micro. L'**assistant** (`workflows/assistant`) exécute ses ordres avec de vrais modèles.

## Nœud 1 : entendre une voix

Un petit modèle, Silero, donne toutes les 32 millisecondes la probabilité qu'une voix soit présente. Deux seuils :

```{include="examples/32/solution/python3/meneur.py" lignes="40-41"}
```

Quand l'assistant parle, son propre haut-parleur revient dans le micro. Sans le second seuil, **il s'interrompt lui-même**, et recommence, sans fin.

## Nœud 2 : attendre la fin

600 millisecondes de silence, et le tour change. Une toux de 180 millisecondes ? Ignorée, avec sa raison.

## Nœuds 3 et 4 : transcrire, puis douter

```{include="examples/32/solution/python3/meneur.py" lignes="104-105"}
```

Whisper est connu pour écrire des phrases quand personne ne parle : souvent des fins de sous-titres, « Sous-titres réalisés par… », apprises avec les vidéos. Une étude de 2024 a compté environ **1 % de transcriptions avec un passage inventé**, dont 38 % comportaient un contenu nuisible [@koenecke2024careless]. Les personnes aphasiques, qui font de plus longs silences, en étaient plus souvent victimes : l'erreur tombe sur les plus fragiles. Trois filtres valent mieux qu'un : la présence d'une voix, la probabilité de silence donnée par Whisper, et une courte liste d'inventions connues.

## Nœud 5 : demander, avec l'image

L'image est jointe à la première question, puis elle reste en tête de la conversation. Le cache du chapitre 28 évite de la relire à chaque tour.

## Nœud 6 : couper en phrases

« Bonjour M. Petit. » Combien de phrases ? Une seule. Et « 3.5 euros », et « 1. Prenez votre ticket » ? Il faut des règles, et elles se testent :

```{include="examples/32/solution/python3/meneur.py" lignes="133-135"}
```

La première phrase est coupée plus tôt que les autres : c'est elle que l'on attend.

## Nœud 7 : parler, et pouvoir se taire

Pendant que la personne entend une phrase, la suivante se prépare. Et si elle dit « attendez » ? Trois choses doivent s'arrêter : le son, les phrases préparées, et **le modèle**, qui sinon écrit encore pour personne.

## Nœud 8 : retenir ce qui a été entendu

::: question
L'assistant devait dire trois phrases. On l'a coupé au milieu de la première. Que doit contenir la mémoire de la conversation ?
:::

Pas les trois phrases ! Sinon, au tour suivant, il dira « comme je vous l'ai expliqué », et la personne n'aura rien entendu. La mémoire garde les phrases finies, puis une part de la phrase coupée, selon le temps écoulé :

```{include="examples/32/solution/python3/meneur.py" lignes="77-82"}
```

::: panne
**Plus personne ne parle.** Un bruit de 250 ms coupe la réponse. Puis il est jugé trop court pour être une question, et il est ignoré. L'assistant se tait, et la personne attend. Le défaut ne vient d'aucune des deux règles, mais de leur **rencontre** : il fallait un bruit plus long pour couper que pour poser une question. Notre programme refuse maintenant de démarrer avec ce réglage.
:::

# Ce que nous avons mesuré

## Une conversation, chronomètre en main

Une question de quatre secondes, posée six fois, sur un poste calme. Whisper et Piper sont sur le processeur, le modèle de langage sur la carte graphique (`workflows/assistant/vocabulaire.json`) :

| Étape | Médiane |
|------|---|
| Attendre que la personne ait vraiment fini | 576 ms |
| Transcrire (`base`) | 479 ms |
| Modèle, jusqu'à la première phrase | 1 320 ms |
| Voix, jusqu'au premier son | 128 ms |
| **Total** | **2,5 s** |

: Du dernier mot de la question au premier mot de la réponse {#tbl:latence}

Trois observations avant de toucher à quoi que ce soit. Le modèle prend la moitié du temps. L'attente vient en deuxième, et ce n'est pas un calcul : c'est **un choix**. Et la voix, à laquelle tout le monde pense, ne compte presque pas.

La même question, posée pendant que la machine travaillait à autre chose : plus de quatre secondes. Mesurez dans les conditions du service.

Essayons deux réglages. Écrivez votre prédiction avant de lire.

**Une première phrase coupée à cinq mots au lieu de huit.** Le total passe de 2,5 à 2,3 secondes. Et l'on entend : « Un parking relais est un… espace de stationnement ». Deux dixièmes gagnés, une phrase cassée. Nous sommes revenus à huit.

**Un silence de 400 ms au lieu de 600.** La personne dit : « Bonjour. Pouvez-vous m'expliquer… »

```text
0,29 s  ecouter
1,09 s  transcrire  début : 256   fin : 704
1,49 s  demander    question : Aujourd'hui.
1,57 s  taire
```

« Bonjour » suivi d'une respiration : pour l'assistant, la question était finie. Il a transcrit « Aujourd'hui. », et lancé une réponse à cela. Deux dixièmes gagnés, une conversation perdue.

### Une erreur traverse toute la chaîne

Le premier jour, nous avons demandé ce qu'est un parking relais, **sans** donner les mots du métier. Voici l'échange, au mot près :

```text
entendu : pouvez vous m'expliquer en deux phrases, ce qu'est un parti nous relais.
réponse : Un parti nous relais est un groupe politique qui représente les intérêts
          de la communauté des personnes handicapées.
```

L'oreille s'est trompée d'un mot. Le modèle n'a rien trouvé d'étrange, et il a **inventé** un parti. La voix l'a lu avec assurance. Aucune des trois étapes n'est en panne.

Avec le vocabulaire du parking dans les réglages, l'oreille écrit « parking relais ». Une seconde barrière serait de faire répéter : « Vous parlez bien du parking relais ? »

Et l'image ? Avec notre écran des parkings, « où reste-t-il le plus de places ? » a reçu deux fois la même réponse : « au Port, 87 places ». L'écran affiche 402 pour le Stade. Lire quatre nombres, il sait. Les **comparer**, non. Encore un travail pour votre programme.

## Lire une facture

Trois factures dessinées par un programme : nous connaissons donc la vérité. Dix-neuf nombres sur chacune. La page mesure 2 480 sur 3 508 points ; on la réduit de plus en plus. Dernière ligne : seulement la zone des lignes, découpée dans la grande page.

| Hauteur envoyée | Un caractère mesure | Jetons | Nombres faux, sur 57 | Articles mal lus, sur 18 |
|---|---|---|---|---|
| 3 508 | 18 points, après réduction par le serveur | 2 087 | 0 | 0 |
| 1 400 | 14 points | 1 399 | 0 | 0 |
| 1 000 | 10 points | 717 | 0 | 0 |
| 700 | 7 points | 365 | 0 | 1 |
| **500** | **5 points** | **211** | **6** | **5** |
| zone découpée | 36 points | 1 995 | 0 | 0 |

: Une facture, six tailles, modèle de 4 milliards de poids {#tbl:factures}

Tout va bien, tout va bien, tout va bien, puis plus rien ne va. Il n'y a pas de pente douce : il y a **une marche**. Cherchez la vôtre avec vos documents, puis restez loin du bord. Ici, 1 000 points donnent le même résultat que 3 508, pour trois fois moins de jetons.

![La même facture, telle qu'elle est, puis telle que le modèle l'a reçue](images/facture-tailles.png){#fig:tailles width=88%}

Regardez ce qu'il a fait de la dernière ligne, le ticket thermique :

```text
vérité    29 x 21,69 = 629,01
lu        29 x 22,69 = 658,01
```

Un chiffre du prix est faux. Alors le montant aussi. Et **la multiplication est juste** ! Il n'a pas lu les deux nombres : il en a lu un, et rendu l'autre cohérent. Seul le total de la page l'a trahi.

::: {.question}
« On n'a qu'à lui dire de répondre null quand il ne lit pas bien. »
:::

::: {.reponse}
Nous l'avons fait. C'était écrit dans la consigne, et permis par le schéma. Sur les 57 nombres à 500 points : 5 faux au lieu de 6, et **aucun null**. Il ne sait pas qu'il ne voit pas. Sur la capture d'écran, en revanche, le droit de répondre « absent de l'image » marche très bien : quand l'information n'est pas là, il le dit. **Absent** et **illisible** sont deux problèmes différents.
:::

Le bon juge, c'est l'arithmétique : sur les six lectures à 500 points, cinq contenaient un nombre faux, et les cinq ont été arrêtées. La sixième avait tous ses nombres justes. C'est elle qui ouvre notre incident.

**Un dernier piège.** Sur la capture d'écran, onze questions, dix bonnes réponses. La onzième : « Combien de voitures sont garées au parking de la Gare ? » L'écran affiche 12 places libres sur 240. Réponse : « 12 voitures sont garées. » Le bon nombre est 228. Il a **lu** au lieu de **calculer**. Demandez-lui les deux nombres, et faites la soustraction vous-même.

::: {.minilab titre="Mini-lab 2 : interroger un document image (30 min)"}
`examples/32/mini-labs/2-document`. De vraies lectures d'un vrai modèle, certaines fausses. À vous d'écrire le contrôle qui les attrape, **sans connaître la bonne réponse**.
:::

# Technologies

<!-- acteurs vision-langage : Modèles de vision et langage -->

<!-- acteurs vision : Vision par ordinateur -->

<!-- acteurs transcription : Transcription de la parole -->

<!-- acteurs synthese-vocale : Synthèse vocale -->

<!-- acteurs image : Fabrication d'images -->

<!-- acteurs video : Fabrication de vidéos -->

<!-- acteurs agent-vocal : Agents vocaux -->

| Besoin | Notre choix | Autre choix | Quand changer |
|-----|-----|------|------|
| Transcrire | faster-whisper | whisper.cpp, Moonshine | sans Python ; sur un petit appareil |
| Transcrire en direct | par tour de parole | une interface de programmation temps réel | sous-titres mot à mot |
| Parler | Piper | Kokoro, ElevenLabs | une voix plus expressive |
| Voir | un modèle de vision local | un modèle hébergé plus grand | documents difficiles, si le contrat le permet |
| Lire des documents en nombre | Docling, chapitre 10 | un modèle de vision | mises en page rares |
| Conduire une conversation | notre meneur | Pipecat, LiveKit Agents | téléphone, plusieurs personnes, vraie production |

**Ce que nous avons pratiqué ici** : faster-whisper 1.2.1, Piper 1.9.2, Silero, un modèle Qwen3.5 de 4 milliards de poids avec son module de vision dans llama.cpp, ComfyUI 0.50.0. Les autres sont décrits d'après leur documentation.

# Référence technique

## Le meneur : événements reçus

| Type | Champs | Sens |
|---|-----|--------|
| `son` | `t`, `voix` | probabilité d'une voix dans cette trame |
| `texte` | `t`, `tour`, `texte`, `silence` | la transcription du tour |
| `jeton` | `t`, `tour`, `texte` | un morceau de la réponse |
| `fin` | `t`, `tour` | le modèle a fini d'écrire |
| `panne` | `t`, `tour` | une étape a échoué |
| `lecture` | `t`, `tour`, `phrase`, `etat`, `duree` | le haut-parleur commence (`debut`) ou finit (`fin`) une phrase |

## Le meneur : ordres donnés

| Ordre | Champs | Sens |
|---|-----|--------|
| `ecouter` | `debut` | quelqu'un parle, depuis `debut` |
| `transcrire` | `tour`, `debut`, `fin` | envoyer ce morceau de son à l'oreille |
| `ignorer` | `raison` | `trop court`, `vide`, `silence` ou `invention` |
| `demander` | `tour`, `messages` | interroger le modèle avec cette mémoire |
| `dire` | `tour`, `phrase`, `texte` | donner cette phrase à la voix |
| `latence` | cinq durées et le total | au premier son de chaque réponse |
| `taire` | `tour`, `entendu` | tout arrêter pour ce tour |
| `fini` | `tour` | la réponse a été entendue en entier |
| `bilan` | `tours`, `interrompus`, `ignores` | à la fermeture |

## Les réglages

```{include="examples/32/donnees/conversation.json" lignes="2-16"}
```

| Réglage | S'il est trop petit | S'il est trop grand |
|-----|-----|-----|
| `silence_ms` | coupe les gens qui réfléchissent | paraît lent |
| `coupure_ms` | s'arrête au moindre bruit | ne se laisse pas interrompre |
| `seuil_coupure` | s'interrompt lui-même | il faut crier |
| `premiere_max` | débit haché | premier son tardif |

## Diagnostiquer une transcription

| Symptôme | Cause probable | Vérification |
|-----|-----|------|
| Belle phrase, sans rapport | langue mal annoncée | la langue rendue par le modèle |
| Phrase répétée en boucle | long silence, ou mémoire du texte précédent | couper le son aux silences |
| Formule de sous-titres | personne ne parle | présence de voix |
| Noms propres faux, le reste juste | vocabulaire inconnu | donner un indice, ou un modèle plus grand |
| Tout est faux | bruit, distance, son compressé | **écouter l'enregistrement** |
| Début de phrase manquant | découpe trop serrée | garder 100 ms avant la voix |

La première vérification est toujours la même : mettez un casque.

## Combien de jetons ?

| Entrée | Calcul | Exemple |
|----|------|----|
| Image | (largeur / 32) x (hauteur / 32), après réduction éventuelle | 1 280 x 720 : 880 |
| Page A4 à 300 points par pouce | idem | 8 500, réduite à 2 000 par notre serveur |
| Son, pour Whisper | toujours 30 secondes | 1 500 positions |
| Vidéo | images gardées x jetons par image | une image par seconde, une minute : 55 000 |

Le carreau de 32 points vaut pour la famille Qwen récente. Chaque famille a le sien : vérifiez avec le compte rendu par votre serveur.

## Commandes

```bash
make image-voix                                               # une fois ; contient les modèles
V="python3 scripts/conteneur.py voix python3 examples/32"
$V/mini-labs/1-transcription/essayer.py corrige
$V/workflows/assistant/ecouter.py silences
cd examples/32/workflows/diffusion && ./comfyui.sh preparer && ./comfyui.sh servir
python3 fabriquer.py --regler 5.seed=7 --sortie image.png
```

Pour l'assistant et la vision, il faut un modèle qui voit, et un conteneur qui peut l'atteindre. La marche à suivre est dans `examples/32/README.md`.

# Sécurité

- **Une voix est une donnée personnelle**, et une donnée biométrique dès qu'elle sert à reconnaître quelqu'un (chapitre 24). Prévenez avant d'enregistrer. Jetez le son dès que le texte est vérifié.
- **Copier une voix demande l'accord de son propriétaire.** Les outils le permettent à partir de quelques secondes. Un accord écrit, pour un usage précis, et révocable.
- **Ne jamais identifier une personne à sa seule voix.** Une voix se copie. Pour un geste sensible, on rappelle sur un numéro connu.
- **Dites que c'est une machine.** Le règlement européen sur l'IA demande d'informer la personne au plus tard au premier contact, et de marquer les contenus synthétiques (article 50, chapitre 24).
- **Une image peut contenir des ordres**, écrits en petit ou presque invisibles. C'est l'injection indirecte du chapitre 23 : ce que l'image dit est une donnée.
- **La licence du modèle compte.** Stable Diffusion 1.5 interdit certains usages ; d'autres modèles interdisent le commerce. Lisez avant de publier.

## Prouver d'où vient une image

Peut-on détecter une image fabriquée ? Mal : les détecteurs se trompent dans les deux sens. On prend le problème à l'envers, en **étiquetant** les images à leur naissance.

![Une étiquette prouve quand elle est là, et ne dit rien quand elle manque](diagrams/provenance.dot){#fig:provenance width=92%}

La norme C2PA fait cela : une histoire signée, attachée au fichier. Notre version réduite (`07_provenance.py`) en montre les limites :

```text
intacte               étiquette valable : fabriquée par un modèle, …
un point modifié      l'image a changé depuis l'étiquette
histoire réécrite     étiquette falsifiée
capture d'écran       aucune étiquette : on ne sait rien
mensonge bien signé   étiquette valable : photographie prise à Lyon
```

Relisez la dernière ligne. La signature prouve **qui** l'affirme, pas que c'est vrai. La norme le dit elle-même : elle ne porte pas de jugement sur la véracité.

# Coûts et performance

- **La vision se paie au carreau.** Réduire une capture de moitié divise son prix par quatre. Mesurez la plus petite taille qui répond encore juste.
- **La zone utile bat la page entière** : moins de jetons, et des caractères plus grands.
- **La transcription ne coûte presque rien** sur un processeur, avec un petit modèle. C'est le modèle de langage qui domine la facture et l'attente.
- **Une image fabriquée coûte ses étapes.** Moitié moins d'étapes, moitié moins de temps.
- **Un appel vocal occupe des ressources pendant toute sa durée**, silences compris. Fixez une durée maximale.

# Étude de cas

::: {.cas titre="McDonald's, 2021 à 2024 : la commande vocale au volant"}
Un assistant vocal prend les commandes dans plus de cent restaurants. Au bout de trois ans, l'enseigne arrête l'essai, mené avec IBM [@rogers2024mcdonalds].
:::

Que sait-on ? La note interne parle de « succès à ce jour », et veut explorer la commande vocale « plus largement ». Deux sources anonymes, elles, citent des difficultés avec **les accents et les dialectes**. Un analyste financier estime la justesse entre 80 et 85 %, et juge qu'il en faudrait au moins 95. L'enseigne a refusé de commenter la justesse.

::: question
85 % de commandes justes, est-ce bon ?
:::

Faisons le calcul. Un restaurant sert 300 voitures dans la journée. À 85 %, il corrige **45 commandes par jour**, devant une file de voitures. À 95 %, encore 15. Un employé qui surveille l'écran en permanence, c'est l'employé que l'on voulait libérer.

Et 85 % en moyenne cache une question plus grave : **85 % pour qui ?** Si les erreurs tombent surtout sur les personnes qui ont un accent, le service est bon pour les uns et mauvais pour les autres. Une moyenne ne le montre pas.

Que retenir ?

1. **Mesurer par groupe** : accent, âge, bruit, type de voiture. Pas une moyenne.
2. **Mesurer la commande, pas les mots.** « Deux cafés » entendu « douze cafés » : une seule erreur de mot.
3. **Relire avant d'agir.** « Deux cafés, c'est bien cela ? » coûte deux secondes.
4. **Une sortie vers une personne**, toujours, en un mot.
5. **Un essai arrêté n'est pas un échec honteux.** Cent restaurants sur des milliers : c'était la bonne taille pour apprendre.

::: attention
Ces chiffres viennent d'un article de presse et d'un analyste, pas d'une mesure publiée par l'entreprise. Nous n'avons pas trouvé mieux. Citez-les comme tels.
:::

::: arret
1. Votre assistant vocal affiche 92 % de satisfaction. Que demandez-vous ? *Qui a raccroché avant de répondre à l'enquête ?*
2. Comment tester les accents sans enregistrer vos clients à leur insu ? *Des volontaires, avec leur accord, ou un corpus public ; et en service, des enregistrements consentis.*
3. Quelle commande ne confieriez-vous jamais à la voix seule ? *Un paiement, une annulation définitive : tout ce qui ne se rattrape pas.*
:::

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|------|------|------|
| Envoyer la page entière | des chiffres devinés | recadrer la zone utile, regarder l'image envoyée |
| Croire un format juste | un JSON parfait, un montant faux | l'arithmétique, une seconde lecture |
| Demander un calcul à l'image | il lit un nombre voisin | il lit, le programme calcule |
| Laisser la langue au hasard | une belle phrase inventée | annoncer la langue |
| Transcrire le silence | des sous-titres imaginaires | vérifier la présence d'une voix |
| Attendre la réponse complète | cinq secondes de vide | phrase par phrase |
| Ne pas pouvoir être coupé | les gens raccrochent | écouter pendant que l'on parle |
| Tout garder en mémoire | « comme je vous l'ai dit » | seulement ce qui a été entendu |
| Un seul essai d'image | on juge la graine, pas la consigne | quatre graines |

## Incident : le modèle lit un texte absent de l'image

::: {.incident titre="Vingt-quatre prises de recharge"}
**Le signalement.** Le magasin attend vingt-quatre prises de recharge pour voitures. Il a reçu vingt-quatre lisses de barrière. Personne n'a jamais commandé de prises. Tous les contrôles étaient verts. Dossier : `examples/32/incident`. Trente minutes.
:::

**Première piste, à écarter** : le fournisseur se serait trompé. Sa facture porte bien « Barrière, lisse de rechange ».

**Deuxième piste** : un nombre mal lu. Refaites les comptes : ils sont justes, au centime près.

**L'indice** est une ligne du journal qui n'est pas une erreur :

```{include="examples/32/incident/journal.txt" lignes="2-3"}
```

![Six étapes, et aucune n'a échoué](diagrams/incident.dot){#fig:incident width=95%}

**La cause.** Une règle d'économie, ajoutée la veille, réduit les images à 500 points. Un caractère n'en mesure plus que cinq. Le modèle a vu une forme floue après « Barrière », puis la fin d'un mot en « …de rech…ge ». Il a complété avec ce qui se dit le plus souvent. Une lisse de rechange est rare ; une prise de recharge, on en parle partout. **C'est la vraie réponse du modèle devant cette image**, mot pour mot. Le journal autour est écrit pour l'exercice.

**Pourquoi rien n'a sonné.** Le schéma contrôle la forme. L'arithmétique contrôle les nombres. Personne ne contrôlait **les mots**. Pire, le magasin a créé l'article inconnu tout seul : la seule alarme possible a été transformée en automatisme.

**Les corrections**, de la plus sûre à la plus faible :

1. Un article absent du catalogue va à une personne. Cette barrière-là marche même si l'image est mauvaise.
2. La passerelle calcule la taille du plus petit caractère, et refuse d'envoyer sous 9 points.
3. On envoie la zone utile, agrandie, au lieu de la page entière.
4. L'image **envoyée** est conservée avec la réponse. Sans elle, ce dossier n'aurait jamais été compris.

La consigne « ne devine jamais » n'est pas dans la liste. Elle y était déjà.

# Synthèse

::: retenir
- Une image devient des **carreaux**, un son devient une image. Calculez les jetons.
- Un modèle qui devine répond toujours : prévoyez le droit de dire « illisible ».
- **Regardez l'image envoyée. Écoutez le son envoyé.** Avant tout le reste.
- Le taux d'erreur moyen cache le mot qui compte, et les personnes mal servies.
- Diffusion : partir du bruit, deviner, avancer d'un pas.
- Vocal : phrase par phrase, interruptible, et une mémoire de ce qui a été **entendu**.
- Une étiquette signée dit qui affirme, pas ce qui est vrai.
- Prévenir, demander l'accord, garder le moins possible.
:::

Il ne manque plus rien à votre boîte à outils. Le chapitre 33 vous demande de vous en servir.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Whisper : <https://arxiv.org/abs/2212.04356>
- Les textes inventés par Whisper : <https://arxiv.org/abs/2402.08021>
- L'image en carreaux (ViT) : <https://arxiv.org/abs/2010.11929>
- CLIP : <https://arxiv.org/abs/2103.00020>
- Diffusion latente : <https://arxiv.org/abs/2112.10752>
- C2PA, explications : <https://spec.c2pa.org/specifications/specifications/2.2/explainer/Explainer.html>
- Règlement européen sur l'IA, article 50 : <https://artificialintelligenceact.eu/article/50/>
- McDonald's arrête l'essai : <https://www.cnbc.com/2024/06/17/mcdonalds-to-end-ibm-ai-drive-thru-test.html>
- ComfyUI : <https://github.com/Comfy-Org/ComfyUI>
- faster-whisper : <https://github.com/SYSTRAN/faster-whisper>
- Voix de Piper : <https://huggingface.co/rhasspy/piper-voices>

Les adresses ont été consultées le 25 décembre 2026.
