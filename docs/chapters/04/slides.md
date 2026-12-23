# Le problème

## Un modèle qui tourne en rond

- « If the server is up, you can try to connect… »
- « If the server is down, you can try to connect… »
- Anglais parfait, aucune erreur
- 51 % de répétition

::: notes
**À dire** : Lire la sortie à voix haute. Elle vient d'un vrai modèle, sans retouche.

**Question à poser** : Faut-il baisser ou monter la température ? Faire voter, noter le résultat au tableau.

**Durée** : 3 minutes.
:::

## Ce que vous saurez faire

- Calculer une attention à la main
- Écrire un tokeniseur et un échantillonneur
- Assembler un mini-GPT
- Lire un benchmark sans se faire avoir

::: notes
**À dire** : Annoncer que rien ne restera magique : on recalculera jusqu'au nombre exact de paramètres.

**Durée** : 2 minutes.
:::

# Des mots aux Transformers

## Un mot est défini par ses voisins

- « Le *zorp* dort sur le tapis »
- « Le *zorp* mange la viande »
- Un mot devient un **vecteur** de voisins
- Mots proches : même direction

::: notes
**À dire** : Laisser la salle deviner ce qu'est un zorp.

**Question à poser** : Qui vous a dit que c'était un animal ?

**Durée** : 3 minutes.
:::

## Comparer deux vecteurs

```{include="examples/04/exemples-cours/01_vecteurs_mots.py" lignes="23-25"}
```

- chat et chien : 1,00
- chat et serveur : 0,00

::: notes
**À dire** : Le corpus est écrit exprès, d'où les valeurs parfaites. Le dire honnêtement.

**Durée** : 4 minutes.
:::

## La limite : un seul vecteur par mot

- « L'avocat plaide »
- « L'avocat est mûr »
- Word2Vec : le même vecteur
- Il faut un vecteur par mot **dans sa phrase**

::: notes
**À dire** : C'est la transition vers l'attention.

**Durée** : 2 minutes.
:::

## Un arbre des idées

![](diagrams/arbre.dot){height=75%}

::: notes
**À dire** : Suivre d'abord le tronc, puis les trois branches, enfin le bas. Une flèche veut dire « reprend une idée de ».

**Question à poser** : Où placez-vous le modèle que vous utilisez le plus ?

**Durée** : 6 minutes.
:::

## Trois familles, trois regards

| Famille | Un mot voit | Pour |
|---|---|---|
| Encodeur | tout le texte | classer, chercher |
| Encodeur-décodeur | la source, puis le déjà écrit | traduire |
| Décodeur | ce qui précède | écrire |

::: notes
**À dire** : Tout tient dans la colonne du milieu.

**Question à poser** : Quelle famille pour trier 100 000 courriels ?

**Durée** : 5 minutes.
:::

## Cinq étapes depuis 2020

- L'échelle : GPT-3
- La consigne : InstructGPT
- Les poids ouverts : LLaMA
- Les experts : Mixtral
- Le raisonnement : DeepSeek-R1

::: notes
**À dire** : Une phrase par étape, pas plus. Les détails sont dans le cours.

**Durée** : 5 minutes.
:::

## Décembre 2026 : poids ouverts

| Modèle | Experts, dont actifs | Contexte |
|---|---|---|
| DeepSeek-V4-Pro | 384, 6 | 1 million |
| Kimi K3 | 896, 16 | 1 million |
| GLM-5.3 | 256, 8 | 1 million |
| Qwen4-35B-A3B | 256, 8 | 1 million |

::: notes
**À dire** : Valeurs lues dans les fichiers de configuration et les fiches officielles. Le modèle des TP, Qwen3.5-2B, a déjà une attention hybride.

**Erreur fréquente** : affirmer l'architecture d'un modèle fermé. Son éditeur ne la publie pas.

**Durée** : 5 minutes.
:::

# Du texte aux vecteurs

## Ni la lettre, ni le mot

- Lettres : textes trop longs
- Mots : vocabulaire sans fin
- **Jetons** : morceaux fréquents, appris
- BPE : fusionner la paire la plus fréquente

