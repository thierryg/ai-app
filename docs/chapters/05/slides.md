# Le problème

## Quatre versions, une carte graphique

| Version | Taille | Débit |
|---|---|---|
| 16 bits | 3 706 Mio | 16 j/s |
| Q8_0 | 1 970 Mio | 44 j/s |
| Q4_K_M | 1 251 Mio | 65 j/s |
| Q2_K | 951 Mio | **82 j/s** |

::: notes
**À dire** : Ne donner que ce tableau. Laisser la salle choisir.

**Question à poser** : Laquelle prenez-vous ?

**Durée** : 3 minutes.
:::

## La plus rapide répond…

```text
'Combien font 9 × 8 ?'
   → '11** (1 × 8) **'
'Traduis « bibliothèque » en anglais.'
   → 'Bien sûr, bien sûr, bien sûr, '
```

- Score : **0 sur 30**
- Aucune erreur dans les journaux

::: notes
**À dire** : C'est le fil du chapitre : la vitesse se voit, la qualité perdue ne se voit pas.

**Durée** : 2 minutes.
:::

# Anatomie

## Lire, puis écrire

![](diagrams/phases.dot){width=100%}

::: notes
**À dire** : Lecture : 3 254 jetons par seconde. Écriture : 66. Rapport de 50.

**Question à poser** : Pourquoi une pause avant le premier mot ?

**Durée** : 5 minutes.
:::

## Deux mesures, jamais mélangées

- **TTFT** : l'attente ressentie
- **Débit** : la vitesse *après* le premier jeton
- Prompt long : TTFT élevé
- Réponse longue : temps d'écriture

::: notes
**À dire** : Faire calculer : 6 500 jetons lus, 130 écrits. Deux secondes chacun.

**Durée** : 4 minutes.
:::

## Le prompt déjà vu ne coûte presque rien

| Phrases | Prompt neuf | Déjà vu |
|---|---|---|
| 5 | 120 ms | 62 ms |
| 50 | 366 ms | 64 ms |
| 200 | 1 158 ms | 67 ms |

::: notes
**À dire** : Le serveur réutilise le début commun. Donc : consignes d'abord, question à la fin.

**Question à poser** : Où placer la date du jour dans un prompt ?

**Durée** : 4 minutes.
:::

# Mémoire

## Ce qui remplit la carte

![](diagrams/memoire.dot){height=70%}

::: notes
**À dire** : Trois morceaux. Seul le cache grandit en cours de route.

**Durée** : 3 minutes.
:::

## 12 Kio par jeton, à la main

- 6 couches à cache sur 24
- 2 têtes, 256 nombres, 2 octets
- 2 × 6 × 2 × 256 × 2 = **12 288 octets**
- 262 144 jetons : **3 072 Mio**

::: notes
**À dire** : Faire le calcul au tableau. On retrouvera ce nombre exact dans l'incident.

**Question à poser** : Pourquoi seulement 6 couches ?

**Durée** : 6 minutes.
:::

## Prévision contre mesure

| Contexte | Estimé | Mesuré |
|---|---|---|
| 4 096 | 1 448 | 1 448 |
| 32 768 | 1 784 | 1 812 |
| 131 072 | 2 936 | 3 060 |
| 262 144 | 4 472 | refusé |

::: notes
**À dire** : La première ligne a servi à calibrer. Les suivantes sont de vraies prévisions.

**Durée** : 4 minutes.
:::

# Quantifier

## Arrondir par petits groupes

- Une échelle par bloc
- 4 bits : entiers de −7 à 7
- Plus grand poids 0,70 : échelle 0,1
- 0,33 devient 3, relu 0,3

::: notes
**À dire** : Comme l'échelle dans le coin d'une carte routière.

**Durée** : 4 minutes.
:::

## 4 bits, puis 2 bits

```text
original  0.12 -0.70 0.33 0.05 -0.21 0.48 -0.09 0.61
4 bits    0.10 -0.70 0.30 0.10 -0.20 0.50 -0.10 0.60
2 bits    0.00 -0.70 0.00 0.00  0.00 0.70  0.00 0.70
```

- Une valeur extrême écrase tout son bloc

::: notes
**À dire** : En 2 bits, cinq poids sur huit sont à zéro.

**Question à poser** : Que se passe-t-il si un poids vaut 7,0 ?

**Durée** : 5 minutes.
:::

## Une falaise, pas une pente

| Version | Perplexité | Justes |
|---|---|---|
| 16 bits | non mesurée | 26 / 30 |
| Q8_0 | 14,8 | 26 / 30 |
| Q4_K_M | 15,6 | 21 / 30 |
| Q2_K | 80,4 | 0 / 30 |

::: notes
**À dire** : Propre à ce petit modèle : un grand supporte souvent mieux. Rappeler la marge : 15 points sur 30 questions.

**Erreur fréquente** : conclure de 21 contre 26 que Q4 est mauvais. Il faut plus de questions.

**Durée** : 6 minutes.
:::

## Pourquoi le plus petit va plus vite

