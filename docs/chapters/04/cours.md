# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Fondamental |
| Durée | 10 h encadrées (cours 3 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitre 01, algèbre linéaire, probabilités, Python |
| Chapitres liés | 05 (inférence), 07 (prompts), 10 (embeddings), 21 (évaluation), 27 (fine-tuning) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Situer les familles de modèles depuis Word2Vec | Placer dix modèles sur l'arbre d'évolution |
| Expliquer | Expliquer le calcul d'attention | Dérouler le calcul à la main sur trois jetons |
| Développer | Écrire un tokeniseur BPE et un échantillonneur | Résultats identiques au calcul de référence |
| Diagnostiquer | Expliquer l'effet de la température et de top-p | Prévoir la distribution obtenue |
| Concevoir | Choisir un modèle par une lecture critique des benchmarks | Choix argumenté, avec ses limites |

# Le problème

Un serveur vient de tomber. Vous demandez de l'aide à un petit modèle de langage. Voici ce qu'il écrit, seulement découpé en lignes :

```text
If the server is up, you can try to connect to the server.
If the server is down, you can try to connect to the server.
If the server is up, you can try to connect to the server.
If the server is down, you can try to connect to the server.
```

Il tourne en rond, dans un anglais parfait. Aucun message d'erreur. Aucun test rouge.

Un collègue propose de baisser la température, « pour le rendre plus sérieux ». Un autre veut changer de modèle, parce que celui-ci est mal classé. Lequel a raison ? Pour répondre, il faut savoir ce que la machine fait vraiment entre votre question et sa réponse.

**La question de ce chapitre** : que calcule un modèle de langage, et comment en déduire ses pannes ?

Vous allez construire chaque pièce, puis un modèle complet. À la fin, vous saurez pourquoi le premier collègue aggraverait la situation.

# Concepts

## Un mot est défini par ses voisins

**La question.** Un ordinateur compare des nombres. Comment peut-il savoir que « chat » ressemble plus à « chien » qu'à « serveur » ?

**L'intuition.** Imaginez un mot inconnu : « le *zorp* dort sur le tapis », « le *zorp* mange la viande ». Vous n'avez jamais vu de zorp, mais vous devinez un animal. Ses voisins vous l'ont dit. L'image a une limite : les voisins renseignent sur l'*usage* d'un mot, pas sur la chose elle-même.

**À la main.** Pour chaque mot, comptons ses voisins. Chaque mot devient une liste de nombres, c'est-à-dire un **vecteur**. Deux mots proches ont des vecteurs qui pointent dans la même direction. On mesure cet angle par le **cosinus** : 1 pour la même direction, 0 pour deux directions sans rapport.

```{include="examples/04/exemples-cours/01_vecteurs_mots.py" lignes="23-25"}
```

```text
    chat et chien      similarité 1.00
 serveur et processus  similarité 1.00
    chat et serveur    similarité 0.00
```

Le corpus est minuscule et écrit exprès, d'où ces valeurs parfaites. Nous avons aussi retiré les mots trop fréquents, comme « le ». Avec eux, tout ressemble à tout.

**Word2Vec** [@mikolov2013word2vec] reprend cette idée à grande échelle. Au lieu de compter, un petit réseau *apprend* les vecteurs en essayant de deviner les voisins. Un vecteur appris de cette façon s'appelle un **embedding**, ou plongement.

::: panne
« L'avocat plaide » et « l'avocat est mûr » : Word2Vec donne le **même** vecteur aux deux « avocat ». Un vecteur par mot ne suffit pas. Il faut un vecteur par mot *dans sa phrase*. C'est tout l'objet de l'attention.
:::

## De Word2Vec aux modèles d'aujourd'hui

**La question.** Des centaines de modèles existent. Faut-il tous les connaître ?

Non : il suffit de connaître les branches. La [](#fig:arbre) reprend l'idée de l'arbre de Yang et ses collègues [@yang2023harnessing], redessinée et prolongée jusqu'en décembre 2026. Une flèche signifie « reprend une idée de », pas « est fabriqué à partir de ».

![Un arbre des idées, de 2013 à 2026](diagrams/arbre.dot){#fig:arbre width=92%}

**Le tronc.** En 2014, Bahdanau et ses collègues [@bahdanau2014attention] permettent à un traducteur de regarder les mots utiles de la phrase source : c'est l'**attention**. En 2017, le **Transformer** [@vaswani2017attention] ne garde qu'elle. Avant lui, on lisait un texte mot après mot. Désormais, tous les mots sont traités en même temps, ce que les cartes graphiques font très bien.

**Trois branches** en sortent. Elles diffèrent par ce que chaque mot a le droit de voir.

| Famille | Ce qu'un mot voit | Bon pour | Exemple |
|-------|---------|---------|-------|
| **Encodeur** | tout le texte, avant et après | classer, chercher, comparer | BERT [@devlin2018bert] |
| **Encodeur-décodeur** | tout le texte source, puis ce qui est déjà écrit | traduire, résumer | T5 [@raffel2019t5] |
| **Décodeur** | seulement ce qui précède | écrire la suite | GPT-3 [@brown2020gpt3] |

La plupart des assistants que vous utilisez viennent de la troisième branche. Les encodeurs n'ont pas disparu : vous en croiserez au chapitre 10, pour la recherche de documents.

**Cinq étapes ont ensuite changé la donne.**

1. **L'échelle.** GPT-3 compte 175 milliards de paramètres, et accomplit des tâches à partir de quelques exemples placés dans le prompt. Hoffmann et ses collègues [@hoffmann2022chinchilla] montrent ensuite qu'à budget fixe, beaucoup de modèles étaient trop gros et trop peu entraînés.
2. **La consigne.** InstructGPT [@ouyang2022instructgpt] apprend à *répondre* au lieu de *compléter*.
3. **Les poids ouverts.** Avec LLaMA [@touvron2023llama] et ses successeurs, on télécharge un modèle et on l'exécute chez soi.
4. **Les experts.** Au lieu d'un grand réseau, plusieurs petits, dont quelques-uns seulement travaillent pour chaque jeton. On parle de **mélange d'experts**, ou MoE [@fedus2021switch; @jiang2024mixtral].
5. **Le raisonnement.** Le modèle écrit une réflexion avant sa réponse. DeepSeek-R1 [@deepseek2025r1] l'apprend par récompense, sur des problèmes dont on peut vérifier la solution.

**Et maintenant ?** Voici des modèles à poids ouverts, lus dans leurs fichiers de configuration et leurs fiches officielles le 23 décembre 2026.

| Modèle | Création du dépôt | Paramètres, dont actifs | Experts, dont actifs | Contexte annoncé |
|----------|------|---------|-------|--------|
| DeepSeek-V4-Pro | avril 2026 | 1 600 milliards, 49 | 384, 6 | 1 million |
| Kimi K3 | juin 2026 | 2 800 milliards, non relevé | 896, 16 | 1 million |
| GLM-5.3 | août 2026 | non relevé | 256, 8 | 1 million |
| Qwen4-35B-A3B | décembre 2026 | 35 milliards, 3 | 256, 8 | 1 million |

Trois tendances ressortent :

- **Peu d'experts actifs.** Qwen4-35B-A3B n'utilise que 3 de ses 35 milliards de paramètres pour chaque jeton.
- **Une attention hybride.** Pour lire un million de jetons, une partie des couches utilise une attention moins coûteuse. C'est déjà le cas de Qwen3.5-2B, le modèle de vos TP : sa configuration mélange `full_attention` et `linear_attention`.
- **Plusieurs sens.** Le même modèle lit du texte et des images. L'idée vient de ViT [@dosovitskiy2020vit] : découper l'image en carreaux, et traiter chaque carreau comme un mot.

Une branche rompt avec le reste : DiffusionGemma produit des blocs de texte par **diffusion**, en affinant tout le bloc, au lieu d'écrire un jeton après l'autre.

::: attention
Les modèles accessibles seulement par une API ne figurent pas sur l'arbre. Leurs éditeurs ne publient pas leur architecture complète. Dire « ce modèle est un MoE » sans source est une supposition.
:::

::: arret
Vous devez trier 100 000 courriels en quatre catégories, chaque nuit. Quelle branche regardez-vous d'abord ?
:::

::: reponse
L'encodeur. Il lit tout le texte d'un coup et rend une catégorie, sans rien écrire. Un petit encodeur coûte bien moins cher qu'un grand décodeur. Le décodeur reste utile pour un essai rapide, car il ne demande aucun entraînement.
:::

## Le texte devient des jetons

**La question.** Quelle est la bonne unité : la lettre ou le mot ?

- **La lettre** : très peu d'unités différentes, mais des textes très longs.
- **Le mot** : des textes courts, mais un vocabulaire sans fin. Que faire de « redémarrerions » ou d'une faute de frappe ?

La solution est entre les deux : des **morceaux** fréquents, appris sur des textes. Un morceau s'appelle un **jeton** (*token*). L'algorithme le plus courant s'appelle **BPE**, *byte pair encoding* [@sennrich2016bpe]. Il tient en une phrase : *fusionner sans cesse la paire la plus fréquente*.

**À la main**, sur « relire relier relire ». La paire `r` + `e` apparaît 5 fois, plus que toutes les autres. On la soude. Puis on recommence :

```text
départ  20 symboles
tour 1  15 symboles, 'r' + 'e' vue 5 fois : re|l|i|re| |re|l|i|e|r| |re|l|i|re
tour 2  12 symboles, 'l' + 'i' vue 3 fois : re|li|re| |re|li|e|r| |re|li|re
tour 3   9 symboles, 're' + 'li' vue 3 fois : reli|re| |reli|e|r| |reli|re
tour 4   7 symboles, ' ' + 'reli' vue 2 fois : reli|re| reli|e|r| reli|re
```

Personne n'a parlé de grammaire au programme. Il a pourtant isolé `reli`, la racine commune. L'espace se colle au mot qui suit : c'est aussi le cas dans la plupart des vrais tokeniseurs.

Le cœur du calcul :

```{include="examples/04/exemples-cours/02_bpe.py" lignes="5-14"}
```

**Deux précisions qui évitent des bugs.**

- *On part des octets, pas des lettres.* Il n'existe que 256 octets : tout texte devient représentable, même un emoji jamais vu.
- *On garde l'ordre des fusions.* Pour encoder un nouveau texte, on les rejoue dans l'ordre de l'apprentissage.

**Le passage à l'échelle.** GPT-2 a appris environ 50 000 jetons, les modèles récents en ont souvent plus de 200 000. Un vocabulaire plus grand raccourcit les textes, mais alourdit la première et la dernière couche.

::: {.minilab titre="n° 1, tokeniser le même message dans cinq langues (30 min)"}
**Question.** Votre facture dépend du nombre de jetons. Un client japonais coûte-t-il plus cher ?

1. Prédisez l'ordre des coûts pour l'anglais, le français, l'allemand, l'arabe et le japonais.
2. Lancez la mesure :

```bash
python3 scripts/conteneur.py ia python3 examples/04/mini-labs/1-langues/compter.py
```

3. Comparez l'ancien tokeniseur `gpt2` et le récent `o200k_base`. Qui a le plus progressé ?
4. Remplacez les messages par une phrase de votre métier.
:::

Résultats, pour le même message d'une ligne :

| Langue | Octets | `gpt2` | `cl100k_base` | `o200k_base` | Coût relatif, le plus récent |
|-----|---|----|-----|-----|-----|
| anglais | 74 | 15 | 15 | 15 | 1,0 |
| français | 85 | 28 | 23 | 19 | 1,3 |
| allemand | 92 | 31 | 25 | 20 | 1,3 |
| arabe | 111 | 64 | 42 | 18 | 1,2 |
| japonais | 102 | 44 | 33 | 21 | 1,4 |

Avec `gpt2`, l'arabe coûtait plus de quatre fois l'anglais. L'écart s'est presque refermé, car les nouveaux tokeniseurs ont appris sur des textes plus variés. *Un seul message par langue* : c'est un exemple, pas une statistique.

::: panne
**Le modèle qui ne sait pas compter les lettres.** Demandez combien de « r » contient « redémarrer ». Le modèle reçoit `red`, `ém`, `arrer` : trois numéros. Il ne voit aucune lettre. Pour ce type de question, donnez-lui un outil, chapitre 08.
:::

## Des jetons aux vecteurs, sans perdre l'ordre

Chaque jeton est un numéro. Le modèle s'en sert pour lire une ligne dans une grande table : l'embedding du jeton. Pour SmolLM2-135M, le petit modèle réel de ce chapitre, la table compte 49 152 lignes de 576 nombres.

**La question.** « Le chien mord l'homme » et « l'homme mord le chien » contiennent les mêmes mots. Le modèle voit-il la différence ?

Avec l'attention seule, non : elle compare des paires de vecteurs, sans regarder leur place. Il faut **ajouter la position**. Trois méthodes se sont succédé :

- **Vecteurs calculés** : le Transformer de 2017 ajoute à chaque jeton un motif de sinus propre à sa place.
- **Vecteurs appris** : une seconde table, une ligne par position. Simple, mais rien n'existe au-delà de la dernière ligne.
- **Rotation**, ou **RoPE** [@su2021rope] : on fait *tourner* les vecteurs d'un angle proportionnel à leur place.

**L'intuition de la rotation.** Deux aiguilles d'horloge. Si vous avancez les deux d'une heure, l'angle entre elles ne change pas. Avec RoPE, le score entre deux mots dépend donc de leur **distance**, pas de leur place dans le document.

```{include="examples/04/exemples-cours/04_positions.py" lignes="5-9"}
```

```text
chien mord homme   sans position [0.5, 0.84, 1.09]   avec rotation [-0.012, 1.09, 1.034]
homme mord chien   sans position [0.5, 0.84, 1.09]   avec rotation [0.44, 1.09, 0.889]
mêmes mots, positions 0 et 1 : score -0.012
mêmes mots, positions 100 et 101 : score -0.012
```

Sans position, les deux phrases donnent les mêmes scores. Avec la rotation, elles se distinguent. Et cent mots plus loin, le même couple garde le même score.

## L'attention, à la main

**La question.** Dans « le serveur redémarre car **il** était saturé », que désigne « il » ? Le vecteur de « il » doit recevoir une information qui se trouve sur « serveur ».

**L'intuition.** Une bibliothèque. Vous arrivez avec une **requête**. Chaque livre porte une étiquette, sa **clé**, et un contenu, sa **valeur**. Vous comparez votre requête aux étiquettes, puis vous repartez avec un mélange des contenus, dosé selon la ressemblance. L'image a une limite : ici, *chaque* livre est aussi un lecteur, et tous lisent en même temps.

![Le calcul d'attention, étape par étape](diagrams/attention.dot){#fig:attention width=100%}

En une formule : $\text{Attention}(Q, K, V) = \text{softmax}\left(QK^\top / \sqrt{d}\right) V$. Déroulons-la.

**À la main, sur trois jetons.** Les vecteurs ont $d = 2$ nombres.

| Jeton | Requête Q | Clé K | Valeur V |
|------|----|----|----|
| le | (1 ; 0) | (1 ; 0) | (1 ; 0) |
| serveur | (0 ; 1) | (0 ; 1) | (0 ; 2) |
| redémarre | (1 ; 1) | (1 ; 1) | (3 ; 1) |

Suivons « redémarre », avec sa requête (1 ; 1).

1. **Comparer.** On multiplie terme à terme, puis on additionne. Avec « le » : 1×1 + 1×0 = 1. Avec « serveur » : 1. Avec lui-même : 2.
2. **Réduire.** On divise par √2 ≈ 1,414 : 0,707 ; 0,707 ; 1,414.
3. **Rendre positif.** On prend l'exponentielle : 2,028 ; 2,028 ; 4,113. La somme vaut 8,169.
4. **Ramener à 1.** On divise par la somme : **0,248 ; 0,248 ; 0,503**. Ce sont les **poids d'attention**.
5. **Mélanger.** 0,248 × (1 ; 0) + 0,248 × (0 ; 2) + 0,503 × (3 ; 1) = **(1,76 ; 1,00)**.

Les étapes 3 et 4 forment la fonction **softmax** : elle transforme des scores quelconques en parts dont la somme vaut 1.

**Pourquoi diviser par √d ?** Avec de longs vecteurs, les produits deviennent grands. L'exponentielle les écrase : un poids vaut presque 1, les autres 0, et l'apprentissage se bloque. La division garde des scores raisonnables.

**Le masque.** Un décodeur apprend à deviner le mot suivant. S'il le voyait, il tricherait. On remplace donc les scores du futur par moins l'infini, dont l'exponentielle vaut 0.

```{include="examples/04/exemples-cours/03_attention.py" lignes="15-23"}
```

```text
le         poids [1.0, 0.0, 0.0]  sortie [1.0, 0.0]
serveur    poids [0.33, 0.67, 0.0]  sortie [0.33, 1.34]
redémarre  poids [0.248, 0.248, 0.503]  sortie [1.759, 1.0]
```

La dernière ligne confirme notre calcul. « Le » ne voit que lui-même : c'est le premier mot.

::: {.minilab titre="n° 2, une attention à trois jetons sur papier (30 min)"}
Même exercice, avec d'autres nombres et sans programme. Les consignes sont dans `examples/04/mini-labs/2-attention/README.md`. Reportez vos résultats dans `depart.py`, puis vérifiez :

```bash
MODULE=depart python3 -m unittest discover -s examples/04/mini-labs/2-attention
```

**Question finale.** Avec le masque, un jeton perd le droit de voir le troisième. Que devient le poids perdu ?
:::

::: reponse
Il est redistribué entre les jetons visibles : la somme vaut toujours 1. Un modèle ne peut pas « ne rien regarder ».
:::

**Plusieurs têtes.** Un seul calcul ne capte qu'un type de relation. On en lance plusieurs en parallèle, chacun avec ses propres matrices : ce sont les **têtes**. SmolLM2-135M en a 9 par couche. Leurs résultats sont mis bout à bout.

**Dans un vrai modèle.** Voici le dernier mot de « The capital of France is », en moyenne sur les 9 têtes :

```text
  couche  1 : The=0.30  capital=0.08  of=0.21  France=0.11  is=0.30
  couche 15 : The=0.65  capital=0.07  of=0.07  France=0.17  is=0.03
  couche 30 : The=0.62  capital=0.04  of=0.03  France=0.06  is=0.25
```

Surprise : le mot le plus regardé est « The », le moins informatif. Le premier jeton sert souvent de « parking » : une tête qui n'a rien à chercher doit bien placer son poids quelque part.

::: attention
**Un poids d'attention n'est pas une explication.** Ces chiffres montrent où l'information circule, pas pourquoi le modèle a répondu ainsi. Méfiez-vous des belles cartes de chaleur présentées comme des preuves.
:::

## Le bloc Transformer

L'attention fait circuler l'information. Il faut aussi la transformer.

![Un bloc Transformer. Le modèle les empile](diagrams/bloc.dot){#fig:bloc width=100%}

- **Attention** : les jetons se parlent.
- **Réflexion** (*feed-forward*) : chaque jeton passe seul dans un petit réseau. C'est là que se trouve la majorité des paramètres.
- **Normalisation** : ramène les nombres à une échelle stable.
- **Raccourci** (*residual*) : on *ajoute* le résultat à l'entrée, au lieu de la remplacer. Chaque couche apporte une retouche. Sans raccourci, un réseau de trente couches apprend très mal.

En code, le bloc tient en deux lignes :

```{include="examples/04/mini-gpt/gpt.py" lignes="40-41"}
```

**Comptons les paramètres à la main.** SmolLM2-135M a 30 couches, des vecteurs de 576 nombres, 9 têtes de requêtes mais 3 seulement de clés et valeurs, et une couche interne de 1 536.

| Partie | Calcul | Résultat |
|--------|------------|-----|
| Table des jetons | 49 152 × 576 | 28 311 552 |
| Attention, par couche | 2 × 576 × 576 + 2 × 576 × 192 | 884 736 |
| Réflexion, par couche | 3 × 576 × 1 536 | 2 654 208 |
| Normes, par couche | 2 × 576 | 1 152 |
| Trente couches | 30 × 3 540 096 | 106 202 880 |
| Dernière norme | 576 | 576 |
| **Total** | | **134 515 008** |

PyTorch compte exactement 134 515 008 paramètres. Il n'y a rien de caché : vous connaissez maintenant toutes les pièces.

**Et les experts ?** Un modèle MoE remplace la réflexion par plusieurs réseaux. Un petit **routeur** en choisit quelques-uns pour chaque jeton. Le calcul baisse, mais **toute** la mémoire reste nécessaire, car le jeton suivant peut choisir d'autres experts.

::: arret
Un modèle annonce « 35 milliards de paramètres, dont 3 actifs ». Quelle taille mémoire prévoyez-vous, à 1 octet par paramètre ?
:::

::: reponse
Au moins 35 Go. Les 3 milliards actifs décrivent la vitesse, pas la mémoire. C'est l'erreur d'achat la plus courante sur ces modèles. Le chapitre 05 fera le calcul complet.
:::

## Apprendre à deviner la suite

**La question.** D'où viennent ces millions de nombres ?

Au départ, ils sont tirés au hasard. L'entraînement répète trois gestes :

1. Montrer un texte et demander le jeton suivant.
2. Mesurer la surprise. Si le modèle donnait la probabilité $p$ au bon jeton, la **perte** vaut $-\ln p$.
3. Corriger légèrement chaque paramètre pour réduire cette perte.

La réponse est dans le texte lui-même : personne n'a besoin d'annoter. C'est pourquoi on peut apprendre sur des milliers de milliards de jetons.

**À la main.** Notre mini-GPT connaît 512 jetons. Au hasard, il donne 1/512 à chacun. Sa perte de départ doit donc valoir ln(512) = **6,24**. S'il part beaucoup plus haut, il y a un bug.

**L'exécution.** Le mini-GPT compte 734 848 paramètres. Il lit 41 721 octets de La Fontaine, sur deux processeurs, en une demi-minute :

```text
hasard pur : perte de 6.24
pas    0  texte appris 6.42  texte jamais vu 6.43    0 s
pas  200  texte appris 3.60  texte jamais vu 4.35   10 s
pas  400  texte appris 2.49  texte jamais vu 4.77   19 s
pas  600  texte appris 1.08  texte jamais vu 5.76   29 s
```

Regardez les deux colonnes. La première baisse toujours : tout semble aller bien. La seconde baisse, puis **remonte** dès le pas 400. Le modèle a cessé d'apprendre le français. Il apprend *ce livre* par cœur. C'est le **surapprentissage**.

::: retenir
On ne juge jamais un modèle sur le texte qui l'a formé. Gardez cette table en tête : elle reviendra dans l'étude de cas, à une tout autre échelle.
:::

Voici ce que produit ce modèle à partir de « Le loup » :

```text
Le loup nous fait la logue,
    Je veux vessouvela les cont de ges
    On pour l'enfantirer la mireilla
```

Les retraits, les virgules et le rythme sont là. Le sens, non. Les grands modèles utilisent la **même** architecture. Ils ont plus de texte, plus de paramètres et plus de temps.

## De la suite de texte à l'assistant

Un modèle fraîchement entraîné *complète*. À « Quelle est la capitale de la France ? », il peut répondre par une deuxième question, comme dans un questionnaire. Notre modèle de base, face à « The capital of France is », propose `the` avant `Paris` :

```text
  ' the'        26.2%
  ' Paris'      9.4%
  ' located'    7.3%
```

Il n'a pas tort : « is the city of… » est une suite plausible. On ne lui a jamais demandé de *répondre*.

![Du modèle de base au modèle raisonneur](diagrams/entrainement.dot){#fig:entrainement width=100%}

- **Pré-entraînement.** Deviner la suite, sur d'énormes corpus. C'est l'étape la plus coûteuse.
- **Apprentissage des consignes** (*instruction tuning*). On montre des dialogues rédigés avec soin.
- **Alignement par préférences.** Des humains comparent deux réponses et désignent la meilleure. Il est plus facile de comparer que de rédiger.
- **Raisonnement.** On récompense le modèle quand le résultat est juste : un calcul exact, un test qui passe.

**Deux façons d'utiliser les préférences.** Le **RLHF** [@ouyang2022instructgpt] entraîne d'abord un second modèle, qui imite le jugement humain, puis s'en sert pour noter le premier. **DPO** [@rafailov2023dpo] supprime cet intermédiaire : il augmente directement l'écart entre la réponse choisie et la réponse rejetée.

```{include="examples/04/exemples-cours/07_preference.py" lignes="12-20"}
```

Les trois colonnes sont une réponse prudente, une commande destructrice et « Je ne sais pas ». On indique seulement que la première vaut mieux que la deuxième :

```text
pas  0  0.33  0.33  0.33
pas 10  0.65  0.10  0.25
pas 20  0.79  0.04  0.17
pas 30  0.85  0.02  0.13
```

Regardez la troisième colonne. Personne n'a critiqué « Je ne sais pas », et sa part a pourtant fondu. L'alignement a des **effets de bord** sur ce qu'on n'a pas étiqueté.

## Choisir le jeton suivant

**La question.** Le modèle rend un score pour chaque jeton. Lequel prendre ?

Prendre le meilleur semble évident. C'est la méthode **gloutonne**. Vous avez vu le résultat au début du chapitre. L'autre voie consiste à **tirer au sort**, en respectant les probabilités. Trois réglages déforment le tirage :

- **Température** : on divise les scores avant le softmax. Sous 1, les favoris se renforcent. Au-dessus, les outsiders remontent.
- **Top-k** : on garde les *k* meilleurs.
- **Top-p** : on garde le plus petit groupe dont le total atteint *p* [@holtzman2019degeneration]. Ce groupe s'adapte : petit quand le modèle est sûr, grand quand il hésite.

**À la main.** Trois scores : 2, 1 et 0. À température 1, les exponentielles valent 7,39 ; 2,72 ; 1. Leur somme est 11,11, d'où 67 %, 24 % et 9 %. À température 0,5, les scores deviennent 4, 2 et 0, et les parts 87 %, 12 % et 2 %. Le classement n'a pas bougé. Seuls les écarts ont changé.

```text
                        redémarrer     arrêter  surveiller   supprimer     chanter
température 1                64.1%       23.6%        8.7%        3.2%        0.4%
température 0,5              86.5%       11.7%        1.6%        0.2%        0.0%
température 2                43.9%       26.6%       16.1%        9.8%        3.6%
top-k 2                      73.1%       26.9%        0.0%        0.0%        0.0%
top-p 0,9                    66.5%       24.5%        9.0%        0.0%        0.0%
```

À température 2, « supprimer » passe de 3 % à 10 %. Si ce mot déclenche une action, la différence compte.

**Avec le vrai modèle**, pour « To restart the web server, you should » :

| Température | Suite obtenue, premier tirage |
|---|----------------------|
| 0,2 | *first check the status of the server. If it is running, you* |
| 0,8 | *create a new file called .htaccess in which to put the relevant* |
| 1,8 | *bookmark «peletelick » furthermore scan OliveDailyPrefixiformaw* |

::: attention
**Température 0 ne veut pas dire « exact ».** Elle veut dire « toujours le favori ». Si le favori est faux, il sera faux à chaque fois. Elle ne garantit pas non plus deux réponses identiques sur un serveur partagé : l'ordre des calculs varie avec la charge, et les arrondis avec lui.
:::

::: arret
Prévoyez, sans calculer : avec top-p à 0,6 sur la première ligne du tableau, combien de mots restent possibles ?
:::

::: reponse
Un seul. « Redémarrer » atteint déjà 64 %, donc le groupe s'arrête à lui. Un top-p bas équivaut à une méthode gloutonne *quand le modèle est sûr de lui*.
:::

## Ne pas tout relire : le cache

**La question.** Pour écrire le centième mot, faut-il refaire tous les calculs des 99 premiers ?

Le passé ne change pas : grâce au masque, un jeton ne dépend jamais de ceux qui le suivent. Ses clés et ses valeurs restent donc valables. On les garde : c'est le **KV cache**.

**À la main.** Un prompt de 100 jetons, 10 jetons à écrire. Sans cache : 100 + 101 + … + 109 = **1 045** jetons calculés. Avec cache : 100, puis 1 à la fois, soit **109**.

| Prompt | Jetons écrits | Sans cache | Avec cache | Rapport |
|---|---|----|----|---|
| 100 | 10 | 1 045 | 109 | 10 |
| 100 | 100 | 14 950 | 199 | 75 |
| 1 000 | 500 | 624 750 | 1 499 | 417 |

::: {.minilab titre="n° 3, mesurer l'effet du cache (30 min)"}
1. Complétez `avec_cache` dans `examples/04/mini-labs/3-cache/depart.py`.
2. Lancez la mesure :

```bash
python3 scripts/conteneur.py ia env MODULE=depart \
  python3 examples/04/mini-labs/3-cache/mesurer.py
```

3. La colonne « même texte » doit afficher `oui`. Un cache qui change la réponse est un bug, pas une optimisation.
4. Le gain mesuré est plus petit que le gain calculé. Pourquoi ?
:::

Mesuré sur deux processeurs, pour 24 jetons écrits :

```text
prompt   sans cache   avec cache   rapport   même texte
    64       2.84 s       0.49 s       5.8          oui
   256       9.09 s       0.75 s      12.1          oui
```

Le calcul prévoyait 21 et 23 fois moins de jetons. Mais un jeton traité seul coûte plus cher que le même jeton traité dans un groupe : la machine calcule mieux par paquets. **Compter les opérations ne remplace pas une mesure.**

**Le prix du cache est la mémoire.** Pour SmolLM2-135M avec 8 192 jetons et 2 octets par nombre : 2 × 30 couches × 3 têtes × 64 nombres × 8 192 × 2 octets = **180 Mio**, pour *une* conversation. Avec 9 têtes de clés et de valeurs, il en faudrait 540. Partager les clés entre plusieurs requêtes s'appelle **GQA** [@ainslie2023gqa] : c'est la raison du « 3 » dans notre calcul de paramètres.

::: retenir
Un appel comporte deux phases. La **lecture** du prompt (*prefill*) est groupée et rapide par jeton. L'**écriture** (*decode*) avance d'un jeton à la fois. Tout le chapitre 05 repose sur cette distinction.
:::

## Pourquoi un modèle invente

**La question.** Un modèle cite un article qui n'existe pas, avec assurance. Est-ce un bug ?

Une **hallucination** est une affirmation fausse mais plausible. Le mécanisme découle de tout ce qui précède : le modèle produit une suite *probable*. Rien, dans le calcul, ne vérifie qu'elle est *vraie*.

Kalai et ses collègues [@kalai2025hallucinate] ajoutent un second argument : nos examens récompensent celui qui devine. Un QCM noté « juste ou faux » donne zéro à « je ne sais pas ». Autant tenter sa chance :

```text
confiance   juste/faux   erreur : -1   erreur : -3    s'abstenir
      10%          0.1*         -0.8          -2.6          0.0
      40%          0.4*         -0.2          -1.4          0.0
      60%          0.6*          0.2*         -0.6          0.0
      90%          0.9*          0.8*          0.6*         0.0
* répondre rapporte plus que se taire
```

Avec le barème « juste ou faux », il faut répondre même à 10 % de confiance. Avec une erreur à −3, il faut être sûr à plus de 75 %.

**Ce qui réduit le risque**, sans jamais l'annuler :

- fournir les documents utiles dans le prompt, chapitres 10 à 12 ;
- donner un outil pour les faits et les calculs, chapitre 08 ;
- accepter « je ne sais pas » et le récompenser dans vos évaluations, chapitre 21 ;
- vérifier par du code tout ce qui peut l'être : une URL, un numéro, une commande.

## Lire un benchmark sans se faire avoir

**La question.** Le modèle A obtient 82 %, le modèle B 80 %. Lequel prenez-vous ?

Avant de choisir, calculez la **marge d'erreur**. Un examen de 100 questions n'est qu'un échantillon. Pour un taux $p$ mesuré sur $n$ questions, la marge à 95 % vaut environ $1{,}96\sqrt{p(1-p)/n}$ :

| Questions | Marge autour de 80 % | Marge autour de 95 % |
|---|-----|-----|
| 100 | ± 7,8 points | ± 4,3 points |
| 500 | ± 3,5 points | ± 1,9 point |
| 1 205 | ± 2,3 points | ± 1,2 point |
| 10 000 | ± 0,8 point | ± 0,4 point |

Sur 100 questions, 82 contre 80 ne dit rien. La [](#fig:choisir) donne les autres questions à poser.

![Que vaut ce score ? Cinq questions avant d'y croire](diagrams/choisir.dot){#fig:choisir width=72%}

**Regardez les notes de bas de page.** La fiche de GLM-5.3 précise qu'un de ses tests utilise un effort de raisonnement maximal, un contexte de 400 000 jetons et jusqu'à 600 tours d'agent, dix heures au plus par tâche. Ce score est honnête, puisque les conditions sont écrites. Il ne prédit pas ce que fera le modèle dans votre assistant, avec une réponse attendue en trois secondes.

**La méthode.** Un classement public sert à *présélectionner* deux ou trois modèles. Ensuite, écrivez trente à cinquante questions tirées de votre vrai travail, que personne n'a publiées, et mesurez vous-même.

# Architecture

Récapitulons ce qui se trouve dans un modèle téléchargé. Il n'y a pas de programme mystérieux : des tables de nombres et quelques fichiers de réglage.

| Fichier | Contenu | À vérifier |
|----------|-----------|----------|
| `config.json` | nombre de couches, de têtes, taille du contexte | l'architecture est-elle connue de votre moteur ? |
| `tokenizer.json` | vocabulaire et fusions | doit venir du *même* modèle |
| `model.safetensors` | les paramètres | le format ne peut pas exécuter de code |
| `generation_config.json` | température et arrêts par défaut | souvent ignorés, donc à relire |
| modèle de conversation (*chat template*) | balises entre utilisateur et assistant | une balise fausse dégrade tout, en silence |

::: attention
D'anciens fichiers de poids utilisent le format *pickle* de Python. Les ouvrir peut **exécuter du code**. Préférez `safetensors`, et refusez l'option `trust_remote_code` pour un modèle que vous n'avez pas relu.
:::

# Workflow complet

**Dossier** : `examples/04/workflows/generation`. Le programme `tracer.py` va de la question à la réponse sans appeler la fonction toute prête `generate`. Un test vérifie que son texte est identique à celui de la bibliothèque.

![De la question à la réponse](diagrams/generation.dot){#fig:generation width=100%}

```bash
python3 scripts/conteneur.py ia python3 examples/04/workflows/generation/tracer.py \
  "A web server is a program that"
```

```text
1. tokeniser    7 jetons
2. vectoriser   un tableau de 7 × 576
3. traverser    30 couches, cache de 7 positions
4. noter        49152 scores, un par jeton du vocabulaire
5. choisir      ' is', probabilité 8.3%
5. choisir      ' used', probabilité 31.9%
5. choisir      ' to', probabilité 83.5%
6. arrêter      après 20 jetons
7. décoder      ' is used to send and receive data from a computer. The data is sent to the computer by a'
   premier jeton : 32 ms, suivants : 17 ms chacun
```

**Nœud 1, tokeniser.** *Entrée* : du texte. *Sortie* : 7 numéros. *Erreur possible* : un tokeniseur d'un autre modèle. Les numéros existent, mais désignent d'autres mots. Le résultat est du charabia, sans message d'erreur. *Reprise* : charger tokeniseur et poids depuis le même dossier.

**Nœud 2, vectoriser.** *Entrée* : 7 numéros. *Sortie* : 7 vecteurs de 576 nombres. *Erreur possible* : un numéro plus grand que la table. Le programme s'arrête, ce qui est préférable.

**Nœud 3, traverser.** *Entrée* : les vecteurs, et le cache s'il existe. *Sortie* : des vecteurs enrichis et un cache allongé. *Erreur possible* : un prompt plus long que le contexte du modèle, ou une mémoire saturée. *Reprise* : raccourcir le prompt, jamais relancer à l'identique.

**Nœud 4, noter.** *Entrée* : le dernier vecteur. *Sortie* : 49 152 scores. Les autres positions ont aussi leurs scores, mais elles ne servent que pendant l'entraînement.

**Nœud 5, choisir.** *Entrée* : les scores et les réglages. *Sortie* : un seul numéro. C'est le **seul** endroit où intervient le hasard :

```{include="examples/04/workflows/generation/tracer.py" lignes="15-25"}
```

**Nœud 6, arrêter.** Trois raisons possibles : le jeton de fin, la limite de longueur, une séquence d'arrêt que vous avez choisie. *Erreur possible* : confondre les deux premières. Une réponse coupée par la limite ressemble à une réponse complète. Lisez toujours la raison d'arrêt, nommée `finish_reason` dans beaucoup d'API.

**Nœud 7, décoder.** *Entrée* : les numéros. *Sortie* : du texte. *Erreur possible* : en flux, un emoji s'étale sur plusieurs jetons. Décodés un par un, ils affichent « � ». *Reprise* : attendre que les octets forment un caractère complet.

::: {.incident titre="Le modèle qui se répète sans fin (30 min)"}
**Alerte.** L'assistant de garde répète la même phrase. Les réponses atteignent toutes la longueur maximale, et la facture monte.

```bash
python3 scripts/conteneur.py ia python3 examples/04/incident/generer.py
```

1. Décrivez le symptôme par un nombre, et pas par « il bégaie ».
2. À quel nœud de la [](#fig:generation) se situe le défaut ?
3. Prédisez l'effet de `--temperature 0.3`, puis de `--temperature 0.8`, puis de `--penalite 1.3`.
4. Lancez `comparer.py`, puis écrivez votre recommandation.
:::

::: reponse
**Le symptôme.** 51 % des groupes de huit jetons ont déjà été vus.

**La cause.** Le nœud 5 prend toujours le favori. Or, plus une phrase est déjà présente, plus elle devient probable. Une boucle s'entretient elle-même.

**Les remèdes, mesurés sur trois tirages :**

```text
réglage                        part de répétition, trois graines
glouton (l'incident)            51%
température 0,3                 29%   52%   55%
température 0,8                  0%    0%    0%
température 0,8 et top-p 0,9    11%    0%    0%
glouton, pénalité 1,1            1%
glouton, pénalité 1,3            0%
```

Le collègue qui voulait *baisser* la température se trompait : à 0,3, la boucle est toujours là. À 0,8, elle disparaît dans cinq tirages sur six.

**Attention à la pénalité.** Elle punit *tout* jeton déjà utilisé, même quand il est nécessaire. Dans du code ou du JSON, les accolades se répètent à raison : une forte pénalité les abîme.

**La vraie protection** est double : un réglage raisonnable, *et* un détecteur de boucle qui coupe la réponse. Le nôtre tient en deux lignes, dans `generer.py`. Et rappelez-vous que ce modèle est minuscule et n'a jamais appris à répondre : un modèle plus capable boucle plus rarement.
:::

# Technologies

**PyTorch** est pratiqué ici : il calcule sur des tableaux de nombres, et trouve seul comment corriger chaque paramètre. **Transformers** charge des modèles existants. **tiktoken** et **Tokenizers** découpent le texte.

<!-- acteurs entrainement : Bibliothèques de modèles et d'entraînement -->

**L'image `ia` du dépôt.** Elle contient PyTorch pour processeur, Transformers, trois tokeniseurs et SmolLM2-135M, à une révision figée. Elle pèse 1,67 Go et fonctionne sans réseau. Ce modèle est volontairement petit : on peut l'ouvrir, le mesurer et le mettre en panne en quelques secondes.

# Référence technique

## Réglages de génération

| Réglage | Effet | Départ raisonnable | Piège |
|--------|---------|------|----------|
| `temperature` | resserre ou aplatit la distribution | 0 à 0,3 pour extraire, 0,7 à 1 pour rédiger | 0 favorise les boucles sur les petits modèles |
| `top_p` | garde un groupe de masse *p* | 0,9 à 1 | bas, il annule l'effet de la température |
| `top_k` | garde *k* candidats | désactivé, ou 40 à 100 | absent de certaines API |
| `max_tokens` | coupe la réponse | toujours l'écrire | compte aussi la réflexion, chez certains fournisseurs |
| `stop` | coupe sur un texte | selon le format | le texte d'arrêt n'est pas rendu |
| `seed` | fixe le tirage | pour les tests | ne garantit rien entre deux versions |
| pénalité de répétition | baisse les jetons déjà vus | 1, soit aucune | abîme le code et le JSON |

Ces départs sont des usages courants, pas des règles. Certaines API de modèles raisonneurs refusent ou ignorent la température : lisez la documentation du modèle appelé. Ne modifiez qu'un réglage à la fois.

## Formules à garder sous la main

| Grandeur | Formule | Exemple |
|--------|-------------|---------|
| Perte au hasard | $\ln(\text{vocabulaire})$ | ln(512) = 6,24 |
| Perplexité | $e^{\text{perte}}$ | perte 1,08 : le modèle hésite entre 3 jetons environ |
| Mémoire des poids | paramètres × octets par paramètre | 135 millions × 2 = 0,27 Go |
| Cache par conversation | 2 × couches × têtes KV × dimension × jetons × octets | 180 Mio pour 8 192 jetons |
| Comparaisons d'attention | jetons² par tête et par couche | 8 192 jetons : 67 millions |
| Marge d'un score | $1{,}96\sqrt{p(1-p)/n}$ | ± 2,3 points pour 1 205 questions |

## Lire `config.json`

| Clé | Sens | SmolLM2-135M |
|-----------|-----------|-----|
| `num_hidden_layers` | nombre de couches | 30 |
| `hidden_size` | taille des vecteurs | 576 |
| `num_attention_heads` | têtes de requêtes | 9 |
| `num_key_value_heads` | têtes de clés et de valeurs, voir GQA | 3 |
| `intermediate_size` | largeur de la réflexion | 1 536 |
| `vocab_size` | taille du vocabulaire | 49 152 |
| `max_position_embeddings` | contexte maximal | 8 192 |
| `num_experts`, `n_routed_experts` | nombre d'experts, si MoE | absent |
| `num_experts_per_tok` | experts actifs par jeton | absent |

## Extraits prêts à copier

Compter des jetons avant d'envoyer un prompt :

```python
import tiktoken
codeur = tiktoken.get_encoding("o200k_base")
print(len(codeur.encode("Le serveur ne répond pas.")))
```

::: attention
Un tokeniseur ne vaut que pour *ses* modèles. Pour connaître le coût réel, lisez le champ `usage` de la réponse de l'API, chapitre 06.
:::

Avancer d'un jeton avec le cache, version Transformers 5.27 :

```{include="examples/04/mini-labs/3-cache/corrige.py" lignes="14-17"}
```

L'argument s'appelait `past_key_values`. La version 5.27 affiche un avertissement et annonce son retrait en 5.40. Beaucoup d'exemples en ligne utilisent encore l'ancien nom.

## Diagnostiquer une sortie étrange

| Ce que vous voyez | Nœud suspect | Vérification |
|-----------|-----|------------|
| Charabia dès le premier mot | 1 | tokeniseur et poids du même dossier ? |
| Mots inventés après un bon début | 5 | température trop haute ? |
| Boucle | 5 | part de répétition, puis réglages |
| Texte coupé net | 6 | raison d'arrêt : longueur ? |
| Le modèle écrit aussi la question suivante | 1 et 6 | modèle de base, ou balises de conversation fausses |
| « � » dans un flux | 7 | octets décodés trop tôt |
| Début du document oublié | 3 | contexte dépassé, texte tronqué ? |
| Faux, mais bien écrit | aucun | ce n'est pas une panne : donnez une source ou un outil |

# Sécurité

- **Fichiers de modèles.** Un modèle téléchargé est un fichier inconnu. Format `safetensors`, révision figée, source identifiée.
- **Licence.** « Poids ouverts » ne veut pas dire « libre ». Lisez la licence avant tout usage commercial. SmolLM2 est sous Apache-2.0.
- **Mémoire du modèle.** Un modèle peut restituer des passages de son entraînement. Notre mini-GPT le montre en petit. N'entraînez jamais sur des données personnelles sans base légale ni nettoyage.
- **Alignement.** C'est une préférence apprise, pas un verrou. Un texte habile peut la contourner, chapitre 23. Les droits d'accès se contrôlent dans votre code.
- **Jetons invisibles.** Des caractères Unicode que l'œil ne voit pas deviennent des jetons que le modèle lit. Nettoyez les textes venus de l'extérieur.

# Coûts et performance

Mesures du 23 décembre 2026, SmolLM2-135M, deux processeurs :

| Opération | Durée |
|--------------|------|
| Lire un prompt de 7 jetons | 32 ms |
| Écrire un jeton, avec cache | 17 ms |
| Écrire 24 jetons après 256, sans cache | 9,09 s |
| La même chose, avec cache | 0,75 s |
| Entraîner le mini-GPT, 600 pas | 29 s |

**Trois conséquences pour vos projets.**

- **La langue compte.** Le même message coûte environ 30 % de plus en français qu'en anglais, dans notre petit essai.
- **La sortie coûte plus que l'entrée.** Un jeton écrit oblige à traverser tout le modèle seul. Demander une réponse courte est souvent la meilleure économie.
- **L'attention complète croît comme le carré.** Doubler le contexte quadruple les comparaisons. D'où l'attention hybride des modèles à un million de jetons.

# Étude de cas

**GSM8k : quand les réponses de l'examen circulent** [@zhang2024gsm1k].

**Contexte.** GSM8k est un examen public de problèmes d'arithmétique, de niveau scolaire, publié en 2021. En juin 2024, les meilleurs modèles dépassent 95 %. Savent-ils raisonner, ou ont-ils déjà vu l'examen ?

**La méthode.** Des chercheurs de Scale AI ont fait rédiger un examen jumeau, **GSM1k** : 1 205 problèmes neufs, écrits sans aucun modèle de langage, et gardés privés. Encore fallait-il prouver que le jumeau n'est pas plus difficile :

1. **Des humains ne les distinguent pas.** Ils devaient trouver l'intrus parmi cinq problèmes : 21,83 % de réussite, contre 20 % au hasard.
2. **Des humains les réussissent autant.** En 15 minutes, 4,07 problèmes résolus en moyenne sur l'ancien, et 4,36 sur le nouveau.
3. **D'anciens modèles aussi.** GPT-2 et GPT-NeoX-20B obtiennent des résultats semblables sur les deux.

**Les résultats.** Certains modèles perdent jusqu'à 8 % sur l'examen neuf. Des familles entières sont touchées, à presque toutes les tailles. Les modèles les plus avancés ne montrent presque aucun écart. Et plus un modèle tend à *réciter* GSM8k, plus son écart est grand ($r^2 = 0{,}36$).

**Les limites, dites par les auteurs.** La contamination n'explique pas tout. Et même les modèles les plus touchés résolvent beaucoup de problèmes neufs : ils ont aussi appris quelque chose. Ajoutons une remarque : l'entreprise qui publie l'étude vend des services de données et d'évaluation.

**Le lien avec votre mini-GPT.** « Texte appris » et « texte jamais vu » : c'est exactement la même expérience.

::: {.cas titre="À vous"}
1. Pourquoi fallait-il garder GSM1k privé ? Que devient-il quand on teste un modèle par l'API de son éditeur ?
2. Avec 1 205 questions, un écart de 2 points sur un seul modèle vous convaincrait-il ?
3. Votre équipe a écrit 40 questions d'évaluation et les a rangées dans un dépôt public. Quel est le risque dans deux ans ?
:::

::: reponse
Un examen public finit dans les corpus d'entraînement. Tester par une API envoie les questions à l'éditeur : les auteurs le reconnaissent, et gardent une réserve de questions jamais envoyées. Deux points ne dépassent pas la marge de ± 2,3 points autour de 80 %. Ce qui convainc, c'est le même écart répété sur toute une famille de modèles. Quant à vos 40 questions, gardez-les privées et renouvelez-en une partie.
:::

# Erreurs classiques

| Erreur | Conséquence | À faire |
|---------|---------|---------|
| Baisser la température contre une boucle | la boucle se renforce | mesurer, remonter la température ou pénaliser |
| Croire que température 0 rend exact | une erreur stable passe pour une vérité | vérifier avec une source ou un outil |
| Compter les mots pour estimer le coût | jusqu'à 40 % d'écart entre deux langues dans notre essai | compter les jetons avec le bon tokeniseur |
| Mélanger tokeniseur et poids | charabia sans erreur | un seul dossier, une seule révision |
| Juger un MoE par ses paramètres actifs | mémoire insuffisante | prévoir la mémoire du total |
| Expliquer une réponse par une carte d'attention | fausse preuve | tester en modifiant l'entrée |
| Choisir sur 2 points d'écart | décision au hasard | calculer la marge, puis tester chez soi |
| Suivre la seule perte d'entraînement | surapprentissage invisible | garder des textes jamais vus |

# Synthèse

- Un modèle de langage **devine le jeton suivant**. Tout le reste en découle.
- Le texte devient des **jetons**, puis des **vecteurs** auxquels on ajoute la **position**.
- L'**attention** fait circuler l'information : comparer, réduire, softmax, mélanger. Le **masque** cache le futur.
- On **pré-entraîne** pour compléter, puis on apprend à **suivre une consigne** et à respecter des **préférences**.
- **Température, top-k et top-p** déforment la même distribution. Aucun ne rend vrai.
- Le **cache** échange de la mémoire contre du temps.
- Une **hallucination** n'est pas un bug : le calcul vise le probable, pas le vrai.
- Un **benchmark** sert à présélectionner. Vos questions servent à choisir.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Attention Is All You Need : <https://arxiv.org/abs/1706.03762>
- L'arbre d'origine, Yang et al. : <https://arxiv.org/abs/2304.13712>
- RoFormer, positions par rotation : <https://arxiv.org/abs/2104.09864>
- DPO : <https://arxiv.org/abs/2305.18290>
- GSM1k : <https://arxiv.org/abs/2405.00332>
- PyTorch, documentation : <https://docs.pytorch.org/docs/stable/index.html>
- Transformers, stratégies de génération : <https://huggingface.co/docs/transformers/generation_strategies>
- SmolLM2-135M : <https://huggingface.co/HuggingFaceTB/SmolLM2-135M>
- DeepSeek-V4-Pro : <https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro>
- Kimi K3 : <https://huggingface.co/moonshotai/Kimi-K3>
- GLM-5.3 : <https://huggingface.co/zai-org/GLM-5.3>
- Qwen4-35B-A3B : <https://huggingface.co/Qwen/Qwen4-35B-A3B>
- DiffusionGemma : <https://huggingface.co/google/diffusiongemma-26B-A4B-it>
- Tokeniseur tiktoken : <https://github.com/openai/tiktoken>
