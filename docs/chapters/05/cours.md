# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitre 04, notions de GPU |
| Chapitres liés | 06 (API de modèles), 09 (gateway), 22 (observabilité), 25 (déploiement) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les formats et précisions courants | Associer chaque format à son moteur |
| Expliquer | Expliquer la mémoire occupée par les poids et le cache | Estimation à 15 % près de la mesure |
| Développer | Développer un banc de mesure reproductible | Trois passages, médiane et dispersion publiées |
| Diagnostiquer | Diagnostiquer un débit faible | Identifier un modèle partiellement chargé en RAM |
| Concevoir | Dimensionner un service d'inférence | Note de calcul pour une charge donnée |

# Le problème

Votre assistant doit fonctionner sans envoyer de données à l'extérieur. Vous téléchargez un modèle de deux milliards de paramètres. Quatre versions existent, et vous mesurez leur vitesse sur votre carte graphique :

| Version | Taille | Débit |
|-----|-----|------|
| 16 bits | 3 706 Mio | 16 jetons/s |
| Q8_0 | 1 970 Mio | 44 jetons/s |
| Q4_K_M | 1 251 Mio | 65 jetons/s |
| Q2_K | 951 Mio | **82 jetons/s** |

La dernière est la plus petite et la plus rapide. Vous la choisissez. Vous lui posez trente questions simples. Voici ses réponses :

```text
'Combien font 9 × 8 ?'                  → '11** (1 × 8) **'
"Quelle commande Linux affiche le contenu d'un dossier ?"
                                        → 'Je ne peux pas répondre à cette question'
'Traduis « bibliothèque » en anglais.'  → 'Bien sûr, bien sûr, bien sûr, bien sûr, '
```

Score : **0 sur 30**. Aucune erreur dans les journaux, une vitesse remarquable, et un modèle détruit.

**La question de ce chapitre** : comment faire tenir un modèle sur une machine, le servir à plusieurs personnes, et *prouver* que le résultat reste bon ?

::: attention
**Matériel de référence.** Toutes les mesures viennent d'un portable, avec une carte NVIDIA RTX A500 de 4 Gio et un processeur i7-1360P, le 23 décembre 2026. Vos nombres seront différents. Vos *raisonnements* devraient être les mêmes.
:::

# Concepts

## Lire, puis écrire

**La question.** Pourquoi un modèle marque-t-il une pause, avant d'écrire à vitesse régulière ?

**L'intuition.** Un interprète reçoit une lettre. Il la lit d'un coup d'œil, puis dicte sa traduction mot après mot. L'image a une limite : l'interprète peut relire en dictant. Le modèle, lui, garde ses notes de lecture dans le KV cache du chapitre 04.