| Version | Taille × débit |
|---|---|
| Q2_K | 76 Gio/s |
| Q4_K_M | 80 Gio/s |
| Q8_0 | 84 Gio/s |

::: notes
**À dire** : Écrire un jeton oblige à relire tous les poids. La limite est la bande passante, pas le calcul.

**Question à poser** : Quel débit pour un modèle de 3 000 Mio ?

**Durée** : 5 minutes.
:::

## Le nom du fichier peut mentir

- Fichier « Q4_K_M »
- Q4_K : 10,5 % des paramètres
- Q5_0 : 58 %
- Un simple avertissement à la conversion

::: notes
**À dire** : Vrai résultat du mini-lab 3. Le lecteur GGUF tient en soixante lignes.

**Durée** : 3 minutes.
:::

# À cheval sur deux mémoires

## Les temps s'ajoutent

| Couches sur la carte | Calculé | Mesuré |
|---|---|---|
| 0 | 24,8 | 24,8 |
| 12 | 34,8 | 38,6 |
| 18 | 43,5 | 45,7 |
| 26 | 65,4 | 65,4 |

::: notes
**À dire** : Une couche attend la précédente. La plus lente domine.

**Durée** : 4 minutes.
:::

## La panne sans message

- Le serveur démarre, et répond
- Débit divisé par trois
- Couches déplacées en mémoire vive
- `-fit off` : un refus clair plutôt qu'une lenteur cachée

::: notes
**À dire** : Montrer aussi `ollama ps`, qui affiche la part sur la carte.

**Erreur fréquente** : accuser le modèle avant d'avoir regardé la mémoire.

**Durée** : 3 minutes.
:::

# Servir

## Lot figé, lot continu

![](diagrams/lots.dot){height=68%}

::: notes
**À dire** : Attente moyenne divisée par deux, sans changer de matériel.

**Question à poser** : Que fait la place 1 pendant sept étapes ?

**Durée** : 5 minutes.
:::

## Le point de rupture

| Clients | TTFT | Débit total |
|---|---|---|
| 1 | 63 ms | 62 j/s |
| 4 | 119 ms | 188 j/s |
| 8 | 211 ms | 285 j/s |
| 16 | **1 847 ms** | 302 j/s |
| 32 | **5 385 ms** | 293 j/s |

::: notes
**À dire** : Huit places. Au-delà, on attend. Zéro échec : un service saturé devient lent, il ne tombe pas.

**Question à poser** : Où est la capacité réelle ?

**Durée** : 6 minutes.
:::

## Un réglage, 7 secondes

- 8 clients, 8 places : 0,2 s
- 8 clients, 1 place : **7,2 s**
- Ollama : une place par défaut
- Prix d'une place : son cache

::: notes
**À dire** : `OLLAMA_NUM_PARALLEL`. Vérifier la mémoire avant d'augmenter.

**Durée** : 3 minutes.
:::

## Mesurer sans se tromper

- Une chauffe, jamais comptée
- Médiane, minimum, maximum
- Premier jeton *visible*
- Jetons déclarés par le serveur
- Échecs comptés à part

::: notes
**À dire** : Raconter l'histoire des 76 jetons par seconde : deux jetons invisibles faussaient les réponses courtes.

**Question à poser** : 610 ms ou 63 ms : qui a raison ?

**Durée** : 5 minutes.
:::

## La loi de Little

- Présents = arrivées par seconde × durée
- 0,5 par seconde × 5,2 s = **2,6**
- À 70 % d'occupation : **4 places**
- Attention aux rafales

::: notes
**À dire** : Trois cents techniciens, six questions par heure.

**Question à poser** : Et si cent techniciens écrivent dans la même minute ?

**Durée** : 5 minutes.
:::

## Quel moteur ?

![](diagrams/moteur.dot){width=85%}

::: notes
**À dire** : Ollama et llama.cpp ont été exécutés. vLLM et SGLang sont comparés d'après leur documentation.

**Durée** : 4 minutes.
:::

## Étude de cas : 30, 24 ou 2 fois ?

- Chatbot Arena, 2023 : 30 000 demandes par jour
- Cache gaspillé : 60 à 80 %
- Gains annoncés : 30 ×, 24 ×, 2 à 4 ×
- Cartes nécessaires : **divisées par 2**

::: notes
**À dire** : Les trois chiffres peuvent être vrais : la référence change.

**Question à poser** : Plus rapide que quoi ?

**Durée** : 5 minutes.
:::

## À retenir

- Lire : calcul. Écrire : bande passante
- Mémoire = poids + cache + tampons
- Quantifier, puis **évaluer**
- Le lot continu multiplie le débit
- Médiane, dispersion, conditions

::: notes
**À dire** : Faire reformuler chaque ligne par une personne différente.

**Durée** : 3 minutes.
:::

## L'atelier

- Le même modèle dans deux moteurs
- Écrire le banc de mesure
- Comparer trois quantifications
- Trouver le point de rupture

::: notes
**À dire** : Présenter le contrat JSON et les douze tests.

**Durée** : 2 minutes.
:::