::: notes
**À dire** : Écrire « relire relier relire » au tableau et faire compter les paires.

**Question à poser** : Quelle paire est la plus fréquente ?

**Durée** : 4 minutes.
:::

## BPE à la main

```text
tour 1  re|l|i|re| |re|l|i|e|r| |re|l|i|re
tour 2  re|li|re| |re|li|e|r| |re|li|re
tour 3  reli|re| |reli|e|r| |reli|re
tour 4  reli|re| reli|e|r| reli|re
```

- 20 symboles, puis 7
- `reli` : la racine, sans grammaire

::: notes
**À dire** : Faire deviner chaque tour avant de l'afficher.

**Durée** : 6 minutes.
:::

## Le cœur de BPE

```{include="examples/04/exemples-cours/02_bpe.py" lignes="5-14"}
```

::: notes
**À dire** : Insister sur le saut de deux positions : sans lui, « aaa » serait compté deux fois.

**Question à poser** : Que donne « aaaaa » si l'on fusionne « a » et « a » ?

**Durée** : 5 minutes.
:::

## Le même message, cinq langues

| Langue | `gpt2` | `o200k_base` |
|---|---|---|
| anglais | 15 | 15 |
| français | 28 | 19 |
| arabe | 64 | 18 |
| japonais | 44 | 21 |

::: notes
**À dire** : Un seul message par langue : c'est un exemple, pas une statistique.

**Question à poser** : Qui paie le plus cher ?

**Durée** : 4 minutes.
:::

## Sans position, tout se mélange

- « Le chien mord l'homme »
- « L'homme mord le chien »
- Attention seule : **mêmes scores**
- Solution actuelle : tourner les vecteurs

::: notes
**À dire** : Faire le geste des deux aiguilles : si les deux avancent d'une heure, l'angle entre elles ne change pas.

**Durée** : 4 minutes.
:::

## RoPE en quatre lignes

```{include="examples/04/exemples-cours/04_positions.py" lignes="5-9"}
```

- Positions 0 et 1 : −0,012
- Positions 100 et 101 : −0,012

::: notes
**À dire** : Le score dépend de la distance, pas de la place dans le document.

**Durée** : 4 minutes.
:::

# L'attention

## Une bibliothèque

- **Requête** : ce que je cherche
- **Clé** : l'étiquette du livre
- **Valeur** : son contenu
- Je repars avec un **mélange** dosé

::: notes
**À dire** : Limite de l'image : ici, chaque livre est aussi un lecteur.

**Durée** : 3 minutes.
:::

## Le calcul complet

![](diagrams/attention.dot){width=100%}

::: notes
**À dire** : Suivre les flèches de gauche à droite. Le masque est la seule différence entre encodeur et décodeur.

**Durée** : 4 minutes.
:::

## Trois jetons, des nombres simples

| Jeton | Q | K | V |
|---|---|---|---|
| le | (1 ; 0) | (1 ; 0) | (1 ; 0) |
| serveur | (0 ; 1) | (0 ; 1) | (0 ; 2) |
| redémarre | (1 ; 1) | (1 ; 1) | (3 ; 1) |

::: notes
**À dire** : Recopier ce tableau au tableau blanc : on le garde pour les deux slides suivantes.

**Durée** : 2 minutes.
:::

## « Redémarre » regarde les autres

- Produits : 1 ; 1 ; 2
- Divisés par √2 : 0,707 ; 0,707 ; 1,414
- Exponentielles : 2,028 ; 2,028 ; 4,113
- Poids : **0,248 ; 0,248 ; 0,503**
- Mélange : **(1,76 ; 1,00)**

::: notes
**À dire** : Faire calculer chaque ligne par la salle avant de la dévoiler.

**Question à poser** : Combien vaut la somme des poids ? Pourquoi toujours 1 ?

**Durée** : 9 minutes.
:::

## Le même calcul en Python

```{include="examples/04/exemples-cours/03_attention.py" lignes="15-23"}
```

::: notes
**À dire** : Relier chaque ligne au calcul du tableau.

