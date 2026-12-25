# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 11 h encadrées (cours 3 h, démonstration 1 h, pratique 6 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitres 04 (fonctionnement des LLM) et 21 (évaluation), notions de PyTorch |
| Chapitres liés | 05 (modèles locaux), 11 et 12 (RAG), 26 (MLOps), 28 (LLMOps) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les méthodes d'adaptation | Associer méthode et objectif |
| Expliquer | Expliquer LoRA avec des matrices | Nombre de paramètres calculé à la main |
| Développer | Adapter un petit modèle | Gain mesuré sur un jeu séparé |
| Diagnostiquer | Diagnostiquer surapprentissage et oubli | Courbes interprétées correctement |
| Concevoir | Choisir entre prompt, RAG et fine-tuning | Arbre de décision appliqué à cinq cas |

# Le problème

L'équipe de Karim reçoit des milliers de lignes de journaux. Chacune doit devenir une fiche, avec les codes de la maison :

```text
prod-web1 kernel: eth0: Link is Down
→ {"code": "R2", "target": "eth0", "urgency": "high"}
```

`R2` veut dire « lien réseau coupé ». Aucun modèle au monde ne le sait : c'est un code **de la maison**.

Un très petit modèle tourne déjà sur place, sans carte graphique : SmolLM2, 135 millions de poids. Karim lui donne la liste des codes, et la même ligne. Voici sa réponse, sans retouche :

```text
The process mariadb is not running, and the process mariadb is not running,
the process mariadb is running, and the process mariadb is running.
```

Même avec quatre exemples dans la consigne, il remplit correctement 2 % des fiches.

« Il faut un plus gros modèle », dit l'un. « Il faut l'entraîner sur nos données », dit l'autre. « Trois expressions régulières suffiraient », dit la troisième. **Les trois peuvent avoir raison.**

**La question de ce chapitre** : quand faut-il apprendre quelque chose à un modèle ? Comment le faire, sans abîmer ce qu'il savait ? Et comment savoir si cela en valait la peine ?

::: attention
**Tout a été exécuté** le 25 décembre 2026, avec PyTorch 2.16.0, Transformers 5.27.1, PEFT 0.22.0 et TRL 1.20.0. Les lignes de journaux sont **fabriquées**. L'atelier tourne sur un processeur ordinaire. Pour multiplier les essais, nous avons utilisé une petite carte graphique d'ordinateur portable : chaque tableau le précise.
:::

# Concepts

## Décider avant d'entraîner

**Adapter** un modèle (*fine-tuning*), c'est poursuivre son entraînement avec vos exemples. Ses poids changent. C'est puissant, long à préparer, et difficile à défaire. On n'y vient donc pas en premier.

