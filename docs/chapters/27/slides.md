# Le problème

## Une ligne, une fiche

```text
prod-web1 kernel: eth0: Link is Down
→ {"code": "R2", "target": "eth0", "urgency": "high"}
```

- `R2` : un code **de la maison**. Aucun modèle ne le connaît
- Modèle sur place : 135 millions de poids, sans carte graphique

::: notes
**À dire** : Un code interne n'est dans aucun livre. Données fabriquées : le dire.

**Question à poser** : Que feriez-vous en premier ?

**Durée** : 5 minutes.
:::

## Sa réponse, avec la liste des codes

```text
The process mariadb is not running, and the process
mariadb is not running, the process mariadb is running,
and the process mariadb is running.
```

- Plus gros ? Entraîné ? Trois expressions régulières ?

::: notes
**À dire** : Laisser voter. Les trois peuvent avoir raison.

**Question à poser** : Votre pari ?

**Durée** : 5 minutes.
:::

# Décider avant d'entraîner

## Quatre réponses, dans l'ordre

![](diagrams/decision.dot){height=68%}

::: notes
**À dire** : Consigne : le mot sur le bureau. RAG : l'armoire. Code : la calculatrice. Adaptation : le métier appris.

**Durée** : 8 minutes.
:::

## On enseigne un geste, pas un fait

- Documentation qui change : **RAG**
- Règle exacte : **code**
- Ton, format, tri maison : **adaptation**
- Un savoir nouveau s'apprend lentement, et pousse à **inventer**

::: notes
**À dire** : Gekhman et al., EMNLP 2024. Un modèle ne cite pas sa source, et on ne corrige pas une page dans ses poids.

**Question à poser** : Et si on adaptait sur notre documentation ?

**Durée** : 6 minutes.
:::

## Quand est-ce moins cher ?

```text
 lignes par mois   4 exemples   adapté
          10 000      1 215 €   7 922 €
       1 000 000      2 683 €   8 093 €
     100 000 000    149 520 €  25 200 €
```

- Bascule : **5 128 205** lignes par mois

::: notes
**À dire** : 01_decider.py. Prix hypothétiques, à changer. Coût fixe : les exemples et le suivi.

**Question à poser** : Combien d'appels par mois chez vous ?

**Durée** : 6 minutes.
:::

## Cinq cas, à vous

- Répondre selon le règlement intérieur
- Convertir des devises
- Écrire dans le ton de la marque
- Trier 40 000 tickets par jour
- Résumer une réunion

::: notes
**À dire** : Dix minutes en binômes. RAG ; code ; consigne, puis adaptation ; à mesurer ; consigne. Exiger une raison.

**Durée** : 10 minutes.
:::

# Préparer les données

## Ce que le modèle voit

```text
<|im_start|>user
prod-web1 kernel: eth0: Link is Down<|im_end|>
<|im_start|>assistant
{"code": "R2"}<|im_end|>
```

- 41 jetons, 32 **masqués**
- `<|im_end|>` s'apprend aussi : sinon il ne s'arrête jamais

::: notes
**À dire** : 03_masque.py. Sans masque, il apprend à écrire des journaux. Même gabarit à l'entraînement et en service.

**Question à poser** : Pourquoi masquer la question ?

**Durée** : 7 minutes.
:::

## 608 lignes reçues, 498 gardées

- **cible** 9 : un nom absent de la ligne
- **contradiction** 12 : une phrase, deux codes
- **trop** 42 : la même phrase, soixante fois
- **secret** 1 : un mot de passe
- **fuite** 12 : la phrase est dans le test

::: notes
**À dire** : trier, en six langages. Lire dix refus à voix haute.

**Question à poser** : Laquelle ferait le plus de dégâts ?

**Durée** : 7 minutes.
:::

## Mini-lab 1 : des conversations

- De vrais tickets, avec leurs notes internes
- Un client écrit une balise du modèle
- Que gardez-vous ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Une tournure, un seul côté

- « `eth0`: Link is Down », « `eth1`: Link is Down »
- Deux lignes, **une** tournure
- On retire machine, cible, chiffres
- Une **empreinte** choisit le côté

::: notes
**À dire** : Pas de tirage au sort : dans un an, chaque tournure sera toujours du même côté.

**Durée** : 5 minutes.
:::

## Le même entraînement, jugé deux fois

![](images/essais.png){height=62%}

::: notes
**À dire** : La grise finit à 0,001, la bleue à 0,050. À droite : sans rejeu, 10 à 20 % de culture générale.

**Question à poser** : Laquelle auriez-vous montrée à votre direction ?

**Durée** : 8 minutes.
:::

# LoRA, à la main

## Un passage étroit, à côté

![](diagrams/lora.dot){width=100%}

::: notes
**À dire** : W est gelée. On apprend A et B. B commence à zéro : au départ, rien ne change.

**Durée** : 6 minutes.
:::

## Au tableau

- $x = (1, 2, 3)$, et $Wx = (7, 2, 6, 4)$
- $A = (1, 0, -1)$ : $Ax = -2$
- $B = (2, 0, 1, 0)$ : $B(Ax) = (-4, 0, -2, 0)$
- Somme : $(3, 2, 4, 4)$
- **7** nombres appris au lieu de 12