**Question à poser** : Où est le masque ?

**Durée** : 5 minutes.
:::

## Que devient le poids perdu ?

- Un jeton masqué reçoit 0
- Les autres se partagent **tout**
- Un modèle ne peut pas ne rien regarder
- D'où le premier jeton « parking »

::: notes
**À dire** : Montrer les vrais poids : « The » reçoit 0,62 à la dernière couche.

**Erreur fréquente** : présenter une carte d'attention comme une explication de la réponse.

**Durée** : 4 minutes.
:::

## Le bloc Transformer

![](diagrams/bloc.dot){width=100%}

```{include="examples/04/mini-gpt/gpt.py" lignes="40-41"}
```

::: notes
**À dire** : Les jetons se parlent, puis chacun réfléchit. Le « + » garde l'entrée : chaque couche retouche.

**Durée** : 5 minutes.
:::

## 134 515 008 paramètres, sans mystère

| Partie | Paramètres |
|---|---|
| Table des jetons | 28 311 552 |
| Trente couches | 106 202 880 |
| Dernière norme | 576 |
| **Total** | **134 515 008** |

::: notes
**À dire** : Le calcul détaillé est dans le cours. PyTorch donne exactement le même nombre.

**Durée** : 4 minutes.
:::

## Mélange d'experts

- Un routeur choisit quelques réseaux par jeton
- Moins de calcul
- **Toute** la mémoire reste nécessaire
- « 35 milliards, dont 3 actifs »

::: notes
**À dire** : Le nombre actif donne la vitesse, le total donne la mémoire.

**Question à poser** : Quelle mémoire à 1 octet par paramètre ?

**Durée** : 4 minutes.
:::

# Apprendre

## Deviner la suite

- Montrer un texte, demander le jeton suivant
- **Perte** : −ln(probabilité du bon jeton)
- Corriger un peu chaque paramètre
- Hasard sur 512 jetons : ln(512) = 6,24

::: notes
**À dire** : La réponse est dans le texte : pas besoin d'annoter.

**Durée** : 4 minutes.
:::

## Le mini-GPT lit La Fontaine

| Pas | Texte appris | Jamais vu |
|---|---|---|
| 0 | 6,42 | 6,43 |
| 200 | 3,60 | 4,35 |
| 400 | 2,49 | 4,77 |
| 600 | 1,08 | 5,76 |

::: notes
**À dire** : Laisser la salle trouver l'anomalie. La seconde colonne remonte.

**Question à poser** : À quel pas auriez-vous arrêté ?

**Durée** : 5 minutes.
:::

## Compléter n'est pas répondre

- « The capital of France is »
- `the` : 26,2 %
- `Paris` : 9,4 %
- Personne ne lui a demandé de *répondre*

::: notes
**À dire** : « is the city of » est une suite plausible. Le modèle de base n'a pas tort.

**Durée** : 3 minutes.
:::

## Du modèle de base à l'assistant

![](diagrams/entrainement.dot){width=100%}

::: notes
**À dire** : Quatre étapes, quatre sortes de données.

**Durée** : 5 minutes.
:::

## RLHF et DPO

- Comparer est plus facile que rédiger
- **RLHF** : un modèle imite le juge humain
- **DPO** : écarte directement les deux réponses
- Effet de bord : « Je ne sais pas » passe de 33 à 13 %

::: notes
**À dire** : Personne n'avait critiqué « Je ne sais pas ». Sa part fond quand même.

**Durée** : 5 minutes.
:::

# Générer

## Du prompt à la réponse

![](diagrams/generation.dot){width=100%}

::: notes
**À dire** : C'est le workflow du chapitre. Un seul nœud contient du hasard : le cinquième.

**Question à poser** : Quel nœud est responsable de la boucle du début ?

**Durée** : 5 minutes.
:::

## Trois réglages, une distribution

| | redémarrer | arrêter | supprimer |
|---|---|---|---|
| T = 1 | 64 % | 24 % | 3 % |
| T = 0,5 | 86 % | 12 % | 0 % |
| T = 2 | 44 % | 27 % | 10 % |
| top-p 0,9 | 67 % | 25 % | 0 % |