![Quatre réponses possibles, dans l'ordre où il faut les essayer](diagrams/decision.dot){#fig:decision width=92%}

Une image aide à choisir. Vous accueillez une nouvelle personne dans l'équipe :

- la **consigne**, c'est le mot laissé sur son bureau le matin ;
- le **RAG**, c'est l'armoire de documents, où elle va chercher ;
- l'**adaptation**, c'est l'apprentissage du métier, le geste qui devient naturel ;
- le **code**, c'est la calculatrice. On ne demande pas à quelqu'un d'apprendre à multiplier de tête.

::: question
Notre documentation change chaque mois. Et si nous adaptions le modèle dessus ?
:::

::: reponse
Non. Une adaptation enseigne mal les **faits**. Des chercheurs l'ont mesuré : un modèle apprend plus lentement les exemples qui apportent un savoir nouveau. Et une fois appris, ils le poussent à **inventer** davantage [@gekhman2024new]. De plus, un modèle ne cite pas sa source, et on ne corrige pas une page dans ses poids. Pour des faits : le RAG.
:::

Reste la question de l'argent. Une consigne longue se paie à **chaque** ligne. Une adaptation se paie **une fois**, puis à chaque mise à jour (`01_decider.py`) :

```text
lignes par mois  4 exemples  recherche, 6          adapté
         10 000         1 215 €         2 899 €         7 922 €
      1 000 000         2 683 €         4 770 €         8 093 €
    100 000 000       149 520 €       191 880 €        25 200 €
l'adaptation devient moins chère à partir de 5 128 205 lignes par mois
```

Les prix sont des hypothèses, écrites en tête du fichier : changez-les. L'ordre de grandeur, lui, surprend toujours. En dessous de quelques millions d'appels par mois, l'argent n'est pas un argument. Il en reste d'autres : la vitesse, ou l'interdiction de sortir les données.

## Fabriquer les exemples

Un exemple est une petite conversation : une consigne, une question, et **la réponse que l'on veut**. Cet apprentissage par bons exemples s'appelle **SFT** (*supervised fine-tuning*).

Regardons ce que le modèle voit vraiment (`03_masque.py`) :

```text
<|im_start|>system
Sort one server log line.<|im_end|>
<|im_start|>user
prod-web1 kernel: eth0: Link is Down<|im_end|>
<|im_start|>assistant
{"code": "R2"}<|im_end|>

41 jetons, dont 32 masqués. Appris : ['{"', 'code', '":', ' "', 'R', '2', '"}', '<|im_end|>', '\n']
```

Deux détails décident de tout.

**Le masque.** L'erreur n'est comptée que sur la réponse. Sinon, le modèle passerait l'essentiel de son temps à apprendre à écrire… des journaux.

**Le jeton de fin.** `<|im_end|>` fait partie de la réponse à apprendre. Oubliez-le, et le modèle ne saura jamais **s'arrêter**.

::: panne
**Le gabarit n'est pas un détail.** Ces balises viennent du *chat template*, livré avec le modèle. Entraînez avec un gabarit, servez avec un autre, et vous retrouvez le décalage du chapitre 26 : aucune erreur, de mauvaises réponses. Utilisez toujours celui du modèle, des deux côtés.
:::

### Ce qu'il faut refuser

Voici le fichier que l'on reçoit vraiment, et ce qu'en dit notre programme de tri :

```text
608 lignes lues, 498 gardées
refus : cible 9, urgence 11, fuite 12, doublon 15, code 7, contradiction 12, trop 42, champ 1, secret 1
```

- **cible** : l'annotateur a écrit un nom qui n'est pas dans la ligne. Le modèle apprendrait à **inventer** ;
- **contradiction** : la même phrase, deux codes. Il apprendrait à tirer à pile ou face ;
- **trop** : la même phrase, soixante fois. Il ne verrait plus qu'elle ;
- **secret** : un mot de passe dans une ligne. Un modèle peut réciter ce qu'il a lu ;
- **fuite** : la phrase est aussi dans le test.

Les exemples peuvent venir d'un grand modèle : on parle de **données synthétiques**. C'est utile et rapide. Il recopie aussi ses erreurs, ses tics, et sa licence l'interdit parfois. Le tri est le même, et un échantillon est relu par une personne.

### Couper par tournure, pas par ligne

« eth0: Link is Down » et « eth1: Link is Down » sont deux lignes, et une seule **tournure**. Mettez l'une à l'entraînement et l'autre à la validation : le modèle a déjà vu la réponse.

![À gauche, le même entraînement jugé de deux façons. À droite, chaque point est un essai](images/essais.png){#fig:essais width=100%}

Regardez le dessin de gauche. Un seul entraînement, deux validations. La grise contient des tournures déjà vues : elle tombe à 0,001, presque la perfection. La bleue contient des tournures neuves : elle s'arrête à 0,050. **La grise aurait suffi à vous faire signer la mise en service.**

::: {.minilab titre="Mini-lab 1 : formater un jeu de conversations (30 min)"}
`examples/27/mini-labs/1-conversations`. De vrais tickets, avec leurs notes internes, leurs messages en double, et un client qui écrit une balise du modèle.
:::

## LoRA, avec des matrices que l'on peut écrire

Un modèle est surtout une pile de grandes matrices. Entraîner les 135 millions de nombres de SmolLM2 est possible. Pour sept milliards, il faut 112 Go de mémoire, sans compter les calculs intermédiaires.

L'idée de **LoRA** tient en une phrase : ne touchez pas à la grande matrice, et apprenez **à côté** une petite correction [@hu2021lora].

![Une grande matrice gelée, et un passage étroit à côté](diagrams/lora.dot){#fig:lora width=92%}

Prenons une matrice $W$ de quatre lignes et trois colonnes. Elle est **gelée**. On apprend $A$, une ligne, et $B$, une colonne :

$$ W = \begin{pmatrix} 1 & 0 & 2 \\ 0 & 1 & 0 \\ 3 & 0 & 1 \\ 0 & 2 & 0 \end{pmatrix} \qquad A = \begin{pmatrix} 1 & 0 & -1 \end{pmatrix} \qquad B = \begin{pmatrix} 2 \\ 0 \\ 1 \\ 0 \end{pmatrix} $$

Pour l'entrée $x = (1, 2, 3)$ :

- le chemin gelé : $Wx = (7, 2, 6, 4)$ ;
- le petit chemin : $Ax = 1 - 3 = -2$, puis $B \times (-2) = (-4, 0, -2, 0)$ ;
- la somme : $(3, 2, 4, 4)$.

Vérifiez avec $W + BA$, une seule matrice : le même résultat (`02_lora.py`). On a appris $3 + 4 = 7$ nombres, au lieu de $12$. Ici, le gain est mince. Sur une vraie matrice, il est énorme :

$$ \text{nombres appris} = r \times (\text{entrée} + \text{sortie}) $$

```text
  up_proj    576 × 1536 =  884736 nombres, LoRA de rang 8 : 16896
rang  1 sur 30 couches :    305280 nombres appris, 0.3% de 106168320
rang  8 sur 30 couches :   2442240 nombres appris, 2.3% de 106168320
```

À la main, pour `up_proj` : $8 \times (576 + 1\,536) = 16\,896$. La bibliothèque affichera 2 442 240 au premier entraînement. C'est **votre** calcul.

::: retenir
$r$ est le **rang** : la largeur du passage. $B$ commence à **zéro** : au départ, la correction est nulle, et le modèle est exactement celui d'avant. Puis tout est multiplié par $\alpha / r$, un simple bouton de volume.
:::

### QLoRA : la grande matrice sur quatre bits

Puisque $W$ est gelée, on peut la ranger plus petit. **QLoRA** garde chaque poids sur quatre bits, soit seize valeurs possibles [@dettmers2023qlora]. Lesquelles ? Presque tous les poids sont proches de zéro : on serre donc les valeurs à cet endroit. Sur une vraie matrice (`04_quatre_bits.py`) :

```text
espacées également   erreur moyenne 10.7% de l'écart type
NF4                  erreur moyenne 9.4% de l'écart type

un modèle de 7 milliards de poids, pour l'entraîner (hors calculs intermédiaires) :
  tout, en 32 bits                112.0 Go
  LoRA à 0,5 %, base en 16 bits    14.6 Go
  QLoRA à 0,5 %, base en 4 bits     4.5 Go
```

$A$ et $B$ restent précises : ce sont elles qui apprennent. Nous l'avons essayé pour de vrai, avec `bitsandbytes`, même jeu et même graine. Les poids passent de 538 à 166 Mo. L'entraînement prend 178 secondes au lieu de 168. Et le résultat tombe de **82 % à 58 %** de fiches exactes. Notre modèle est trop petit pour que quatre bits lui suffisent, et la place gagnée ne servait à rien. QLoRA est un outil pour ce qui **ne tient pas** autrement.

::: {.minilab titre="Mini-lab 2 : calculer le gain de mémoire de LoRA (30 min)"}
`examples/27/mini-labs/2-memoire`. Votre carte a 16 Go, le modèle sept milliards de poids. Est-ce que cela tient ? Une minute de calcul, avant une semaine de location.
:::

## Lire un entraînement

La **perte** mesure l'erreur sur les jetons attendus. Une **époque** est un passage sur toutes les données. Le **pas d'apprentissage** est la taille de chaque correction. Voici nos essais. Même modèle, mêmes 600 lignes, et une seule chose qui change à la fois :

| Ce qui change | Fiches exactes, tournures neuves | Culture générale |
|-------------|--------|-----|
| **Repère** : 11 tournures par code, rejeu, rang 8, pas de 10^−3^ | de 76 à 83 % | 72 à 75 % |
| 2 tournures par code | de 35 à 44 % | 72 à 80 % |
| 5 tournures par code | de 74 à 76 % | 72 à 75 % |
| 2 400 lignes au lieu de 600, mêmes tournures | de 85 à 88 % | 72 à 82 % |
| sans rejeu | de 68 à 80 % | **10 à 20 %** |
| 150 lignes, vues quatre fois plus | 61 % | 72 % |
| rang 1 | 54 % | 72 % |
| rang 32 | 85 % | 80 % |
| pas de 2 × 10^−5^, valeur par défaut | **3 %** | 80 % |
| pas de 10^−2^ | 53 % | **30 %** |
| tous les poids, sans LoRA | 79 % | 80 % |

: Un modèle de 135 millions de poids, 144 lignes de validation. « De … à … » : trois graines. Un seul nombre : un seul essai {#tbl:essais}

::: attention
**Regardez les colonnes « de … à … ».** Rien ne change d'une ligne à l'autre, sauf la graine du hasard. Et le résultat bouge de plusieurs points. Un seul essai ne prouve rien. Lancez-en trois, avant de dire « mieux ».
:::

Trois choses à lire dans ce tableau :

- **La variété d'abord.** Avec deux façons de dire chaque chose, 600 lignes ne donnent qu'une quarantaine de points. Avec cinq, 75. C'est le plus grand écart du tableau, et il se gagne en relisant des journaux, pas en louant une carte.
- **Le pas d'apprentissage ensuite.** Trop petit, rien ne s'apprend. Trop grand, tout s'abîme, le métier comme le reste.
- **Le reste est du détail.** Rang 8, rang 32, tous les poids : les écarts sont de la taille du hasard. Un seul essai par ligne ne permet pas de les classer. **Nous ne concluons donc pas.**

::: {.minilab titre="Mini-lab 3 : repérer un surapprentissage (30 min)"}
`examples/27/mini-labs/3-surapprentissage`. Deux courbes, quatre maladies. Et une validation trop belle pour être vraie.
:::

## L'oubli

Revenez au dessin de droite, [](#fig:essais). En abscisse, le métier : les fiches exactes. En ordonnée, quarante questions toutes simples. La capitale de la France, le nombre de pattes d'une araignée, le contraire de chaud.

Le modèle d'origine en réussit 75 %. Après l'adaptation, en orange, de 10 à 20 % selon la graine. Voici ses réponses :

```text
How many legs does a spider have?
    {"code": "A2", "target": "spider", "urgency": "low"}
What is the chemical formula of water?
    {"code": "H2O", "target": "water", "urgency": "low"}
```

Il n'est pas « devenu bête ». On lui a montré 600 fois que **toute** question appelle une fiche. Il l'a appris. C'est l'**oubli catastrophique**.

Le remède est presque amusant. Avant l'entraînement, on demande au modèle d'origine de répondre à des questions ordinaires. On garde **ses propres réponses**, et on les mélange aux exemples du métier : 84 petites conversations pour 600 lignes. C'est le **rejeu**. En bleu sur le dessin : de 72 à 82 %, et rien de perdu sur le métier.

LoRA oublie moins qu'un entraînement complet, une étude l'a mesuré [@biderman2024lora]. Moins ne veut pas dire pas. Nos points orange sont tous du LoRA.

Second remède, plus simple encore : **débrancher**. L'adaptateur est un fichier à part, de dix mégaoctets. Pour une fiche, on le branche. Pour une conversation, non. Le modèle d'origine est toujours là, intact.

## Quand la bonne réponse n'est pas unique

![Quatre façons d'apprendre, selon ce que vous avez sous la main](diagrams/preferences.dot){#fig:methodes width=88%}

Le SFT montre **la** bonne réponse. Parfois, on ne sait dire que « celle-ci plutôt que celle-là ». C'est le travail de **DPO** [@rafailov2023dpo]. On lui donne des paires. Il augmente l'écart entre la préférée et la rejetée, par rapport au modèle de départ. Trois lignes de tableau suffisent (`05_preferer.py`) :

```text
DPO : réponse choisie, réponse rejetée
  au départ, rien n'a changé   marge +0.00   perte 0.693
  la choisie monte             marge +0.50   perte 0.474
  la rejetée descend           marge +0.50   perte 0.474
  les DEUX descendent          marge +1.40   perte 0.220
```

::: arret
Regardez la dernière ligne. La perte est la meilleure du tableau. Que s'est-il passé ? *La bonne réponse est devenue **moins** probable. La mauvaise a simplement baissé plus vite. DPO ne regarde qu'un écart. Surveillez donc aussi la probabilité de la réponse choisie, et lisez de vraies réponses.*
:::

**Et pour de vrai ?** Voici un essai qui a **échoué**, et il apprend plus qu'une réussite. Notre modèle donne toujours un code, même à « l'onduleur est sur batterie ». Nous voulions qu'il réponde `X0`, « aucun de ces codes ». Quarante lignes étrangères pour apprendre, vingt autres pour mesurer :

| Méthode | Étrangères refusées | Bonnes lignes refusées à tort |
|----------|-----|-----|
| modèle adapté, sans rien de plus | 0 % | 0 % |
| puis DPO, de 40 à 120 paires, huit réglages | **0 %** | 0 % |
| 40 refus ajoutés aux **exemples** d'entraînement, deux graines | **45 et 80 %** | 2 et 4 % |
| ces 40 refus, puis DPO par-dessus | de 0 à 15 % | 0 % |

: Apprendre à dire « aucun ». La marge du DPO était pourtant excellente {#tbl:dpo}

Pourquoi ? *Le DPO **trie** entre des réponses que le modèle sait déjà produire. `X0` n'avait jamais été vu. `probabilite.py` le mesure : au moment d'écrire le code, la probabilité du « X » passe de une sur cinq millions à une sur trois mille. Près de deux mille fois mieux, et toujours presque rien. La mauvaise réponse a baissé, une autre mauvaise réponse a pris sa place.* Et la dernière ligne ? *Dans nos paires, `X0` était rejeté sur les lignes du métier, pour éviter qu'il refuse tout. Le modèle a surtout retenu cela.*

::: retenir
**Montrez d'abord, préférez ensuite.** Une réponse nouvelle s'apprend par l'exemple. DPO vient après, avec beaucoup plus de paires, tirées de lignes que l'entraînement n'a pas vues. Et comptez combien de fois chaque réponse est choisie, et combien de fois rejetée.
:::

**GRPO** va plus loin : plus de paires. On pose une question, le modèle propose plusieurs réponses, et un **programme** les note [@shao2024deepseekmath]. Chacune est comparée à la moyenne de son groupe :

```text
  notes [1, 0, 0, 1]   avantages [1.0, -1.0, -1.0, 1.0]
  notes [0, 0, 0, 0]   avantages [0.0, 0.0, 0.0, 0.0]
```

Dernière ligne : tout le monde a zéro, donc personne n'apprend rien. Il faut que le modèle réussisse **parfois**. Et il faut une note que l'on ne peut pas tricher : le modèle apprendra à plaire à votre programme, pas à vous.

## Distiller, fondre, fédérer

**Distiller.** Un grand modèle répond à vos vraies questions, et un petit apprend ces réponses. C'est du SFT, avec un professeur. On y gagne la vitesse et le coût. Lisez les conditions d'usage du grand modèle : certaines l'interdisent.

**Fondre** (*merge*). On calcule $W + BA$ une fois, et l'on range le résultat (`06_fusionner.py`) :

```text
adaptateur tout neuf          écart 0.000000   B vaut zéro
adaptateur débranché          écart 0.000000   le modèle d'origine est intact
fondu, comparé à l'adaptateur écart 0.000060   le même modèle, sans pièce en plus
fondu, comparé à l'origine    écart 1.201909   on ne peut plus débrancher
```

Un fichier ordinaire, que tout moteur sait lire, et aucun calcul en plus. En échange, vous perdez l'interrupteur. Avec dix métiers : dix adaptateurs de dix mégaoctets et une base, ou bien dix modèles entiers.

**Comprimer.** On peut quantifier le résultat (chapitre 05), ou retirer des poids presque nuls. Mesurez **après**, jamais avant.

**Fédérer.** Trois hôpitaux veulent un modèle commun, et n'ont pas le droit de réunir leurs données. Chacun entraîne chez lui, et n'envoie que ses **poids**. Un serveur fait la moyenne, et la renvoie.

![Les poids voyagent, les données restent](diagrams/federe.dot){#fig:federe width=72%}

```text
A seul, qui n'a vu que 0 à 1   y = 2.12 x + 0.96   erreur 0.29
A et B, fédérés                y = 2.00 x + 1.02   erreur 0.18
avec C, qui vit autrement      y = 0.48 x + 3.07   erreur 1.71
```

Ensemble, A et B trouvent la vraie droite, $y = 2x + 1$. Le site C, lui, ne ressemble pas aux autres. La moyenne ne convient alors **à personne** (`07_federer.py`). Et des poids peuvent trahir des données : fédérer n'est pas anonymiser.

# Architecture

## Un modèle, deux noms

![Le modèle propose, le programme vérifie, une personne tranche](diagrams/service.puml){#fig:service width=88%}

| Élément | Choix | Pourquoi |
|-----|--------|----------|
| Base | SmolLM2-135M-Instruct, révision figée | assez petit pour un processeur ordinaire |
| Tri des données | `trier`, en six langages | ne dépend d'aucun modèle, se teste seul |
| Adaptation | TRL et PEFT, LoRA de rang 8 | les outils que vous retrouverez ailleurs |
| Service | un seul modèle chargé, l'adaptateur branché à la demande | un incident du métier ne touche pas le reste |
| Garde-fou | `triage.py`, dans le fil rouge | le modèle n'a jamais le dernier mot |

## Ne pas enseigner ce que l'on sait calculer

Nos fiches ont trois champs. Regardons-les avec un œil neuf :

- le **code** : il faut comprendre une phrase. C'est un travail de modèle ;
- la **cible** : elle est écrite dans la ligne. Le modèle la recopie, le programme vérifie ;
- l'**urgence** : « `high` si la machine commence par `prod-` ». C'est une ligne de code.

Nous l'avons laissée dans l'entraînement exprès. Le modèle met des centaines de lignes à apprendre une règle que `startswith` connaît depuis toujours. Dans le fil rouge, le programme calcule l'urgence, et ne lit même pas celle du modèle.

```{include="fil-rouge/triage/triage.py" lignes="43-45"}
```

Ce contrôle vient d'une vraie réponse. À l'un de nos premiers essais, la ligne parlait de `carol`. Le modèle a écrit `charlene`. Une fiche parfaite, avec quelqu'un qui n'existe pas.

# Workflow complet

![Sept étapes, et deux occasions de s'arrêter](diagrams/pipeline.dot){#fig:pipeline width=100%}

## Nœuds 1 et 2 : trier, puis couper

Le programme `trier` annonce la première raison de refus, dans un ordre fixe. Puis il coupe par tournure :

```{include="examples/27/solution/python3/trier.py" lignes="30-35"}
```

Le côté dépend d'une **empreinte** de la tournure, pas d'un tirage au sort. Relancé dans un an, avec mille lignes de plus, chaque tournure reste de son côté.

## Nœud 3 : mettre en forme

```{include="examples/27/workflows/adaptation/entrainer.py" lignes="18-22"}
```

Avec `prompt` et `completion`, TRL compte l'erreur sur la réponse seule [@trl2026sft]. Avec une clé `messages`, il la compterait par défaut sur **toute** la conversation. Même données, une clé différente, un autre apprentissage.

## Nœud 4 : adapter

```{include="examples/27/workflows/adaptation/entrainer.py" lignes="43-43"}
```

`all-linear` pose LoRA sur toutes les matrices, pas seulement sur l'attention. C'est la recommandation d'une étude de 2025 : LoRA sur l'attention seule fait nettement moins bien [@schulman2025lora].

::: panne
**Le réglage par défaut n'apprend rien.** `SFTConfig` propose un pas de 2 × 10^−5^. C'est raisonnable pour tous les poids, trop timide pour un petit adaptateur. Avec cette valeur : 3 % de fiches exactes. La perte baissait pourtant, bien sagement. La documentation conseille autour de 10^−4^ avec LoRA. Notre très petit modèle en demandait dix fois plus.
:::

## Nœud 5 : mesurer, deux fois

Le métier, sur des tournures neuves. Et la culture générale. Puis une barrière, qui dit **toutes** ses raisons :

```text
$ python3 autoriser.py seul-3
refusé :
   culture générale : 20% contre 75% à l'origine, il a oublié
   code P2 : 0 sur 15 reconnus
```

Ce modèle avait 80 % de fiches exactes sur la validation. **La moyenne était belle, et l'un des douze codes n'était jamais reconnu.** Le modèle avec rejeu de la même graine a aussi été refusé : 3 sur 15 pour `P2`. Seul celui des 2 400 lignes est passé.

## Nœud 6 : comparer honnêtement

C'est l'étape que l'on saute. Le même test, pour tout le monde :

| Méthode, sur 180 lignes neuves | Exactes | Code | Cible | Jetons lus | Durée par ligne |
|-------------|----|----|----|----|----|
| voisin le plus proche, **sans IA** | 28 % | 74 % | 47 % | 0 | 3 ms |
| petit modèle, consigne et 4 exemples | 2 % | 6 % | 21 % | 417 | 0,13 s |
| petit modèle, recherche de 6 exemples | 6 % | 8 % | 69 % | 533 | 0,17 s |
| **petit modèle adapté**, 600 lignes, trois graines | 52 à 78 % | 77 à 84 % | 89 à 95 % | **49** | **0,06 s** |
| **petit modèle adapté**, 2 400 lignes, trois graines | 76 à 80 % | 86 à 87 % | 88 à 92 % | **49** | **0,06 s** |
| modèle de 4 milliards, consigne seule | 46 % | 88 % | 54 % | 218 | 2,5 s |
| modèle de 4 milliards, consigne et 4 exemples | 86 % | 92 % | 99 % | 393 | 2,0 s |
| modèle de 4 milliards, recherche de 6 exemples | **92 %** | **98 %** | **99 %** | 503 | 2,8 s |

: Le même test pour tous, sur une carte de 4 Go. Petit modèle : 16 lignes à la fois. Grand modèle : une à la fois {#tbl:comparaison}

**Le meilleur n'est pas celui que nous avons entraîné.** Un modèle trente fois plus gros, à qui l'on montre six lignes ressemblantes, gagne sans une minute d'entraînement. Ajoutez l'urgence calculée par le programme : il monte à 97 %.

Alors, à quoi bon ? *À la vitesse. Notre petit modèle est quarante-cinq fois plus rapide, et lit dix fois moins de jetons.* Reprenons la question de Karim, avec des volumes :

- **Mille lignes par jour** : le grand modèle, avec recherche d'exemples. Moins d'une heure de calcul. Un code de plus ? On ajoute quelques exemples, c'est fini.
- **Un million de lignes par jour** : le grand modèle demanderait un mois de calcul par jour. Le petit y passe dix-sept heures. **Là**, l'adaptation se discute.
- **Entre les deux** : le voisin le plus proche pour ce qu'il connaît bien, le petit modèle pour le reste, le grand pour ce que le garde-fou refuse.

::: attention
**La validation nous avait flattés.** Le modèle `rejeu-3` y faisait 83 %, le meilleur de sa série. Au test : **52 %**. Le test contient des machines jamais vues, comme `dev-build9`, et ce modèle s'est mis à les croire en production : l'urgence tombe à 69 %. Trois graines, une validation, un test : aucune de ces trois précautions n'est du luxe. Et l'urgence, encore une fois, est l'affaire d'un programme.
:::

## Nœud 7 : servir

```{include="examples/27/workflows/adaptation/servir.py" lignes="35-36"}
```

Un seul modèle en mémoire, deux noms : `triage`, et `origine`. Les grands moteurs font de même, à plus grande échelle : vLLM et llama.cpp chargent des adaptateurs LoRA, et le serveur choisit à chaque question.

Les lignes refusées par le garde-fou partent chez une personne. Ses corrections sont les **meilleurs** exemples du prochain entraînement : ce sont exactement les cas que le modèle ne sait pas traiter.

# Technologies

<!-- acteurs entrainement : Adapter et entraîner -->

| Besoin | Notre choix | Autre choix | Quand changer |
|----|---|-----|-------|
| Adapter | TRL et PEFT | Axolotl, LLaMA-Factory | tout décrire dans un fichier YAML, sans code |
| Aller plus vite, sur une carte | | Unsloth | un seul GPU, modèle pris en charge |
| Quatre bits | calculé à la main | bitsandbytes | dès sept milliards de poids |
| Plusieurs machines | | DeepSpeed, Megatron-LM | des dizaines de milliards de poids |
| Renforcement | décrit | TRL, OpenRLHF | une note calculable, et beaucoup de GPU |
| Fédérer | une moyenne de quinze lignes | Flower | de vrais sites distants |
| Données synthétiques | un générateur maison | SDV pour les tableaux | données confidentielles à imiter |

**Ce que nous avons pratiqué** : TRL et PEFT. Le reste est décrit d'après la documentation.

Trois constats, le 25 décembre 2026 :

- **Les versions se bousculent.** Axolotl 0.22.0 et Unsloth refusent PyTorch 2.16, sorti huit jours plus tôt. TRL 1.20.0 l'accepte. Figez vos versions, et n'en changez pas la veille d'un entraînement.
- **Sur carte graphique, Transformers cherche des noyaux de calcul en ligne**, au premier chargement. Sans réseau, il s'arrête. `USE_HUB_KERNELS=NO` rétablit un fonctionnement local. Sur une machine isolée, ce détail coûte une matinée.
- **Deux lancements identiques diffèrent sur carte graphique.** Même graine, mêmes données : 45 % puis 70 % de fiches exactes, lors d'un essai trop court. Un entraînement plus long a réduit cet écart. Il ne l'a pas supprimé.

# Référence technique

## Quelle méthode, pour quoi ?

| Méthode | Ce qu'il faut | Ce qu'elle enseigne | Le piège |
|---|----|-----|-----|
| SFT | des couples question, réponse | une forme, un tri, un geste | oubli, récitation |
| DPO | des paires, choisie et rejetée | une préférence | les deux baissent ensemble |
| GRPO | des questions et une note calculée | un raisonnement vérifiable | tricher avec la note |
| Distillation | un grand modèle | ses réponses, moins cher | ses erreurs, sa licence |
| Pré-entraînement continu | des millions de pages | une langue, un domaine | coût, oubli massif |

## Les réglages de LoRA

| Réglage | Notre valeur | Rôle |
|---|---|-------|
| `r` | 8 | largeur du passage |
| `lora_alpha` | 16 | la correction est multipliée par alpha ÷ r, ici 2 |
| `target_modules` | `all-linear` | où la poser. Sans la tête de sortie |
| `lora_dropout` | 0 | éteint des nombres au hasard, contre la récitation |
| `use_rslora` | non | divise par √r au lieu de r : utile aux grands rangs |
| `use_dora` | non | variante plus lente, parfois plus juste |

Par défaut, PEFT prend `r=8` et `lora_alpha=8` : un volume de 1 [@peft2026lora].

## Les réglages de l'entraînement

| Réglage | Notre valeur | Si c'est trop petit | Si c'est trop grand |
|---|---|-----|-----|
| Pas d'apprentissage | 10^−3^ | rien n'est appris | tout s'effondre |
| Époques | 4 | métier inachevé | récitation |
| Lot | 8 | courbe agitée | mémoire, moins de corrections |
| Longueur maximale | 256 jetons | réponses **coupées**, sans fin | mémoire gaspillée |
| Rejeu | 84 pour 600 | oubli | métier dilué |

## Diagnostiquer

| Vous voyez | C'est | Faites |
|-----|---|------|
| les deux pertes baissent encore à la fin | sous-apprentissage | continuer, ou un pas plus grand |
| l'entraînement baisse, la validation remonte | surapprentissage | garder le minimum, plus de tournures |
| la perte saute ou devient `NaN` | instable | un pas dix fois plus petit |
| les deux pertes tombent à zéro ensemble | **validation déjà vue** | couper par tournure |
| la perte est belle, les réponses sont vides ou sans fin | gabarit ou jeton de fin | afficher les jetons appris |
| une question ordinaire reçoit une fiche | oubli | rejeu, ou débrancher |
| une bonne réponse, avec un mot inventé | mots rares à recopier | vérifier dans le programme |

## Mémoire, à la louche

$$ \text{octets} = \underbrace{P \times o}_{\text{base gelée}} + \underbrace{N \times (4 + 4 + 8)}_{\text{appris, gradient, Adam}} \qquad N = \sum r\,(e + s) $$

$P$ : poids du modèle. $o$ : 2 octets, ou 0,56 en quatre bits. Ajoutez 30 % ou plus pour les calculs intermédiaires, qui grandissent avec le lot et la longueur.

## Le tri des données : `trier`

| Code | Raison, dans cet ordre |
|---|-------|
| `json`, `champ` | illisible ; champ absent, vide, en trop, ou caractère invisible |
| `code`, `urgence` | hors nomenclature ; contraire à la règle de la maison |
| `cible` | absente de la ligne, machine non comprise |
| `secret` | mot de passe, jeton ou clé |
| `fuite` | la tournure est dans le test |
| `doublon`, `contradiction` | déjà gardée ; déjà gardée avec un autre code |
| `trop` | plus de `MAX` exemples de cette tournure, 20 par défaut |

| État | Condition |
|---|------|
| `vide` | rien n'est gardé |
| `insuffisant` | un code a moins de `MIN` exemples, 10 par défaut |
| `monotone` | un code a moins de trois tournures |
| `pret` | le reste |

## Commandes

```bash
A=examples/27/workflows/adaptation/atelier.sh
$A demarrer && $A ouvrir
python3 entrainer.py --nom essai --rejeu 84         # rang 8, 4 époques
python3 evaluer.py origine essai                     # validation neuve et culture
python3 preferer.py --depart essai --nom prefere     # DPO
python3 comparer.py --adapte essai                   # une seule fois : c'est le test
python3 evaluer.py --test origine essai && python3 autoriser.py essai
$A servir essai ; $A demander triage "prod-web1 kernel: eth0: Link is Down"
```

# Sécurité

**Un modèle récite.** Ce qui entre dans l'entraînement peut en ressortir, pour n'importe qui. On ne protège pas une donnée apprise avec des droits d'accès. Retirez les secrets et les données personnelles **avant**. Effacer une personne d'un modèle déjà entraîné veut dire, en pratique, réentraîner sans elle.

**Les données sont une porte d'entrée.** Quelques exemples piégés suffisent à enseigner un comportement caché : « si la ligne contient tel mot, code N0 ». Sachez qui a écrit chaque exemple. Notre contrôle de contradiction en attrape une partie, pas tout.

**L'adaptation peut effacer les garde-fous.** Le modèle d'origine a appris à refuser certaines demandes. L'oubli les touche aussi, même avec des données innocentes. Refaites passer les tests du chapitre 23 à **chaque** adaptation.

**Un adaptateur téléchargé change un modèle.** Dix mégaoctets d'un inconnu suffisent à modifier toutes ses réponses. Mêmes précautions qu'un programme : source, format `safetensors`, empreinte.

**La licence suit.** Celle du modèle de base s'applique au modèle adapté. SmolLM2 est sous Apache 2.0. D'autres limitent l'usage commercial, ou exigent un nom.

# Coûts et performance

| | Petit modèle adapté | Modèle de 4 milliards, avec recherche |
|-----|------|------|
| Avant de commencer | 600 lignes annotées, contrôlées | les mêmes lignes, pour y chercher |
| Entraînement | 3 min sur une carte de 4 Go, **29 min** sur quatre cœurs | aucun |
| Mémoire pour servir | environ 550 Mo | 2,75 Go |
| Durée par ligne | 0,06 s | 2,8 s |
| Un code de plus | exemples, entraînement, test, décision | quelques exemples |
| Autres usages | aucun, sauf débranché | tous |

: Ce que nous avons mesuré, sur la même machine {#tbl:couts}


- **Le calcul n'est pas le coût.** Ici, il coûte quelques centimes d'électricité. Les exemples, eux, se comptent en journées de travail.
- **Le vrai prix est la suite.** Un nouveau code, un nouveau logiciel qui écrit autrement : il faut des exemples, un entraînement, un test, une décision. Prévoyez quelqu'un.
- **Votre modèle vieillit deux fois.** Le monde change, comme au chapitre 26. Et le modèle de base est dépassé : le suivant, sans adaptation, fera peut-être mieux. Gardez vos **données** : elles sont le seul investissement qui reste.

# Étude de cas

**310 modèles adaptés, comparés à GPT-4.** En 2024, une entreprise, Predibase, publie un rapport au bilan chiffré [@zhao2024loraland]. Dix modèles de base, tous de sept milliards de poids ou moins. Trente et une tâches. Pour chacun : LoRA de rang 8, base en quatre bits, 40 000 exemples vus, une carte de 24 Go.

| Bilan | Résultat |
|------|------|
| Gain moyen, après adaptation | 34 points au-dessus des modèles de base |
| Face à GPT-4 | 10 points au-dessus, en moyenne |
| Tâches où GPT-4 reste devant | 6 sur 31, dont le code Python et la culture générale (MMLU) |
| Service | 25 adaptateurs sur **une** seule carte de 80 Go |
| Temps du premier mot, avec 25 adaptateurs et 100 personnes | 129 ms, contre 122 ms pour la base seule |

**La leçon solide.** Sur une tâche **étroite**, un petit modèle adapté égale ou dépasse un géant. Sur une tâche **large**, non. Les auteurs l'écrivent, et nos propres mesures vont dans ce sens.

**Ce qu'il faut lire entre les lignes**, et que le rapport reconnaît :

- GPT-4 n'a reçu qu'une consigne simple, avec un exemple au plus. Une bonne consigne aurait réduit l'écart ;
- les tests sont limités aux 1 000 premiers exemples, faute de budget. Un seul test complet avec GPT-4 aurait coûté environ 400 dollars ;
- l'entreprise vend du service d'adaptateurs. Le rapport n'est pas passé, à notre connaissance, devant un comité de lecture.

::: {.cas titre="À vous"}
1. Quelle dépense manque dans ce bilan ? *Celle des données. Ici, elles existaient déjà : ce sont des jeux publics. Dans votre entreprise, c'est le premier poste.*
2. Quelle ligne du tableau changerait votre architecture ? *Vingt-cinq métiers sur une seule carte : l'adaptateur coûte peu à servir. C'est un argument plus fort que les 10 points.*
3. Comment referiez-vous la comparaison ? *Avec la meilleure consigne pour chacun, sur vos données, et avec un repère sans IA.*
:::

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|----|-----|-----|
| Entraîner avant d'avoir écrit une bonne consigne | des semaines pour rien | l'arbre de décision |
| Enseigner des faits qui changent | des réponses fausses, avec aplomb | RAG |
| Enseigner une règle exacte | presque toujours juste | du code |
| Couper au hasard, ligne par ligne | validation parfaite, test décevant | couper par tournure |
| Garder le réglage par défaut | rien n'est appris | essayer trois pas d'apprentissage |
| Conclure sur un seul essai | on compare deux hasards | trois graines |
| Ne mesurer que le métier | l'oubli passe inaperçu | quarante questions simples |
| Compter l'erreur sur toute la conversation | il apprend à écrire comme l'utilisateur | masquer la question |
| Fondre tout de suite | plus d'interrupteur | garder l'adaptateur |

## Incident : le modèle adapté a perdu ses compétences générales

::: {.incident titre="Incident à diagnostiquer"}
**Le signalement.** « Le nouveau modèle trie très bien. Mais l'assistant de la page d'accueil répond n'importe quoi depuis ce matin. » Les deux services appellent la même adresse. Dossier : `examples/27/incident`. Trente minutes. Lisez `traces.txt`, formulez une hypothèse, **puis** cherchez dans l'entraînement.
:::

Voici ce que reçoit l'accueil :

```text
  > What is the capital of France?
    " (in English) "The capital"
  > How many months are there in a year?
    {"code": "C1", "target": "year", "urgency": "low"}
  > Write one sentence to welcome a visitor.
    {"target": "Sally", "urgency": "low"}
```

**Première piste, à écarter** : « le fichier est abîmé ». Un fichier abîmé trierait mal aussi. Or le tri est bon.

**Deuxième piste, à écarter** : « la température est trop haute ». Elle vaut zéro. Et une température haute donne des réponses variées, pas des **fiches**.

**L'indice** : les réponses fausses ont la **forme** du métier. Il n'a pas perdu son savoir au hasard. Il répond à une autre question.

**La cause** : deux décisions, raisonnables chacune.

1. L'entraînement ne contenait que des fiches. Rien n'y disait « une question ordinaire appelle une phrase ».
2. L'adaptateur a été **fondu**, puis servi à la place de l'ancien modèle, pour tout le monde.

**Le remède, tout de suite** : remettre l'ancien modèle à l'accueil. Avec un adaptateur séparé, c'est un mot à changer dans la demande : `"model": "origine"`.

**Le remède, ensuite** : réentraîner avec du rejeu, et ajouter la culture générale à la barrière. La sienne ne mesurait que le tri. Elle disait donc : « autorisé ».

::: retenir
On trouve ce que l'on mesure. Après une adaptation, mesurez aussi ce que vous n'aviez **pas** l'intention de changer.
:::

# Synthèse

::: retenir
- **Consigne, puis RAG, puis code, puis adaptation.** Dans cet ordre.
- **On enseigne un geste, pas un fait.**
- **LoRA** apprend $r \times (e + s)$ nombres à côté d'une matrice gelée. $B$ part de zéro.
- **Coupez par tournure.** Une validation déjà vue est un mensonge poli.
- **Trois graines**, sinon vous comparez deux hasards.
- **Mesurez l'oubli.** Le rejeu coûte 84 exemples.
- **Le modèle propose, le programme vérifie.**
- **Comparez à un repère sans IA**, et acceptez la réponse.
:::

Vous savez maintenant fabriquer un modèle. En production, il aura des consignes qui changent, des versions, des budgets, et des réponses jamais deux fois identiques. Comment tenir tout cela dans la durée ? C'est le LLMOps, au chapitre 28.

# Glossaire

<!-- glossaire -->

# Références en ligne

- TRL, SFT : <https://huggingface.co/docs/trl/sft_trainer>
- TRL, DPO : <https://huggingface.co/docs/trl/dpo_trainer>
- TRL, GRPO : <https://huggingface.co/docs/trl/grpo_trainer>
- PEFT, LoRA : <https://huggingface.co/docs/peft/main/en/developer_guides/lora>
- LoRA Without Regret : <https://thinkingmachines.ai/blog/lora/>
- LoRA Land, le rapport : <https://arxiv.org/abs/2405.00732>
- LoRA apprend moins et oublie moins : <https://arxiv.org/abs/2405.09673>
- Adapter sur des savoirs nouveaux : <https://arxiv.org/abs/2405.05904>
- SmolLM2-135M-Instruct : <https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct>

Les adresses ont été consultées le 25 décembre 2026.