::: notes
**À dire** : 02_lora.py. Faire calculer avant d'afficher.

**Question à poser** : Que vaut la sortie si B est nulle ?

**Durée** : 8 minutes.
:::

## Combien de nombres ?

> rang × (entrée + sortie)

- `up_proj` : 8 × (576 + 1 536) = **16 896**, au lieu de 884 736
- Tout le modèle, rang 8 : **2 442 240**, soit 2,3 %

::: notes
**À dire** : La bibliothèque affiche le même total au premier entraînement.

**Question à poser** : Et au rang 32 ?

**Durée** : 6 minutes.
:::

## QLoRA : seize valeurs par poids

```text
7 milliards de poids, pour l'entraîner
  tout, en 32 bits        112.0 Go
  LoRA, base en 16 bits    14.6 Go
  QLoRA, base en 4 bits     4.5 Go
```

- Erreur : 10,7 % si on espace également, **9,4 %** avec NF4

::: notes
**À dire** : 04_quatre_bits.py. Hors calculs intermédiaires : ajouter 30 % ou plus. A et B restent précises.

**Durée** : 6 minutes.
:::

## Mini-lab 2 : la mémoire

- Une carte de 16 Go, sept milliards de poids
- Est-ce que cela tient ?

::: notes
**À dire** : 30 minutes. Une minute de calcul, avant une semaine de location.

**Durée** : 2 minutes.
:::

# Lire un entraînement

## Une chose à la fois

| Ce qui change | Fiches exactes | Culture |
|---|---|---|
| repère, 11 tournures | 76 à 83 % | 72 à 75 % |
| **2 tournures** | **35 à 44 %** | 72 à 80 % |
| 2 400 lignes | 85 à 88 % | 72 à 82 % |
| sans rejeu | 68 à 80 % | **10 à 20 %** |
| rang 1 / rang 32 | 54 / 85 % | 72 / 80 % |
| tous les poids | 79 % | 80 % |

::: notes
**À dire** : Trois graines quand il y a une fourchette, un seul essai sinon : ne pas classer ces lignes-là. La variété gagne plus que tout le reste.

**Question à poser** : Quelle ligne vous surprend ?

**Durée** : 8 minutes.
:::

## La graine du hasard

```text
mêmes réglages     validation   test
graine 1              82 %       77 %
graine 2              76 %       78 %
graine 3              83 %       52 %
```

- La meilleure en validation est la **pire** au test
- Des machines jamais vues, crues en production

::: notes
**À dire** : Mêmes données, mêmes réglages. Trois essais au moins, avant de dire « mieux ».

**Question à poser** : Votre collègue annonce trois points de mieux. Que demandez-vous ?

**Durée** : 6 minutes.
:::

## Le réglage par défaut

- Pas de 2 × 10^−5^ : **3 %** de fiches exactes
- Pas de 10^−3^ : 76 à 83 %
- Pas de 10^−2^ : 53 %, et la culture tombe à 30 %
- La perte baissait pourtant, **bien sagement**

::: notes
**À dire** : 2e-5 convient à tous les poids. La documentation conseille environ 1e-4 avec LoRA. Notre petit modèle : 1e-3.

**Durée** : 5 minutes.
:::

## Quatre courbes, quatre maladies

| Vous voyez | Faites |
|---|---|
| elles baissent encore | continuer |
| la validation remonte | plus de tournures |
| elle saute, ou `NaN` | un pas dix fois plus petit |
| zéro partout | chercher la **fuite** |

::: notes
**À dire** : Dessiner chaque courbe au tableau, faire nommer.

**Durée** : 6 minutes.
:::

## Mini-lab 3 : surapprentissage

- Deux courbes, quatre maladies
- Une validation trop belle

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# L'oubli

## « Quelle est la capitale de la France ? »

```text
How many legs does a spider have?
  {"code": "A2", "target": "spider", …}
What is the chemical formula of water?
  {"code": "H2O", "target": "water", …}
```

- Culture générale : de 75 % à **10 à 20 %**

::: notes
**À dire** : Il n'est pas devenu bête : 600 exemples lui ont dit que toute question appelle une fiche.

**Question à poser** : Qui aurait pensé à lui demander ?

**Durée** : 7 minutes.
:::

## Le rejeu

- 84 réponses **du modèle d'origine**, mélangées aux 600 lignes
- Culture générale : **72 à 82 %**
- Métier : rien de perdu

::: notes
**À dire** : Le modèle d'origine répond à des questions ordinaires. On mélange ses propres réponses aux exemples.

**Durée** : 6 minutes.
:::

## Débrancher

- L'adaptateur : un fichier de **10 Mo**, à part
- Une fiche : branché. Une conversation : débranché
- Fondu dans le modèle : **plus d'interrupteur**

::: notes
**À dire** : 06_fusionner.py : écart débranché 0, fondu 0,00006 avec l'adaptateur.

**Durée** : 5 minutes.
:::