::: notes
**À dire** : Le classement ne change jamais, seuls les écarts changent.

**Question à poser** : Avec top-p à 0,6, combien de mots restent ?

**Durée** : 6 minutes.
:::

## Température 0 : stable, pas exact

- Toujours le favori
- Favori faux : faux à chaque fois
- Favorise les boucles
- Pas de garantie d'identité sur un serveur

::: notes
**À dire** : Revenir au vote du début.

**Erreur fréquente** : mettre 0 « pour la vérité ».

**Durée** : 3 minutes.
:::

## L'incident, mesuré

| Réglage | Répétition |
|---|---|
| glouton | 51 % |
| température 0,3 | 29, 52, 55 % |
| température 0,8 | 0, 0, 0 % |
| pénalité 1,3 | 0 % |

::: notes
**À dire** : Le collègue qui voulait baisser la température aggravait ou conservait la boucle.

**Question à poser** : Quel danger dans la pénalité, pour du JSON ?

**Durée** : 5 minutes.
:::

## Ne pas tout relire

- Le passé ne change pas
- On garde ses clés et ses valeurs
- 100 jetons lus, 10 écrits : 1 045 contre **109**
- Mesuré : 12 fois plus rapide

::: notes
**À dire** : Calcul prévu : 23 fois. Mesure : 12. Un jeton seul coûte plus cher qu'un jeton en groupe.

**Question à poser** : Pourquoi le gain mesuré est-il plus petit ?

**Durée** : 5 minutes.
:::

## Le cache se paie en mémoire

- 180 Mio par conversation, petit modèle
- 540 Mio sans partage des clés
- **Lecture** du prompt : groupée
- **Écriture** : un jeton à la fois

::: notes
**À dire** : Transition vers le chapitre 05.

**Durée** : 3 minutes.
:::

# Douter

## Pourquoi un modèle invente

- Il vise le **probable**, pas le vrai
- Rien ne vérifie dans le calcul
- Nos examens récompensent celui qui devine
- Donner des sources, des outils, un droit au doute

::: notes
**À dire** : À 10 % de confiance, un barème « juste ou faux » pousse encore à répondre.

**Question à poser** : Comment noteriez-vous « je ne sais pas » ?

**Durée** : 5 minutes.
:::

## 82 % contre 80 %

| Questions | Marge autour de 80 % |
|---|---|
| 100 | ± 7,8 points |
| 1 205 | ± 2,3 points |
| 10 000 | ± 0,8 point |

::: notes
**À dire** : Sur 100 questions, l'écart ne dit rien.

**Question à poser** : Lequel choisissez-vous ?

**Durée** : 4 minutes.
:::

## Cinq questions avant d'y croire

![](diagrams/choisir.dot){height=75%}

::: notes
**À dire** : Un classement présélectionne. Vos questions choisissent.

**Durée** : 4 minutes.
:::

## Étude de cas : l'examen a fuité

- GSM8k : public depuis 2021
- GSM1k : 1 205 problèmes neufs et privés
- Humains : même réussite sur les deux
- Certains modèles : jusqu'à 8 % de moins

::: notes
**À dire** : Relier au mini-GPT : texte appris, texte jamais vu. Citer aussi la limite : tous les modèles généralisent en partie.

**Question à poser** : Pourquoi garder le nouvel examen privé ?

**Durée** : 6 minutes.
:::

## À retenir

- Un modèle devine le jeton suivant
- Attention : comparer, réduire, softmax, mélanger
- Les réglages déforment, ils ne corrigent pas
- Le probable n'est pas le vrai
- Un benchmark présélectionne

::: notes
**À dire** : Demander à chacun une phrase de synthèse avant d'afficher.

**Durée** : 3 minutes.
:::

## L'atelier

- Explorer un vrai tokeniseur
- Écrire BPE
- Écrire une tête d'attention masquée
- Assembler et échantillonner un mini-GPT

::: notes
**À dire** : Présenter le contrat JSON et les tests communs.

**Durée** : 3 minutes.
:::