![Les deux phases d'une demande](diagrams/phases.dot){#fig:phases width=100%}

- **Lecture** (*prefill*) : tous les jetons du prompt passent ensemble. La carte calcule à plein régime.
- **Écriture** (*decode*) : un jeton à la fois. La carte passe son temps à relire les poids en mémoire.

D'où deux mesures, à ne jamais mélanger :

- **TTFT**, *time to first token* : le temps du premier jeton. C'est l'attente que ressent l'utilisateur.
- **Débit** : le nombre de jetons écrits par seconde, *après* le premier.

L'outil officiel de llama.cpp montre l'écart entre les phases, pour la version Q4_K_M : **3 254** jetons par seconde en lecture, **66** en écriture. Un rapport de 50.

::: arret
Un utilisateur envoie un document de 6 500 jetons et demande un résumé de 130 jetons. Où passe le temps ?
:::

::: reponse
Lecture : 6 500 / 3 254 = 2 s. Écriture : 130 / 66 = 2 s. Moitié-moitié. Un prompt long se paie en attente avant le premier mot, une réponse longue se paie ensuite.
:::

::: {.minilab titre="n° 2, mesurer TTFT et débit (30 min)"}
**Question.** Que devient le TTFT quand le prompt s'allonge ? Et quand le serveur l'a déjà vu ?

```bash
examples/05/workflows/moteur/moteur.sh servir q4_k_m -c 16384 -np 1 --reasoning-budget 0
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/05/mini-labs/2-ttft/longueur.py q4_k_m
```

1. Prédisez la forme des trois colonnes.
2. Lancez. Pourquoi le programme place-t-il un identifiant unique au *début* du prompt, et pas à la fin ?
3. Concluez : dans un prompt, où ranger les consignes fixes, et où ranger la question ?
:::

```text
phrases   TTFT, prompt neuf   TTFT, prompt déjà vu   débit, prompt neuf
      5              120 ms                  62 ms            65.1 j/s
     50              366 ms                  64 ms            64.3 j/s
    200             1158 ms                  67 ms            65.0 j/s
```

Le débit ne bouge pas. Le TTFT est multiplié par dix. Et un prompt déjà vu coûte presque rien : le serveur réutilise le cache du **début commun**. Placez donc ce qui ne change pas *en premier* : consignes, exemples, documents. La question vient à la fin.

## Combien de mémoire faut-il ?

**La question.** Un modèle de 1,94 milliard de paramètres tient-il dans 4 Gio ?

**À la main.** Trois morceaux s'additionnent :

![Ce qui remplit la carte](diagrams/memoire.dot){#fig:memoire width=72%}

**1. Les poids.** Paramètres × bits / 8. En 16 bits : 1,94 milliard × 2 octets = 3 706 Mio. En Q4_K_M, la moyenne réelle est de 5,4 bits, pas 4 : 1 251 Mio.

**2. Le cache.** La formule du chapitre 04 :

$$2 \times \text{couches} \times \text{têtes KV} \times \text{dimension} \times \text{octets} \times \text{jetons}$$

Qwen3.5-2B a 24 couches, mais **6 seulement** ont un cache qui grandit : les 18 autres utilisent une attention linéaire, à mémoire fixe. Soit 2 × 6 × 2 × 256 × 2 = 12 288 octets, donc **12 Kio par jeton**.

**3. Les tampons de calcul.** Difficiles à prévoir. On les mesure une fois : ici, 149 Mio.

```{include="examples/05/exemples-cours/02_memoire.py" lignes="6-11"}
```

```text
contexte   poids   cache   estimé   mesuré   écart
    4096    1251      48     1448     1448      0%
   32768    1251     384     1784     1812     -2%
  131072    1251    1536     2936     3060     -4%
  262144    1251    3072     4472   refusé : la carte offre 4 096 Mio
```

La première ligne tombe juste par construction : elle a servi à mesurer les tampons. Les deux suivantes sont de vraies prévisions, à 4 % près. La dernière annonce une panne, que nous provoquerons.

**Si les 24 couches avaient un cache complet**, il faudrait 6 144 Mio pour 131 072 jetons au lieu de 1 536. Voilà ce que l'attention hybride du chapitre 04 apporte en pratique.

::: {.minilab titre="n° 1, estimer puis mesurer la mémoire (30 min)"}
1. Ouvrez `config.json` sur la page d'un modèle de votre choix. Relevez couches, têtes KV et dimension.
2. Complétez `poids` et `cache` dans `examples/05/mini-labs/1-vram/depart.py`, puis lancez :

```bash
MODULE=depart python3 -m unittest discover -s examples/05/mini-labs/1-vram
```

3. Servez Q8_0 avec 65 536 jetons. Écrivez votre prévision *avant* de regarder `./moteur.sh etat`.
4. L'écart dépasse 15 % ? Cherchez le morceau oublié.
:::

## Quantifier : arrondir, par petits groupes

**La question.** Comment ranger un nombre de 16 bits dans 4 bits ?

**L'intuition.** Une carte routière à l'échelle. On n'écrit pas les distances réelles : on note l'échelle dans un coin, puis on dessine en petit. L'image a une limite : ici, chaque petit groupe de nombres a *sa propre* échelle.

**À la main.** Prenons huit poids. En 4 bits, on dispose des entiers de −7 à 7. Le plus grand poids vaut 0,70 : l'échelle est 0,70 / 7 = 0,1. Le poids 0,33 devient 3, et sera relu 0,3.

```{include="examples/05/exemples-cours/01_quantifier.py" lignes="4-7"}
```

```text
original : [0.12, -0.7, 0.33, 0.05, -0.21, 0.48, -0.09, 0.61]
4 bits  : échelle 0.1000, entiers [1, -7, 3, 1, -2, 5, -1, 6]
          rendus [0.1, -0.7, 0.3, 0.1, -0.2, 0.5, -0.1, 0.6], pire erreur 0.050
2 bits  : échelle 0.7000, entiers [0, -1, 0, 0, 0, 1, 0, 1]
          rendus [0.0, -0.7, 0.0, 0.0, 0.0, 0.7, 0.0, 0.7], pire erreur 0.330
```

En 4 bits, on reconnaît la liste d'origine. En 2 bits, cinq poids sur huit sont devenus zéro.

::: panne
**Une seule valeur extrême ruine son groupe.** Ajoutez 7,0 aux huit poids. En 4 bits, ils deviennent `[0, -1, 0, 0, 0, 0, 0, 1, 7]` : tout est écrasé, sauf l'intrus. C'est pourquoi les vraies méthodes travaillent par petits blocs, protègent les tableaux sensibles, et consultent parfois des textes réels pour décider où l'erreur fait le moins de dégâts [@frantar2022gptq; @lin2023awq].
:::

**Lire un nom de fichier.** `Q4_K_M` se lit ainsi : environ **4** bits, méthode **K** par blocs et sous-blocs, mélange **M**oyen, où les tableaux sensibles gardent plus de bits. D'où les 5,4 bits en moyenne.

## Ce que l'on gagne, ce que l'on perd

Nous avons quantifié le même modèle trois fois. Puis nous avons mesuré la vitesse **et** la qualité.

| Version | Bits par poids | Débit | Perplexité | Questions justes |
|-----|---|----|----|---|
| 16 bits | 16,0 | 15,6 j/s, en partie en RAM | non mesurée | 26 / 30 |
| Q8_0 | 8,5 | 43,8 j/s | 14,8 | 26 / 30 |
| Q4_K_M | 5,4 | 65,1 j/s | 15,6 | 21 / 30 |
| Q2_K | 4,1 | 81,5 j/s | 80,4 | **0 / 30** |

La **perplexité** mesure la surprise du modèle devant un vrai texte, ici les *Fables* du chapitre 04. Plus elle est basse, mieux c'est.

Trois lectures :

- **Q8_0 ne perd rien de visible**, et va presque trois fois plus vite que le 16 bits, qui déborde de la carte.
- **Q4_K_M perd un peu.** Certaines erreurs sont de vraies fautes, d'autres une consigne mal suivie : « Le mot intrus est marteau » au lieu de « marteau ».
- **Q2_K s'effondre.** La dégradation n'est pas progressive : c'est une falaise.

::: attention
**Cette falaise est celle de ce petit modèle.** Un modèle de 2 milliards de paramètres a peu de marge. Un modèle bien plus grand supporte souvent mieux les mêmes réductions. Trente questions donnent aussi une marge d'erreur large : environ ± 15 points autour de 80 %. Le 0 sur 30 est sans appel. L'écart entre 21 et 26 mérite plus de questions.
:::

::: retenir
La vitesse se voit tout de suite. La qualité perdue ne se voit que si on la **mesure**. Une quantification sans évaluation est un pari.
:::

## Pourquoi le plus petit est-il le plus rapide ?

**La question.** Les trois versions font le même nombre de multiplications. Pourquoi la vitesse change-t-elle ?

Pour écrire *un* jeton, la carte relit *tous* les poids. Multiplions donc la taille par le débit :

```text
format    taille   débit   taille × débit
Q2_K       951 Mio   82.2          76 Gio/s
Q4_K_M    1251 Mio   65.7          80 Gio/s
Q8_0      1970 Mio   43.8          84 Gio/s
```

Le produit est presque constant : environ 80 Gio par seconde. C'est la **bande passante** utile de la mémoire. L'écriture n'est pas limitée par le calcul, mais par le transport.

**Conséquence pratique.** Vous pouvez prévoir le débit d'un modèle avant de le télécharger : 80 Gio/s divisés par sa taille. Un modèle dense de 3 000 Mio écrira environ 27 jetons par seconde sur cette carte. Pour un modèle à experts, comptez seulement les experts actifs : c'est toute son utilité.

## Un modèle à cheval sur deux mémoires

**La question.** Le modèle ne tient pas dans la carte. Que se passe-t-il ?

Les moteurs récents ne refusent pas toujours. Ils placent une partie des couches sur la carte, et le reste en mémoire vive, où le processeur les calcule. Tout fonctionne, en plus lent, et souvent **sans prévenir**.

**À la main.** Une couche attend la précédente : ce sont les *temps* qui s'ajoutent. Tout sur la carte : 65,4 j/s. Tout sur le processeur : 24,8 j/s. Avec 12 couches sur 26 sur la carte :

$$\frac{1}{\frac{12/26}{65{,}4} + \frac{14/26}{24{,}8}} \approx 35 \text{ jetons par seconde}$$

```text
couches sur GPU   calculé   mesuré
              0      24.8     24.8
             12      34.8     38.6
             18      43.5     45.7
             24      58.1     57.7
             26      65.4     65.4
```

Le calcul est simple et pourtant proche. Il suppose toutes les couches égales, ce qui est faux : d'où les écarts au milieu.

::: panne
**Le débit faible sans aucune erreur.** Servez la version 16 bits sans option. Le serveur démarre, répond, et plafonne à 16 jetons par seconde. Le journal détaillé (`-lv 5`) donne la clé :

```text
projected to use 3717 MiB of device memory vs. 3679 MiB of free device memory
cannot meet free memory target of 1024 MiB, need to reduce device memory by 1062 MiB
```

Le moteur garde 1 Gio de marge, et a déplacé des couches de lui-même. Avec Ollama, la commande `ollama ps` affiche la part : `100% GPU`, ou un partage entre les deux.
:::

## Servir plusieurs personnes à la fois

**La question.** Un client obtient 62 jetons par seconde. Huit clients en obtiennent-ils 8 chacun ?

Non, et c'est la bonne nouvelle. La carte relit les poids *une* fois par étape. Pendant ce passage, elle peut avancer huit réponses au lieu d'une. On les traite en **lot** (*batch*).

Reste un problème : les réponses n'ont pas la même longueur. Dans un lot figé, les courtes attendent la plus longue. Le **lot continu** (*continuous batching*) redonne chaque place dès qu'elle se libère :

![Huit demandes, quatre places](diagrams/lots.dot){#fig:lots width=88%}

```text
figé     16 étapes, attente moyenne 12.5, places utiles 56%
continu  12 étapes, attente moyenne 6.2, places utiles 75%
```

Attente divisée par deux, sans changer de matériel.

**La mesure**, sur le vrai serveur, avec 8 places :

```text
clients   TTFT médian   TTFT max   débit par client   débit total   échecs
      1         63 ms      73 ms          65.7 j/s        62.4 j/s       0
      2         85 ms      85 ms          59.9 j/s       112.5 j/s       0
      4        119 ms     125 ms          50.7 j/s       187.9 j/s       0
      8        211 ms     274 ms          40.7 j/s       285.5 j/s       0
     16       1847 ms    1865 ms          41.1 j/s       302.3 j/s       0  ← trop
     32       5385 ms    5518 ms          40.0 j/s       292.8 j/s       0  ← trop
```

De 1 à 8 clients, le débit total est multiplié par 4,6. Chacun va seulement 1,6 fois moins vite. Au-delà de 8, plus rien à gagner : les nouveaux venus **attendent**. Le débit total stagne, et le TTFT explose. Ce **point de rupture** est la capacité réelle du service.

« Trop » signale une attente de plus d'une seconde. Remarquez la colonne « échecs » : elle reste à zéro. Un service saturé ne tombe pas en panne. Il devient lent.

**Le même modèle avec une seule place** :

```text
      1         64 ms      73 ms          65.2 j/s        62.0 j/s       0
      8       7178 ms    7235 ms          65.6 j/s        62.7 j/s       0  ← trop
```

C'est aussi ce que donne Ollama sans réglage : la variable `OLLAMA_NUM_PARALLEL` vaut 1 par défaut, selon sa documentation, sauf sur Mac avec MLX. Un réglage d'une ligne sépare 0,3 seconde d'attente et 7 secondes.

**Le prix des places** est la mémoire : chaque place a besoin de son cache. Dans les moteurs classiques, on réservait le maximum pour chacune. Les auteurs de vLLM estimaient ce gaspillage entre 60 et 80 %. Leur réponse, **PagedAttention** [@kwon2023pagedattention], découpe le cache en petites pages, attribuées à la demande, comme un système d'exploitation gère la mémoire.

## Mesurer sans se tromper

**La question.** Deux collègues mesurent le même serveur. L'un trouve 610 ms, l'autre 63 ms. Qui a raison ?

```text
tout             moyenne  610   médiane   63   min 61   max 4120
sans la chauffe  moyenne  109   médiane   63   min 61   max 390
```

Les deux, sur les mêmes données. Le premier passage chargeait le modèle : 4 120 ms. La moyenne s'en souvient, la médiane l'ignore. Cinq règles :

1. **Une chauffe**, jamais comptée.
2. **Plusieurs passages**, puis médiane, minimum et maximum.
3. **Le premier jeton visible**, pas le premier octet : beaucoup de serveurs envoient d'abord un bloc vide qui annonce le rôle.
4. **Les jetons déclarés par le serveur** (`usage`), pas le nombre de blocs reçus : un bloc peut contenir plusieurs jetons.
5. **Les échecs comptés à part.** Une erreur rendue en 2 ms améliorerait la moyenne.

```{include="examples/05/solution/python3/banc.py" lignes="38-42"}
```

::: panne
**Un débit trop beau.** Notre banc affichait 76 jetons par seconde, alors que l'outil officiel n'en trouvait que 66. La cause : deux jetons comptés par le serveur ne sont jamais affichés. Sur une réponse de quinze jetons, cela fausse le calcul. Sur 96 jetons, l'écart devient négligeable : 65,1. **Mesurez toujours un débit sur au moins une soixantaine de jetons.** Et si un résultat dépasse l'outil de référence, cherchez l'erreur avant de vous réjouir.
:::

## Dimensionner

**La question.** Trois cents techniciens, six questions chacun à l'heure de pointe. Combien de places prévoir ?

La **loi de Little** répond en une ligne :

$$\text{demandes présentes} = \text{arrivées par seconde} \times \text{durée d'une demande}$$

**À la main.** Arrivées : 1 800 par heure, soit 0,5 par seconde. Durée : 0,3 s d'attente, puis 200 jetons à 40,7 j/s, soit 5,2 s. Présentes : 0,5 × 5,2 = **2,6**. On ne remplit jamais un service à 100 %. Avec 70 % d'occupation : 2,6 / 0,7, soit **4 places**.

Vérification par le débit : 0,5 × 200 = 100 jetons par seconde. Notre carte en fournit 285 avec 8 places. Ce portable suffirait donc, sur le papier.

::: arret
La loi de Little parle de moyennes. Quelle situation réelle fait mentir ce calcul ?
:::

::: reponse
Les rafales. À 9 h, après une panne générale, cent techniciens écrivent dans la même minute. Le calcul moyen prévoit 3 demandes, il en arrive 100. Il faut une file d'attente bornée, un message d'attente honnête et une limite par utilisateur, chapitre 09.
:::

# Architecture

Trois formats de fichiers dominent. Le format impose souvent le moteur.

| Format | Contenu | Moteurs |
|-------|----------|-------|
| **GGUF** | un seul fichier : poids quantifiés, réglages, tokeniseur | llama.cpp, Ollama ; vLLM le lit aussi |
| **safetensors** | poids, avec des fichiers de réglage à côté | Transformers, vLLM, SGLang |
| **safetensors quantifiés**, GPTQ ou AWQ | poids réduits, calibrés sur des textes | surtout des moteurs de serveur, dont vLLM |

![Quel moteur choisir ?](diagrams/moteur.dot){#fig:moteur width=88%}

| Précision | Bits | Usage |
|-----|---|---------|
| FP32 | 32 | entraînement ancien, calculs de référence |
| FP16, BF16 | 16 | format de publication habituel. BF16 couvre une plage plus large, avec moins de décimales |
| FP8, INT8 | 8 | bon défaut sur serveur |
| INT4 et variantes | 4 à 5,5 | bon défaut sur poste, à vérifier |
| 2 à 3 bits | 2 à 4 | grands modèles seulement, après mesure |

# Workflow complet

**Dossier** : `examples/05/workflows/moteur`. Il part du modèle publié et arrive à une décision.

![Du modèle publié à la décision](diagrams/workflow.dot){#fig:workflow width=100%}

```bash
cd examples/05/workflows/moteur
./moteur.sh preparer                       # nœuds 1 à 3, 4,5 Go à télécharger
./moteur.sh servir q4_k_m -c 16384 -np 8 --reasoning-budget 0
export LLM_BASE_URL=http://127.0.0.1:11700/v1
python3 charge.py q4_k_m                   # nœud 5
python3 ../../qualite/evaluer.py q4_k_m    # nœud 6
./moteur.sh arreter
```

**Nœud 1, télécharger.** *Entrée* : un nom de dépôt et une **révision** figée. *Sortie* : 4,5 Go de fichiers. *Erreur possible* : l'auteur remplace le modèle sous le même nom. *Reprise* : la révision désigne toujours le même contenu, et un téléchargement interrompu reprend.

**Nœud 2, convertir.** *Entrée* : safetensors. *Sortie* : un GGUF en 16 bits. *Erreur possible* : une architecture trop récente pour l'outil. *Reprise* : mettre à jour le moteur, jamais forcer. Le script écrit d'abord sous un nom provisoire :

```{include="examples/05/workflows/moteur/moteur.sh" lignes="27-29"}
```

Sans ce détail, une coupure laisserait un fichier tronqué que le passage suivant croirait terminé.

**Nœud 3, quantifier.** *Entrée* : le GGUF en 16 bits. *Sortie* : trois fichiers. *Erreur possible* : partir d'un fichier déjà quantifié. L'erreur s'ajoute à l'erreur. Repartez toujours du 16 bits.

**Nœud 4, servir.** *Entrée* : un fichier, un contexte, un nombre de places. *Sortie* : une API compatible avec celle d'OpenAI. *Erreur possible* : mémoire insuffisante, ou couches déplacées en silence. *Reprise* : comparer la mémoire occupée à votre estimation.

::: attention
**Le contexte se partage.** Dans notre configuration, `-c 16384 -np 8` donne 2 048 jetons à chaque place, et non 16 384. Une conversation longue sera refusée ou tronquée.
:::

**Nœud 5, mesurer.** *Sortie* : médianes et point de rupture. *Erreur possible* : mesurer pendant qu'un autre programme utilise la carte. Une de nos mesures a été perdue ainsi : la commande n'a rien affiché.

**Nœud 6, évaluer.** *Entrée* : trente questions et une règle par question. *Sortie* : un score, et **la liste des échecs**. *Erreur possible* : ne lire que le score.

**Nœud 7, décider.** *Entrée* : vitesse, qualité, mémoire. *Sortie* : un choix écrit, avec les conditions de mesure. Ici : **Q8_0** si l'on vise la qualité, avec peu de clients. **Q4_K_M** pour servir huit personnes, après une évaluation plus large.

::: {.minilab titre="n° 3, convertir et quantifier un modèle en GGUF (30 min)"}
Le petit modèle du chapitre 04 est déjà dans l'image `ia` : aucun téléchargement.

1. Lisez `examples/05/mini-labs/3-gguf/lire_gguf.py`. Il ouvre un GGUF sans aucune bibliothèque.
2. Lancez `./convertir.sh` dans le même dossier. Comparez les tailles.
3. Regardez la dernière partie, pour `Q4_K_M`. Que contient *vraiment* ce fichier ?
:::

::: reponse
Surprise :

```text
  Q5_0    58.0% des paramètres
  Q8_0    22.2% des paramètres
  Q4_K    10.5% des paramètres
  Q6_K     9.2% des paramètres
```

Le fichier s'appelle Q4_K_M, et 10 % seulement des paramètres sont en Q4_K. Cette méthode exige des lignes multiples de 256 nombres. Celles de ce modèle en ont 576. L'outil a donc choisi d'autres formats, avec un simple avertissement : `180 of 272 tensor(s) required fallback quantization`. **Le nom d'un fichier est une étiquette. Son contenu se vérifie.**
:::

::: {.incident titre="Mémoire insuffisante quand le contexte grandit (30 min)"}
**Alerte.** L'assistant marchait hier. Un collègue a passé le contexte à 262 144 jetons, « puisque le modèle le permet ». Le serveur ne démarre plus.

```text
failed to allocate CUDA0 buffer of size 3221225472
failed to initialize the context: failed to allocate buffer for kv cache
```

1. Convertissez ce nombre en Mio. Le retrouvez-vous dans vos calculs ?
2. Proposez quatre remèdes, avec ce que chacun coûte.
3. Lancez `examples/05/incident/reproduire.sh` et comparez.
:::

::: reponse
3 221 225 472 octets font exactement 3 072 Mio, soit 12 Kio × 262 144 jetons. L'estimation à la main donnait ce nombre avant l'incident.

```text
4 096 jetons, 1 place                          démarre, 1448 MiB
262 144 jetons, 1 place (l'incident)           REFUS : failed to allocate CUDA0 buffer
même contexte, cache en 8 bits                 REFUS : out of memory
même contexte, une partie en RAM               démarre, 2754 MiB
131 072 jetons, cache en 8 bits                démarre, 2574 MiB
32 768 jetons, 4 places de 8 192               démarre, 1846 MiB
```

- **Réduire le contexte** : le bon premier réflexe. Qui a vraiment besoin de 262 144 jetons ?
- **Quantifier le cache** : à 131 072 jetons, on passe de 3 060 à 2 574 Mio. Notre évaluation donne 22 sur 30, contre 21 : aucune perte visible.
- **Déplacer des couches en RAM** : le serveur démarre, mais écrit à 35 jetons par seconde au lieu de 65.
- **Réduire les places** : chacun a plus de contexte, moins de monde est servi.

Le réglage maximal d'un modèle est une *possibilité*, pas une recommandation.

![Débit faible ou refus de démarrer : par où commencer](diagrams/debordement.dot){#fig:debordement width=78%}
:::

# Technologies

**llama.cpp** et **Ollama** sont pratiqués. **vLLM** et **SGLang** sont comparés d'après leur documentation : ils visent des cartes de serveur, et nous ne les avons pas exécutés ici.

<!-- acteurs runtime-local : Moteurs pour poste de travail -->

<!-- acteurs serving : Moteurs pour serveur -->

**Le même fichier dans deux moteurs.** Nous avons donné notre GGUF Q4_K_M à llama.cpp, puis à Ollama :

| | llama.cpp 1.2.0 | Ollama 0.40.25 |
|--------|--------|--------|
| Débit, un client | 65,1 j/s | 63,6 j/s |
| Réflexion du modèle | désactivée au démarrage | active, sauf demande contraire |
| Places par défaut | automatique | 1 |
| Déchargement du modèle | jamais | après cinq minutes sans demande |
| Réglages | très nombreux | peu nombreux |

Le débit est presque identique : `ollama ps` annonce d'ailleurs le moteur `llamacpp`. La différence est ailleurs, dans les **réglages par défaut**.

::: attention
**« Le modèle répond vide ».** Avec Ollama, notre essai a rendu un contenu vide. Le modèle avait consommé ses 60 jetons à *réfléchir*, dans le champ `reasoning`. La raison d'arrêt, `length`, le révélait. Désactivez la réflexion, ou augmentez la limite.
:::

# Référence technique

## Options utiles de `llama-server`

Relevées sur la version 1.2.0. Toutes existent aussi en variable d'environnement.

| Option | Effet | Remarque |
|--------|-----------|-----------|
| `-m` | fichier GGUF | |
| `-c` | contexte **total** | 0 : maximum du modèle |
| `-np` | nombre de places | automatique par défaut |
| `-ngl` | couches sur la carte | `auto`, `all` ou un nombre |
| `-fit off` | interdit les déplacements silencieux | utile en production : mieux vaut un refus clair |
| `-ctk`, `-ctv` | précision du cache | `f16` par défaut, `q8_0` possible |
| `-cb` | lot continu | actif par défaut |
| `-kvu` | cache commun à toutes les places | évite de figer la part de chacune |
| `--metrics` | mesures pour Prometheus | chapitre 22 |
| `--reasoning-budget 0` | pas de réflexion | pour les réponses courtes |
| `--alias` | nom présenté par l'API | |

## Variables d'Ollama

| Variable | Rôle | Défaut documenté |
|-----------|-------|------|
| `OLLAMA_NUM_PARALLEL` | places par modèle | 1, sauf MLX |
| `OLLAMA_MAX_QUEUE` | file avant l'erreur 503 | 512 |
| `OLLAMA_MAX_LOADED_MODELS` | modèles chargés ensemble | 3 par carte |
| `OLLAMA_KV_CACHE_TYPE` | précision du cache | `f16` |
| `OLLAMA_CONTEXT_LENGTH` | contexte par défaut | selon la machine |
| `OLLAMA_KEEP_ALIVE` | durée en mémoire après usage | cinq minutes |

## Commandes de mesure

```bash
# Vitesse pure, sans serveur : lecture de 512 jetons, écriture de 64, trois passages
./moteur.sh outil llama-bench -m /modeles/qwen-q4_k_m.gguf -ngl 99 -p 512 -n 64 -r 3
# Effet du nombre de couches sur la carte
./moteur.sh outil llama-bench -m /modeles/qwen-q4_k_m.gguf -ngl 0,12,24,99
# État de la carte, chaque seconde
nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv -l 1
```

## Aide-mémoire de calcul

| Question | Formule |
|----------|------------------|
| Mémoire des poids | paramètres × bits / 8 |
| Cache d'une place | 2 × couches × têtes KV × dimension × octets × jetons |
| Débit maximal d'un client | bande passante / taille des poids *lus* |
| Durée d'une demande | TTFT + jetons écrits / débit |
| Places nécessaires | arrivées par seconde × durée / 0,7 |
| Coût d'un million de jetons | prix de l'heure / (débit total × 3 600) × 1 000 000 |

## Diagnostic rapide

| Symptôme | Premier contrôle |
|-----------|-------------|
| Débit deux fois trop faible | couches sur la carte |
| TTFT élevé, débit normal | file d'attente, ou prompt long |
| TTFT élevé une fois sur dix | modèle rechargé après inactivité |
| Refus au démarrage | contexte × places |
| Réponse vide | jetons consommés par la réflexion |
| Réponses absurdes, sans erreur | quantification, puis modèle de conversation |
| Débit qui baisse après dix minutes | température de la carte |

# Sécurité

- **Aucune authentification par défaut.** Le port de ces serveurs doit rester sur `127.0.0.1`, ou derrière une passerelle, chapitre 09. Notre script publie uniquement sur la boucle locale.
- **Origine des fichiers.** Un GGUF quantifié par un inconnu peut avoir été modifié. Quantifiez vous-même, ou figez une révision d'une source identifiée.
- **Droits du conteneur.** Le nôtre n'a aucune capacité système, monte les modèles en lecture seule et n'a pas de réseau pendant la conversion.
- **Épuisement.** Un seul client peut occuper toutes les places avec des demandes énormes. Limitez `max_tokens`, la taille du prompt et le nombre de demandes par utilisateur.
- **Données en mémoire.** Le cache contient les prompts des utilisateurs. Un partage de préfixe entre clients peut révéler, par la vitesse, qu'un texte a déjà été vu.

# Coûts et performance

**Le lot continu divise le coût.** Supposons une machine louée 1 € de l'heure, prix *fictif* :

| Clients simultanés | Débit total | Coût d'un million de jetons écrits |
|---|----|------|
| 1 | 62 j/s | 1 / (62 × 3 600) × 1 000 000 = 4,48 € |
| 8 | 285 j/s | 0,97 € |

Même machine, même facture, 4,6 fois plus de travail. À l'inverse, une machine allumée sans client coûte autant qu'une machine pleine. Un service local n'est rentable que s'il est **occupé**. Sinon, une API payée à l'usage revient moins cher.

**Dans quel ordre optimiser ?**

1. Tout faire tenir sur la carte.
2. Raccourcir le prompt et la réponse.
3. Placer les parties fixes du prompt au début.
4. Régler le nombre de places.
5. Quantifier davantage, avec une évaluation.
6. Seulement alors, changer de matériel.

**Pour aller plus loin** : le **décodage spéculatif** [@leviathan2022speculative]. Un petit modèle propose plusieurs jetons, le grand les vérifie en un seul passage. Le texte garde la même distribution, et l'écriture accélère quand le petit devine bien.

# Étude de cas

**Chatbot Arena : servir des millions de visiteurs avec peu de cartes** [@kwon2023vllmblog].

**Contexte.** Au printemps 2023, l'équipe de recherche LMSYS ouvre au public un site où l'on compare des modèles. Elle dispose de cartes graphiques prêtées par l'université. Le premier serveur, fondé sur Transformers, devient un goulot quand le trafic est multiplié par cinq.

**Le vrai problème.** Ce n'était pas le calcul, mais la **mémoire du cache**. Les systèmes de l'époque réservaient le maximum pour chaque demande et en gaspillaient 60 à 80 %, selon les auteurs. Moins de demandes tenaient ensemble, donc les lots restaient petits.

**La solution.** Un nouveau moteur, vLLM, qui gère le cache par pages. Le gaspillage annoncé tombe sous 4 %.

**Résultats annoncés, en juin 2023.** En moyenne 30 000 demandes par jour, avec une pointe à 60 000. Le nombre de cartes nécessaires à ce trafic a été **divisé par deux**.

**Lisons ces chiffres avec méfiance.** Trois gains différents circulent pour le même logiciel :

- « jusqu'à **30 fois** » : essai interne de LMSYS, contre leur premier serveur ;
- « jusqu'à **24 fois** » : annonce, contre la bibliothèque Transformers ;
- « **2 à 4 fois** » : l'article scientifique, contre les meilleurs systèmes concurrents.

Les trois peuvent être vrais. Seule la référence change. Et le gain sur la facture réelle fut de 2.

::: {.cas titre="À vous"}
1. 60 000 demandes par jour : combien par seconde, en moyenne ? Et si 10 % arrivent dans la même heure ?
2. En supposant 10 secondes par demande, combien de places pour cette heure de pointe ?
3. Un fournisseur vous promet « 10 fois plus rapide ». Quelle est votre première question ?
:::

::: reponse
60 000 / 86 400 = 0,7 par seconde en moyenne. À la pointe : 6 000 / 3 600 = 1,7 par seconde. Loi de Little : 1,7 × 10 = 17 demandes présentes, soit 17 / 0,7 = 24,3, donc 25 places. La première question : « Plus rapide que quoi, et avec combien d'utilisateurs ? »
:::

# Erreurs classiques

| Erreur | Conséquence | À faire |
|---------|---------|---------|
| Choisir la version la plus rapide | qualité détruite sans alerte | évaluer chaque quantification |
| Compter 4 bits pour Q4_K_M | mémoire sous-estimée d'un quart | utiliser les bits réels, 5,4 ici |
| Oublier le cache | refus en pleine journée | estimer contexte × places |
| Garder le contexte maximal | mémoire réservée pour rien | partir du besoin réel |
| Croire que `-c` vaut pour chaque place | conversations tronquées | diviser par `-np` |
| Mesurer un seul passage | on mesure le chargement | chauffe, puis médiane |
| Tester avec un seul client | le point de rupture reste inconnu | tracer la courbe de charge |
| Quantifier un modèle déjà quantifié | erreurs cumulées | repartir du 16 bits |

# Synthèse

- Une demande a deux phases : **lire** (calcul) et **écrire** (bande passante).
- Mémoire = **poids + cache + tampons**. Le cache grandit avec le contexte *et* les places.
- Quantifier, c'est **arrondir par blocs**. La vitesse monte, la qualité tient, puis **s'effondre**.
- Débit d'un client ≈ **bande passante / taille**. Une couche en RAM ralentit tout le monde.
- Le **lot continu** multiplie le débit total. Après le point de rupture, on attend.
- On publie une **médiane**, une dispersion et les conditions. Jamais un seul chiffre.
- La **loi de Little** donne le nombre de places.

# Glossaire

<!-- glossaire -->

# Références en ligne

- llama.cpp : <https://github.com/ggml-org/llama.cpp>
- Options de `llama-server` : <https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md>
- Quantification avec llama.cpp : <https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md>
- Format GGUF : <https://github.com/ggml-org/ggml/blob/master/docs/gguf.md>
- Ollama, questions fréquentes : <https://docs.ollama.com/faq>
- vLLM, optimisation : <https://docs.vllm.ai/en/stable/configuration/optimization/>
- vLLM, quantification : <https://docs.vllm.ai/en/stable/features/quantization/>
- PagedAttention : <https://arxiv.org/abs/2309.06180>
- Annonce de vLLM : <https://vllm.ai/blog/2023-06-20-vllm>
- Modèle utilisé : <https://huggingface.co/Qwen/Qwen3.5-2B>