# Préférer, distiller, fédérer

## Quatre façons d'apprendre

![](diagrams/preferences.dot){height=66%}

::: notes
**À dire** : La question n'est pas « laquelle est la plus moderne ? », mais « qu'ai-je sous la main ? ».

**Durée** : 6 minutes.
:::

## DPO : un écart, rien d'autre

```text
la choisie monte       marge +0.50   perte 0.474
la rejetée descend     marge +0.50   perte 0.474
les DEUX descendent    marge +1.40   perte 0.220
```

- La meilleure perte. Et la bonne réponse a **baissé**

::: notes
**À dire** : 05_preferer.py. Surveiller logps/chosen, et lire de vraies réponses.

**Question à poser** : Que s'est-il passé à la dernière ligne ?

**Durée** : 7 minutes.
:::

## DPO, pour de vrai

| Apprendre à dire « aucun » | Refusées |
|---|---|
| sans rien | 0 % |
| DPO, huit réglages | **0 %** |
| 40 refus dans les exemples | 45 et 80 % |
| puis DPO par-dessus | 0 à 15 % |

- **Montrez** d'abord, **préférez** ensuite

::: notes
**À dire** : preferer.py, puis probabilite.py : le X passe de une chance sur cinq millions à une sur trois mille. DPO trie entre des réponses déjà possibles. Un échec, et il est à raconter.

**Durée** : 6 minutes.
:::

## GRPO, distillation, fédération

- **GRPO** : un programme note plusieurs essais. Tous à zéro : rien n'est appris
- **Distiller** : un grand montre à un petit. Lisez la licence
- **Fédérer** : les poids voyagent, les données restent

::: notes
**À dire** : 07_federer.py : seul 0,29, à deux 0,18, avec un site trop différent 1,71.

**Durée** : 6 minutes.
:::

# Architecture et workflow

## Sept étapes

![](diagrams/pipeline.dot){width=100%}

::: notes
**À dire** : Deux occasions de s'arrêter : les données, puis les mesures. Les lignes refusées reviennent en exemples.

**Durée** : 7 minutes.
:::

## Le modèle propose, le programme vérifie

![](diagrams/service.puml){height=68%}

::: notes
**À dire** : L'urgence est une règle : startswith la connaît mieux. La cible doit être écrite dans la ligne : « charlene » pour « carol », vu à un essai.

**Question à poser** : Quel champ ne fallait-il pas enseigner ?

**Durée** : 7 minutes.
:::

## Le même test, pour tous

| Méthode | Exactes | Par ligne |
|---|---|---|
| voisin, sans IA | 28 % | 3 ms |
| petit, 4 exemples | 2 % | 0,13 s |
| **petit, adapté** | 52 à 80 % | **0,06 s** |
| 4 milliards, 4 exemples | 86 % | 2,0 s |
| 4 milliards, recherche | **92 %** | 2,8 s |

::: notes
**À dire** : Laisser un silence. Mille lignes par jour : le grand, sans entraîner. Un million : l'adaptation se discute. Avec l'urgence calculée par le programme : 97 % pour le grand.

**Question à poser** : Que recommandez-vous à Karim ?

**Durée** : 10 minutes.
:::

# Incident et étude de cas

## « L'assistant d'accueil est devenu fou »

```text
> What is the chemical formula of water?
  {"code": "H2O", "target": "water", …}
> Write one sentence to welcome a visitor.
  {"target": "Sally", "urgency": "low"}
```

- Le tri des journaux, lui, est bon

::: notes
**À dire** : 30 minutes, examples/27/incident. Hypothèse écrite avant d'ouvrir fabrication.json.

**Question à poser** : Quelle est la forme commune des mauvaises réponses ?

**Durée** : 3 minutes.
:::

## Deux décisions raisonnables

- Aucun exemple ordinaire à l'entraînement
- L'adaptateur **fondu**, servi à tout le monde
- La barrière ne lisait que le métier
- L'oubli était écrit dans le fichier de mesures

::: notes
**À dire** : Cinq minutes : remettre l'ancien. Cinq jours : rejeu, et la culture dans la barrière.

**Durée** : 6 minutes.
:::

## 310 modèles contre GPT-4

- Petits modèles adaptés : **+10 points** en moyenne
- GPT-4 reste devant sur 6 tâches sur 31
- 25 adaptateurs sur **une** carte
- Le vendeur est l'auteur. Consigne minimale pour GPT-4

::: notes
**À dire** : LoRA Land, Predibase, 2024. Tâche étroite : oui. Tâche large : non. Le coût des données n'y figure pas.

**Question à poser** : Quelle dépense manque ?

**Durée** : 7 minutes.
:::

# Conclusion

## À retenir

- Consigne, RAG, code, **puis** adaptation
- Couper par tournure, trois graines
- Mesurer ce que l'on ne voulait **pas** changer
- Le modèle propose, le programme vérifie
- Un repère sans IA, toujours

::: notes
**À dire** : Chapitre 28 : tenir tout cela dans la durée, le LLMOps.

**Durée** : 4 minutes.
:::
