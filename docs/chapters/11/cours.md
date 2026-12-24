# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 10 h encadrées (cours 3 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitre 10, algèbre linéaire |
| Chapitres liés | 04 (vecteurs), 10 (fragments), 12 (RAG), 21 (évaluation) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les familles de recherche | Tableau forces et limites complété |
| Expliquer | Expliquer le parcours d'un graphe HNSW | Déroulé à la main sur huit points |
| Développer | Développer une recherche exacte puis hybride | Résultats identiques à la référence |
| Diagnostiquer | Diagnostiquer un rappel insuffisant | Paramètre d'index fautif identifié |
| Concevoir | Choisir une base vectorielle | Décision fondée sur mesures et contraintes |

# Le problème

Le chapitre 10 vous a laissé 48 fragments propres. Ajoutons-y un catalogue de 60 pièces détachées. Deux personnes ouvrent le moteur de recherche interne :

- l'une tape : « Je me suis trompé plusieurs fois de code et je ne peux plus entrer » ;
- l'autre tape : « AX-4411-A ».

La première ne sait pas que le document parle de « compte verrouillé ». Aucun mot en commun. Un moteur classique ne trouve rien. La seconde connaît la référence exacte, à la lettre près. Un moteur « intelligent » lui propose AX-4412-A, qui lui ressemble tant.

Deux personnes raisonnables, deux échecs opposés. Et une troisième question, plus discrète : sur dix millions de fragments, comment répondre en quelques millisecondes ?

**La question de ce chapitre** : comment retrouver le bon passage, qu'on le demande par ses mots ou par son sens, sans tout relire à chaque fois ?

::: attention
**Conditions des mesures.** Qdrant 1.21.0, FAISS 1.16.1, Sentence Transformers 6.3.0, modèles BGE-M3, multilingual-e5-small et BGE-reranker-v2-m3, sur processeur (i7-1360P), le 24 décembre 2026. La qualité est mesurée sur 108 fragments et 60 questions écrites pour ce cours : c'est assez pour comprendre, trop peu pour classer des modèles. Les index sont mesurés sur 100 000 phrases réelles de Tatoeba (CC BY 2.0 FR).
:::

# Concepts

Il existe deux bibliothécaires. Le premier tient un fichier de mots : donnez-lui « AX-4411-A », il sort la bonne fiche sans réfléchir. Le second a lu tous les livres : racontez-lui votre problème, il voit de quoi vous parlez. Le premier ne comprend rien, le second confond les références. **On les fait travailler ensemble.**

![Deux recherches, une fusion, et un juge pour finir](diagrams/chaine.dot){#fig:chaine width=100%}

## Mesurer avant de choisir

On ne peut pas comparer deux moteurs sans questions dont on connaît la réponse. Il nous en faut une petite liste, écrite à la main. La nôtre a trois genres, de 20 questions chacun :

| Genre | Exemple |
|------|----------------|
| mots | « Combien de temps un compte reste-t-il verrouillé ? » |
| sens | « Quelqu'un m'écrit pour obtenir mes identifiants » |
| référence | « Délai de livraison de SW-4632-C » |

Trois mesures suffisent pour commencer.

- **Le succès dans les cinq premiers** : la bonne réponse est-elle visible sans faire défiler ?
- **Le rang réciproque moyen**, ou **MRR**. Bonne réponse en tête : 1. En deuxième : 1/2. En cinquième : 1/5. Absente : 0. On fait la moyenne.
- **Le rappel** : quelle part des bonnes réponses a-t-on retrouvée ?

::: arret
Trois questions. La bonne réponse arrive en tête, puis quatrième, puis jamais. Quel est le MRR ?
:::

::: reponse
$(1 + 1/4 + 0) / 3 \approx 0{,}42$. Remarquez la sévérité : passer de la première à la deuxième place coûte autant que de passer de la deuxième à l'oubli.
:::

Gardez les genres **séparés**. Une moyenne générale cache presque toujours le genre qui souffre. L'incident de ce chapitre en est la preuve.

## Représenter le sens

### Du texte à un point

**La question.** Comment une machine saurait-elle que « volé » et « dérobé » disent la même chose ?

**L'intuition.** Placez tous les textes sur une carte immense. Ceux qui parlent de la même chose sont voisins. Chercher, c'est poser la question sur la carte et regarder autour. Un **embedding** est la position d'un texte sur cette carte : une liste de nombres, 1 024 pour BGE-M3.

![Nos 108 fragments vus par Qdrant : quatre îlots pour les quatre gammes de pièces, un nuage pour les documents. Capture du cours, 24 décembre 2026](images/carte.png){#fig:carte width=44%}

Observez [](#fig:carte). Personne n'a dit à la machine qu'il existait quatre gammes. Attention tout de même : passer de 1 024 dimensions à 2 déforme. Regardez les groupes, pas les distances entre les groupes.

**Le mécanisme.** Le modèle est un encodeur, vu au chapitre 04. Il lit le texte, produit un vecteur par jeton, puis les résume en un seul. On l'entraîne avec des paires : une question et sa réponse doivent se rapprocher, une question et un texte pris au hasard s'éloigner. Sentence-BERT a rendu cette idée pratique en 2019 [@reimers2019sbert].

### Comparer deux vecteurs

Trois calculs sont courants. Faisons-les à la main avec la question (3 ; 1) :

```text
                      produit  cosinus distance
court, bon sujet         2.00     1.00     2.53
long, sujet voisin      20.00     0.89     4.47
moyen, autre sujet       4.50     0.47     3.20
```

Le **produit scalaire** multiplie et additionne : $3 \times 0{,}6 + 1 \times 0{,}2 = 2$. Il préfère le vecteur *long*. Le **cosinus** divise ensuite par les deux longueurs : il ne regarde que la **direction**.

$$\cos(a, b) = \frac{a \cdot b}{\lVert a \rVert \, \lVert b \rVert}$$

Que faire en pratique ? Diviser chaque vecteur par sa longueur, une fois pour toutes, à l'indexation. Le produit scalaire et le cosinus deviennent alors le même nombre, et la distance donne le même ordre. C'est ce qu'on appelle **normaliser**.

::: {.minilab titre="Cosinus contre produit scalaire (30 min)"}
**Dossier** : `examples/11/mini-labs/2-cosinus`. Le code fourni classe toujours le long rapport en tête. Corrigez le classement, puis préparez les vecteurs pour qu'un simple produit scalaire suffise.

**Vérifiez.** Que se passe-t-il si vous multipliez la question par 100 ? Et un seul des textes ?
:::

::: reponse
Rien ne change dans les deux cas avec le cosinus. Avec le produit, multiplier la question ne change pas l'ordre, mais multiplier un texte le fait gagner. Voilà pourquoi un vecteur oublié à la normalisation remonte dans tous les résultats.
:::

### Ce que la carte voit mal

Voici nos 60 questions avec deux modèles. Chaque case donne « en tête / dans les cinq premiers », sur 20 :

| Recherche exacte par le sens | Mots | Sens | Référence |
|-------------|------|------|------|
| BGE-M3 | 20 / 20 | 16 / 19 | 18 / 20 |
| multilingual-e5-small | 20 / 20 | 9 / 14 | **13** / 18 |

: Le petit modèle confond les références {#tbl:modeles}

Pour un modèle, « AX-4411-A » n'a pas de sens. C'est une suite de morceaux presque identique à « AX-4412-A ». Les deux points se touchent sur la carte. Le grand modèle s'en sort mieux, sans être sûr : deux références sur vingt ne sont pas en tête.

La **négation** pose le même genre de problème. « avec pavé numérique » et « sans pavé numérique » partagent tous leurs mots sauf un : attendez-vous à des vecteurs proches.

### Choisir un modèle

| Question à se poser | BGE-M3 | multilingual-e5-small |
|------------|---------|---------|
| Votre langue ? | plus de 100 | une centaine |
| Nombres par vecteur | 1 024 | 384 |
| Longueur lue, en jetons | 8 192 | 512 |
| Consigne à ajouter | aucune | `query: ` ou `passage: ` |
| Licence | MIT | MIT |

Le surplus est coupé **sans avertissement** : au-delà de 512 jetons, la fin d'un fragment n'existe pas pour E5. La carte du modèle indique aussi s'il faut un préfixe. Sur nos données, l'oublier n'a presque rien changé pour E5 ; sur les vôtres, mesurez. Le classement public MTEB [@muennighoff2022mteb] sert à choisir trois candidats, pas un gagnant.

::: attention
**Un index appartient à un modèle.** Les vecteurs de deux modèles ne vivent pas sur la même carte. Changer de modèle, même pour une version mineure, oblige à tout recalculer. Notez le modèle et sa révision dans le nom de l'index.
:::

## Chercher par les mots

### L'index inversé

**L'intuition.** L'index à la fin d'un livre : pour chaque mot, les pages où il se trouve. On ne relit pas le livre, on ouvre la bonne ligne. C'est un **index inversé**.

Tout dépend alors de ce qu'on appelle un mot. Nos solutions mettent en minuscules, retirent les accents et gardent les suites de lettres et de chiffres. « AX-4411-A » devient `ax`, `4411`, `a`. La **même** fonction doit traiter les documents et la question. Sinon, le mot existe des deux côtés, et ne se rencontre jamais.

### BM25 à la main

Trois documents : A « le disque du serveur est plein », B « le serveur le plus ancien », C « le disque dur externe ». La question : « le disque plein ». BM25 [@robertson2009bm25] applique trois idées de bon sens.

1. **Un mot rare compte plus.** « plein » n'est que dans un document : rareté 0,981. « le » est partout : 0,134.
2. **Répéter rapporte de moins en moins.** Une fois : 1. Cinq fois : 1,77. Cent fois : 2,17. Plafond : 2,2.
3. **Un long document a moins de mérite** à contenir le mot.

$$\text{score} = \sum_{\text{mots}} \underbrace{\ln\left(1 + \frac{N - n + 0{,}5}{n + 0{,}5}\right)}_{\text{rareté}} \times \frac{f \,(k_1 + 1)}{f + k_1 \left(1 - b + b \, \frac{L}{\overline{L}}\right)}$$

$N$ est le nombre de documents, $n$ ceux qui contiennent le mot, $f$ le nombre de fois où il apparaît, $L$ la longueur du document et $\overline{L}$ la longueur moyenne. Les valeurs habituelles sont $k_1 = 1{,}2$ et $b = 0{,}75$.

```text
« plein » : dans 1 document(s), rareté 0.981
    A : présent 1 fois, apporte 0.907
scores : {'A': 1.465, 'C': 0.657, 'B': 0.184}
```

::: {.minilab titre="BM25 sur trois documents (30 min)"}
**Dossier** : `examples/11/mini-labs/1-bm25`. Calculez d'abord au crayon les scores de « serveur lent » sur trois documents. Complétez ensuite `rarete` et `score`.

**Cherchez l'erreur** : que donne votre code si la question répète deux fois le même mot ?
:::

::: reponse
0,499, puis 1,299, puis 0. Le mot « serveur » est dans deux documents sur trois, « lent » dans un seul : c'est lui qui décide. Notre convention est de compter une seule fois un mot répété dans la question. D'autres moteurs le comptent deux fois : comparez toujours les conventions avant de comparer les scores.
:::

### Un vecteur creux

On peut voir BM25 comme un vecteur, lui aussi. Une case par mot du vocabulaire, et presque toutes à zéro. C'est un vecteur **creux**, par opposition aux embeddings, qui sont **denses**. L'intérêt est pratique : une base vectorielle peut stocker les deux côte à côte. Des modèles comme SPLADE, ou la sortie creuse de BGE-M3 [@chen2024bgem3], vont plus loin : ils ajoutent des mots voisins absents du texte.

**Le bilan.** BM25 trouve les 20 références, toutes en tête. Sur les questions posées avec d'autres mots, il n'en met que 5 en tête sur 20.

## Aller vite : les index approchés

### Le point de départ : tout comparer

Comparer la question à *chaque* vecteur donne toujours la bonne réponse. C'est la recherche **exacte**. Est-ce si lent ? Sur 100 000 vecteurs de 384 nombres et un seul cœur : 6 millisecondes.

**Règle pratique** : en dessous de quelques dizaines de milliers de vecteurs, n'utilisez pas d'index approché. Vous n'avez rien à régler et rien à perdre. Le coût grandit avec le nombre : à dix millions, comptez cent fois plus.

Au-delà, on accepte de rater quelques voisins pour aller plus vite. On mesure la perte par le **rappel de l'index** : parmi les dix vrais voisins, combien l'index en a-t-il rendus ? Ne le confondez pas avec la qualité de la réponse. Un index parfait rend fidèlement les erreurs du modèle.

### HNSW : prendre l'autoroute, puis les rues

**La question.** Vous cherchez une maison dans un pays inconnu. Lirez-vous le nom de toutes les rues ?

**L'intuition.** Non. L'autoroute d'abord, puis la nationale, puis la rue. À chaque carrefour, vous prenez la direction qui rapproche. **HNSW** [@malkov2016hnsw] fait pareil : chaque vecteur est relié à quelques voisins, et quelques vecteurs tirés au sort ont aussi des liens à longue distance, à l'étage.

![Le graphe de 03_hnsw.py : trois points à l'étage, huit au rez-de-chaussée](diagrams/hnsw.dot){#fig:hnsw width=76%}

Déroulons à la main. La question est en (1 ; 6). Son vrai voisin est B, à 2,24. On entre toujours par A.

```text
question (1, 6), ef = 1, départ A
  étage 1 : visite A (5.00), retient H 3.61
  étage 1 : visite H (3.61), retient H 3.61
  étage 0 : visite H (3.61), retient H 3.61
  réponse H, exacte B, 3 points comparés au rez-de-chaussée
```

À l'étage, H est plus proche que A : on y va. On descend. Les voisins de H sont D et F, tous deux plus loin que H. On s'arrête. **Et on se trompe.** H est un cul-de-sac : pour atteindre B, il fallait accepter de s'éloigner un instant, en passant par D.

Le paramètre `ef` corrige cela. C'est le nombre de pistes que l'on garde ouvertes. Avec `ef = 2` :

```text
  étage 0 : visite H (3.61), retient H 3.61, D 4.00
  étage 0 : visite D (4.00), retient B 2.24, H 3.61
  étage 0 : visite B (2.24), retient B 2.24, H 3.61
  réponse B, exacte B, 7 points comparés au rez-de-chaussée
```

::: question
Pourquoi ne pas mettre `ef` très grand, une fois pour toutes ? Parce qu'à la limite on visite tout : on est revenu à la recherche exacte, en plus lent.
:::

La boucle entière tient en quelques lignes. Lisez surtout la condition d'arrêt :

```{include="examples/11/exemples-cours/03_hnsw.py" lignes="17-25"}
```

### Les trois réglages

| Réglage | Ce qu'il change | Quand le modifier |
|-------|------------|------------|
| `m` | liens par point : mémoire et qualité | à la construction, il faut tout refaire |
| `ef_construct` | soin apporté au choix des liens | à la construction |
| `ef` | pistes gardées pendant la recherche | **à chaque requête** |

Voici ce que cela donne sur 100 000 phrases réelles, dix voisins, un seul cœur :

| Index | Rappel | Médiane | Construction | Taille |
|---------|------|------|------|------|
| exact | 1,000 | 6,02 ms | 0,1 s | 154 Mo |
| HNSW, m = 8, ef = 10 | **0,683** | 0,03 ms | 4,2 s | 162 Mo |
| HNSW, m = 8, ef = 100 | 0,948 | 0,14 ms | | |
| HNSW, m = 16, ef = 10 | 0,789 | 0,04 ms | 6,0 s | 168 Mo |
| HNSW, m = 16, ef = 32 | 0,927 | 0,08 ms | | |
| HNSW, m = 16, ef = 100 | **0,984** | 0,20 ms | | |
| HNSW, m = 16, ef = 300 | 0,997 | 0,57 ms | | |
| HNSW, m = 32, ef = 100 | 0,989 | 0,25 ms | 7,3 s | 181 Mo |

: Rappel et latence, mesurés avec FAISS {#tbl:courbe}

Trente fois plus rapide que l'exact, pour 1,6 % de voisins perdus. Remarquez la forme de la courbe : de 0,79 à 0,98, on paie 0,16 ms. De 0,984 à 0,997, on paie plus du double. **Les derniers points de rappel sont les plus chers.**

::: arret
Votre rappel est de 0,80. Vous ne pouvez pas reconstruire l'index avant dimanche. Que faites-vous ce soir ?
:::

::: reponse
Vous augmentez `ef`, car il se choisit à chaque requête. `m` et `ef_construct` attendront dimanche, si `ef` ne suffit pas.
:::

### IVF : ranger par quartiers

Autre idée : regrouper les vecteurs en quartiers, puis ne visiter que les plus proches. C'est **IVF**, pour *fichier inversé*. Le réglage est le nombre de quartiers visités. Le défaut est naturel : le bon voisin habite parfois juste de l'autre côté de la rue.

| Quartiers visités, sur 400 | 1 | 4 | 16 | 64 |
|---|---|---|---|---|
| Rappel | 0,404 | 0,662 | 0,849 | 0,955 |
| Médiane | 0,03 ms | 0,09 ms | 0,28 ms | 1,05 ms |

Ici, HNSW gagne nettement. IVF garde ses avantages : il se construit en 2,3 s, ne stocke aucun lien, et se combine bien avec la compression. Il doit cependant être **entraîné** sur vos données. Si elles changent beaucoup, les quartiers vieillissent.

### Garder moins de bits

Un vecteur de BGE-M3 occupe 4 096 octets. Un million de vecteurs : 4 Go de mémoire. La **quantification**, vue au chapitre 05 pour les modèles, s'applique aussi ici :

```text
format                          octets par vecteur   rappel à 5
flottants de 32 bits                          4096         1.00
entiers de 8 bits                             1024         1.00
un bit                                         128         0.68
un bit, 20 recalculés                   128 + 4096         0.97
```

La dernière ligne est la recette à retenir. On cherche vite avec un seul bit par nombre, on garde 20 candidats, puis on les recalcule avec les vrais vecteurs lus sur disque. Ces chiffres viennent de nos 108 fragments : refaites la mesure sur les vôtres.

### Le piège des filtres

**La question.** Paul ne doit voir que les documents de son équipe. Où place-t-on ce contrôle ?

La tentation : chercher les dix meilleurs, puis retirer ceux qu'il ne peut pas voir. Mesurons dans Qdrant, sur 100 000 phrases réparties en groupes :

| Le groupe pèse | Filtrer **après** : réponses reçues | Filtrer **pendant** : reçues | Rappel pendant |
|--------|--------|--------|--------|
| 10 % | 0,9 sur 10 | 10 | 1,00 |
| 1 % | 0,1 sur 10 | 10 | 1,00 |
| 0,1 % | 0 sur 10 | 10 | 1,00 |

Après coup, il ne reste presque rien. Le filtre doit donc entrer *dans* la recherche. Qdrant ajoute des liens entre les points d'une même valeur, à une condition : **l'index du champ filtré doit être créé avant d'envoyer les points**. Si le groupe est petit, il abandonne le graphe et compare tout le groupe : c'est exact, et rapide.

## Fusionner et reclasser

### On n'additionne pas des choux et des carottes

BM25 donne 14,2. Le cosinus donne 0,71. Si l'on additionne, BM25 décide seul. Et ses scores changent d'échelle à chaque question.

La **fusion par rangs réciproques**, ou **RRF** [@cormack2009rrf], oublie les scores et ne garde que les places. Chaque liste donne $1/(k + \text{rang})$ points à ses documents, et on additionne.

```text
somme des scores       S 14.6000  R 6.7800  T 5.8000  P 0.7100
RRF, k = 60            R 0.0320   S 0.0318  P 0.0164  Q 0.0161
RRF, k = 1             S 0.6667   R 0.5833  P 0.5000  Q 0.3333
```

R est troisième et deuxième. S est cinquième et premier. Avec $k = 60$, R gagne : être bien placé partout vaut mieux qu'une seule victoire. Avec $k = 1$, la première place pèse si lourd que S l'emporte.

::: attention
**Même nom, autre réglage.** L'article d'origine utilise $k = 60$ et compte les rangs à partir de 1. Qdrant utilise par défaut $k = 2$ et compte à partir de 0. Pour retrouver la formule habituelle, écrivez $k = 61$.
:::

### L'hybride n'est pas magique

Voici le résultat le plus instructif du chapitre :

| Recherche | Mots | Sens | Référence | MRR |
|-------------|------|------|------|------|
| Par les mots, BM25 | 17 / 20 | 5 / 10 | **20** / 20 | 0,75 |
| Par le sens, BGE-M3 | 20 / 20 | **16** / 19 | 18 / 20 | 0,93 |
| Hybride, RRF k = 60 | 20 / 20 | 10 / 14 | **20** / 20 | 0,86 |
| Hybride, puis 20 reclassés | 20 / 20 | 15 / 18 | **20** / 20 | **0,94** |

: En tête / dans les cinq premiers, sur 20 questions {#tbl:hybride}

L'hybride répare les références. Mais il **abîme** les questions de sens : de 16 à 10. Pourquoi ? Sur « Je me suis trompé plusieurs fois de code », BM25 propose des fragments qui contiennent « je », « plusieurs » et « de ». Son avis ne vaut rien, et RRF lui donne la moitié des voix.

Nous avons essayé de retirer les mots vides, puis de baisser le poids de BM25. Le MRR reste entre 0,86 et 0,89 : cela aide peu ici. Ce qui marche, c'est de faire **relire** les candidats.

### Trois façons de comparer une question et un texte

![Du plus rapide au plus précis](diagrams/encodeurs.dot){#fig:encodeurs width=100%}

**Un vecteur par texte**, aussi appelé *bi-encodeur*. Le texte est encodé à l'avance, sans connaître la question. Très rapide, un peu flou.

**Un vecteur par mot**, ou *interaction tardive*. ColBERT [@khattab2020colbert] garde un vecteur par jeton. Chaque mot de la question cherche son meilleur correspondant dans le texte, et l'on additionne :

```text
un seul sujet flou : un vecteur 1.00, un vecteur par mot :
    « disque » trouve « bureau » (0.77)
    « prix » trouve « matin » (0.71)
    total 1.48
les deux sujets précis : un vecteur 0.97, un vecteur par mot :
    « disque » trouve « disque » (1.00)
    « prix » trouve « facture » (0.99)
    total 1.99
```

La moyenne se laisse tromper par un texte tiède. Le détail par mot, non. Le prix : des dizaines de vecteurs par fragment, donc beaucoup plus de mémoire.

**La lecture conjointe**, ou *cross-encodeur*. Le modèle lit la question et le texte **ensemble**, et rend une note. C'est le plus juste. Mais rien ne se prépare à l'avance : une lecture complète par candidat. On le réserve aux quelques dizaines de fragments retenus. C'est le **reranking**.

::: {.minilab titre="Ajouter un reranker et mesurer (30 min)"}
**Dossier** : `examples/11/mini-labs/3-reranker`. Les notes de BGE-reranker-v2-m3 sont déjà calculées, pour les 20 questions de sens. Écrivez `reclasser` et `mesurer`, puis comparez 0, 5, 10 et 20 candidats.

**Décidez** : combien de candidats feriez-vous relire en production ?
:::

::: reponse
```text
reclassés  en tête  dans les 5   MRR
        0       10          14  0.59
        5       13          14  0.68
       10       15          17  0.81
       20       15          18  0.81
```

Reclasser 5 candidats ne peut pas faire entrer un sixième : la colonne « dans les 5 » ne bouge pas. Dix suffisent presque ici. Sur notre processeur, 5 fragments demandent environ 2 s, et 20 environ 10 s : ce n'est tenable qu'avec une carte graphique ou un modèle plus petit.
:::

Le reranker n'est pas infaillible. Sur « Bloquer un créneau pour se retrouver à plusieurs », il a envoyé la bonne réponse de la première à la **vingtième** place.

# Architecture

| Pièce | Responsabilité | Où dans l'atelier |
|---------|-------------|---------|
| Découpeur de mots | mêmes règles pour textes et questions | `mots` |
| Index inversé | mot vers fragments | `index` |
| Encodeur | texte vers vecteur, un seul modèle chargé | service `encodeur` |
| Index vectoriel | voisins, avec filtres | `exacte`, puis Qdrant |
| Fusion | rangs vers classement unique | `hybride` |
| Reranker | relire les derniers candidats | service `encodeur` |

: Les pièces d'une recherche hybride {#tbl:pieces}

**Du plus large au plus fin.** Chaque étape coûte plus cher par fragment, et en voit moins. L'index parcourt des milliers de fragments, chaque liste en garde 20, la fusion en rend 10, le reranker les relit, et cinq seulement sortent.

![Une question traverse les quatre services](diagrams/requete.puml){#fig:requete width=74%}

**L'index est jetable.** La vérité est dans les fragments du chapitre 10. L'index se reconstruit. Ne sauvegardez pas l'index à la place des fragments.

**Le nom de l'index porte sa version** : modèle, révision, règle de découpage en mots. On construit le nouveau à côté, on le mesure, puis on déplace l'**alias**, le nom que l'application utilise. En cas de regret, on le remet.

**Dans le fil rouge.** L'incrément 11 ajoute `qdrant`, `encodeur`, `indexeur` et `recherche`. Le jeton de l'appelant fixe les équipes visibles.

# Workflow complet

**Dossier** : `examples/11/workflows/recherche`. Qdrant garde les vecteurs, un service charge les deux modèles, une API répond. Rien n'est téléchargé pendant l'exécution.

![Neuf nœuds : l'indexation en haut, la recherche en bas](diagrams/workflow.dot){#fig:workflow width=100%}

```bash
make images                     # une fois : l'image de recherche pèse 2 Go
docker run --rm -i -v cursus-modeles:/modeles cursus-ia/recherche:1 \
  python3 - < examples/11/mesures/telecharger.py      # une fois : 4,8 Go
cd examples/11/workflows/recherche
cp .env.example .env            # puis remplacez les valeurs
docker compose up -d --build --wait
python3 essai.py                # environ deux minutes
```

**Nœud 1, comparer.** *Entrée* : les fragments. *Sortie* : ceux qui ont changé, ceux qui ont disparu. Une empreinte du contenu est rangée avec chaque point. *Erreur possible* : le fichier des fragments est vide. *Reprise* : aucune ici ; ajoutez un seuil d'alerte, sinon tout serait supprimé.

**Nœud 2, encoder les fragments.** *Sortie* : un vecteur dense par le modèle, un vecteur creux par notre code. *Condition* : par lots de 32. *Erreur possible* : l'encodeur ne répond pas. *Reprise* : relancer ; les lots déjà écrits ne seront pas refaits.

**Nœud 3, écrire.** *Condition* : les index de filtres existent avant le premier point. L'identifiant vient du fragment, donc réécrire remplace.

**Nœud 4, publier.** L'alias `fragments` désigne la collection. *Erreur possible* : arrêt avant ce nœud. *Reprise* : le service interroge toujours l'ancienne.

**Nœud 5, vérifier le jeton.** *Sortie* : la liste des équipes. Elle vient du **jeton**, jamais de la requête. *Erreur possible* : jeton inconnu. *Reprise* : refus 401, sans détail.

**Nœud 6, encoder la question.** *Condition* : 5 secondes au plus. *Erreur possible* : l'encodeur est tombé. *Reprise* : continuer par les mots seulement, et le **dire** dans la réponse.

**Nœud 7, chercher et fusionner.** Une seule requête à Qdrant pour les deux listes, avec le filtre dans chacune.

```{include="examples/11/workflows/recherche/recherche.py" lignes="44-48"}
```

**Nœud 8, reclasser.** *Condition* : seulement si l'appelant le demande. *Erreur possible* : trop lent. *Reprise* : garder l'ordre de la fusion.

**Nœud 9, répondre.** Cinq fragments, la durée de chaque étape et la liste des services absents.

### Ce que l'essai révèle

```text
1. Premier passage, puis second : rien à refaire
  indexeur : {'encodes': 108, 'retires': 0, 'total': 108, 'secondes': 31.7}
  indexeur : {'encodes': 0, 'retires': 0, 'total': 108, 'secondes': 0.0}
2. « Je me suis trompé plusieurs fois de code et je ne peux plus entrer »
     ['Téléphone perdu', 'Problèmes fréquents']  {'encoder': 153, 'chercher': 4}
     ['Compte verrouillé', 'Téléphone perdu']  {…, 'reclasser': 5077}
5. L'encodeur tombe : la recherche par mots continue
  « AX-4411-A »
     ['Onduleur : Onduleur 1 000 VA, référence AX-4411-A…']  ['sens']
```

**La base n'est pas le goulot.** Qdrant répond en 4 ms. Encoder la question en prend 40 fois plus, et reclasser mille fois plus. Avant de régler HNSW, regardez où passe le temps.

**Une recherche rend toujours quelque chose.** Le support, qui n'a pas droit au catalogue, demande AX-4411-A. Il reçoit « Vol » et « Téléphone perdu ». Aucune fuite, mais aucun rapport. Les plus proches voisins existent toujours, même s'ils sont loin. Le chapitre 12 traitera ce point : savoir dire « je n'ai pas trouvé ».

# Technologies

<!-- acteurs base-vectorielle : Bases et bibliothèques vectorielles -->

<!-- acteurs moteur-recherche : Moteurs de recherche -->

<!-- acteurs embedding : Modèles et outils d'embeddings -->

<!-- acteurs reranking : Reranking et interaction tardive -->

**Comment choisir ?** Partez de ce que vous avez déjà, pas d'un comparatif.

![Quatre questions avant d'installer une base](diagrams/choix.dot){#fig:choix width=70%}

| Votre situation | Un choix raisonnable |
|----------|----------|
| Moins de 50 000 fragments, un seul programme | recherche exacte, en mémoire ou avec FAISS |
| PostgreSQL déjà en place | pgvector : une seule sauvegarde, vraies jointures |
| Elasticsearch ou OpenSearch déjà en place | leur recherche vectorielle, avec BM25 à côté |
| Filtres nombreux, hybride, service dédié | Qdrant ou Weaviate |
| Milliards de vecteurs, équipe dédiée | Milvus en mode distribué |
| Prototype local en Python | Chroma |

Deux limites à connaître avant de décider. pgvector n'indexe un type `vector` que jusqu'à 2 000 dimensions ; au-delà, son type `halfvec` va jusqu'à 4 000. FAISS est une bibliothèque : ni serveur, ni droits, ni sauvegarde.

# Référence technique

Cinq aide-mémoire, à garder ouverts pendant l'atelier : les familles de recherche, les réglages, le calcul de la mémoire, l'API de Qdrant et le diagnostic.

## Familles de recherche

Aucune famille ne gagne partout. Lisez la colonne des limites en premier : c'est elle qui vous dira quoi ajouter à côté.

| Famille | Force | Limite |
|---------|-----------|-----------|
| Lexicale, BM25 | références, noms, codes ; explicable ; sans modèle | ignore les synonymes |
| Dense | sens, autres langues | codes, négations ; résultat toujours présent |
| Creuse apprise | sens et mots exacts | un modèle à héberger |
| Hybride | couvre les deux | une liste mauvaise tire l'autre vers le bas |
| Interaction tardive | précise sur les questions composées | mémoire |
| Reranking | la meilleure précision | lent, sur peu de candidats |

: Forces et limites {#tbl:familles}

## Réglages par défaut

Le même mot ne cache pas la même valeur. Vérifiez toujours votre outil et votre version.

| Réglage | Qdrant 1.21 | pgvector 1.0 | Rôle |
|--------|------|------|----------|
| `m` | 16 | 16 | liens par point |
| construction | 100 | 64 | `ef_construct`, `ef_construction` |
| recherche | valeur de construction | 40 | `hnsw_ef`, `hnsw.ef_search` |
| recherche exacte | en dessous de 10 000 Kio | sans index | choix automatique de Qdrant |
| fusion RRF | k = 2, rang 0 | à écrire en SQL | |

Une question sur `ef` : il doit être au moins égal au nombre de résultats demandés. Demander 100 voisins avec `ef = 40` n'a pas de sens.

## Calculer la mémoire

Pour $N$ vecteurs de $d$ nombres, sur quatre octets, d'après la documentation de Qdrant :

$$\text{vecteurs} = 4 N d \qquad \text{liens} = N \times m \times 2 \times 4 \times 1{,}2$$

| Un million de fragments | Vecteurs | Liens, m = 16 |
|--------|------|------|
| BGE-M3, 1 024 nombres | 4,1 Go | 0,15 Go |
| E5 petit, 384 nombres | 1,5 Go | 0,15 Go |
| BGE-M3 sur 8 bits | 1,0 Go | 0,15 Go |

Les liens pèsent peu. **La dimension décide de la facture.** Ajoutez 20 % de marge, et multipliez par le nombre de copies.

## API de Qdrant

| Requête | Effet |
|------------------|---------------|
| `PUT /collections/{nom}` | créer, avec dimension et distance |
| `PUT /collections/{nom}/index` | indexer un champ de filtre |
| `PUT /collections/{nom}/points?wait=true` | écrire ou remplacer |
| `POST /collections/{nom}/points/query` | chercher, filtrer, fusionner |
| `POST /collections/{nom}/points/scroll` | parcourir tous les points |
| `POST /collections/aliases` | déplacer un alias |

Trois options de recherche utiles, dans `params` : `hnsw_ef` règle l'effort, `exact: true` compare tout. Le champ `filter` se place à côté. L'option `exact` est votre **instrument de mesure** : elle donne la référence sans quitter la production.

## Diagnostiquer un rappel insuffisant

Une question ne trouve pas sa réponse. Suivez l'ordre, il va du moins cher au plus cher.

| Test | Si oui | Remède |
|------------|---------|---------|
| Le fragment est-il dans l'index ? | non : ingestion | chapitre 10 |
| Le filtre l'exclut-il ? | droits ou métadonnée fausse | corriger la donnée |
| La recherche exacte le trouve-t-elle ? | oui : l'index est en cause | `ef`, puis `m` |
| BM25 le trouve-t-il ? | oui : le modèle est en cause | hybride |
| Est-il dans les 50 premiers ? | oui : l'ordre est en cause | reranking |
| Rien de tout cela | question et texte trop éloignés | découpage, ou autre modèle |

# Sécurité

- **Filtrer dans la requête, avec des droits venus du jeton.** Filtrer après appauvrit les réponses ; filtrer d'après un paramètre de l'appelant ne protège rien.
- **Un vecteur n'est pas anonyme.** Il conserve une bonne part du sens du texte. Protégez l'index comme les documents.
- **Qdrant démarre sans clé.** Quiconque atteint le port 6333 lit et efface tout. Posez une clé, et une seconde en **lecture seule** pour le service de recherche. Chiffrez la liaison hors d'un réseau privé.
- **Les statistiques d'usage partent par défaut.** `QDRANT__TELEMETRY_DISABLED=true` les coupe.
- **L'image habituelle tourne en administrateur.** La variante `-unprivileged` évite cela.
- **Supprimer un document**, c'est aussi supprimer ses vecteurs, ses copies et les anciens index gardés « au cas où ».

# Coûts et performance

Avant d'optimiser, regardez où part le temps. Dans une recherche hybride, la base est presque toujours la pièce la plus rapide. Les modèles, eux, coûtent à chaque question et à chaque fragment nouveau.

| Étape | Mesure sur notre poste |
|----------------|-------------|
| Encoder une question, BGE-M3 | 80 à 210 ms |
| Chercher et fusionner dans Qdrant, 108 fragments | 2 à 4 ms |
| Reclasser 10 fragments | environ 5 s |
| Encoder 108 fragments, BGE-M3 | 32 s |
| Encoder des phrases courtes, E5 petit | 193 par seconde |
| Recherche exacte, 100 000 × 384 | 6 ms |

: L'encodage coûte plus que la recherche {#tbl:couts}

1. **Ne pas réencoder.** Même contenu, même modèle : même vecteur. L'identité stable du chapitre 10 trouve ici son utilité.
2. **Garder en cache les questions fréquentes.** Le vecteur d'une question ne change pas.
3. **Réduire la dimension ou les bits**, puis mesurer. Certains modèles acceptent qu'on ne garde que les premiers nombres.
4. **Une carte graphique pour le reranker**, ou moins de candidats.

::: {.incident titre="Les références produit ne trouvent plus rien (30 min)"}
**Alerte.** Le moteur par mots a été remplacé par une recherche vectorielle. Depuis, les clients se plaignent : ils tapent une référence, et une autre pièce arrive en premier. L'équipe propose d'augmenter `ef`. A-t-elle raison ? Le relevé est dans `examples/11/incident/releve.jsonl` : les réponses de l'ancien moteur, du nouveau, et d'une recherche exacte avec les mêmes vecteurs.

1. Séparez les questions qui contiennent une référence des autres.
2. Comparez le nouveau moteur à la recherche exacte. Que mesurez-vous ainsi ?
3. Comparez la recherche exacte à l'ancien moteur. Et là ?
4. Que répondez-vous à l'équipe ?
:::

::: reponse
```text
en tête / dans les cinq       ancien   nouveau     exact   rappel de l’index
références (20)              20 / 20   12 / 16   13 / 18                0.72
autres questions (40)        22 / 30   20 / 23   29 / 34                0.48
```

**Il y a deux défauts.** L'index perd des voisins partout : rappel de 0,72 et 0,48. Il a été construit avec trop peu de liens et interrogé avec `ef = 5`. Corriger ce réglage aidera surtout les autres questions, de 20 à 29 bonnes réponses en tête.

Pour les références, cela ne suffira pas : même la recherche exacte n'en met que 13 sur 20 en tête. **Le modèle les confond.** Aucun réglage de l'index ne réparera cela. Il faut remettre BM25 à côté, et fusionner.

La prévention : un jeu de questions **par genre**, rejoué avant chaque mise en service. L'ancien moteur donnait 20 sur 20. Le test aurait échoué tout de suite.
:::

# Étude de cas

**La recherche de Cancer Australia passe à l'hybride** [@bramley2026govcms].

**Contexte.** GovCMS est la plateforme de sites publics du gouvernement australien. PreviousNext y a remplacé la recherche du site de Cancer Australia. Le public tape rarement les mots des médecins. L'équipe raconte son travail en août 2026.

**Ce qu'elle a construit.**

- **OpenSearch** pour l'index, les mots et les vecteurs ensemble. Il était déjà utilisé avec Drupal.
- **Un service géré** pour calculer les vecteurs, appelé par OpenSearch lui-même.
- **Un premier pipeline hybride**, qui fusionne mots et sens pour la liste de résultats.
- **Un second pipeline**, séparé, qui rédige un résumé, *seulement si l'internaute le demande*.

**Trois leçons.** L'écran de recherche n'a presque pas changé : les habitudes sont respectées. La lenteur du modèle de langage ne touche pas les résultats. Et l'infrastructure d'IA suit les mêmes règles de réseau et de secrets que le reste.

**Ce qu'elle ne dit pas.** Ni volume, ni modèle, ni mesure de qualité. Nous ne savons donc pas *de combien* la recherche s'est améliorée.

**Un second éclairage, avec des chiffres.** Une équipe indienne a comparé les trois approches pour chercher des aides publiques, en anglais et en marathi [@gunjal2026hybrid] :

| Approche | MRR |
|----------|------|
| BM25 | 0,864 |
| Vecteurs seuls | 0,655 et 0,663 |
| Hybride | 0,872 et 0,879 |

Ici, les mots battent largement les vecteurs, et l'hybride n'ajoute qu'un centième. Sur nos fragments, c'est l'inverse. **Aucun de ces résultats ne se transporte chez vous.**

::: {.cas titre="À vous"}
1. Pourquoi séparer le pipeline de recherche et celui du résumé ?
2. Quelle mesure auriez-vous demandée avant la mise en service ?
3. Un collègue conclut de l'étude indienne que les vecteurs sont inutiles. Que répondez-vous ?
:::

::: reponse
La liste s'affiche tout de suite, et une panne du modèle n'empêche pas de chercher. Avant la mise en service : des questions réelles, par genre, jugées par des personnes du métier, passées sur l'ancien et le nouveau moteur. Au collègue : d'autres langues, d'autres textes, d'autres questions. Des usagers qui connaissent le nom d'une aide la tapent ; des patients décrivent un symptôme. Seule votre mesure tranche.
:::

# Erreurs classiques

La plupart de ces erreurs ne déclenchent aucune alerte. La recherche répond, simplement moins bien.

| Erreur | Conséquence | À faire |
|---------|---------|---------|
| Installer un index approché pour 5 000 vecteurs | des réglages pour rien | recherche exacte |
| Oublier de normaliser | les longs vecteurs gagnent | normaliser à l'indexation |
| Mélanger deux modèles dans un index | voisins absurdes, sans erreur | un nom d'index par modèle |
| Remplacer BM25 par des vecteurs | références perdues | garder les deux |
| Additionner cosinus et BM25 | BM25 décide seul | fusionner les rangs |
| Filtrer après la recherche | pages presque vides | filtre dans la requête |
| Créer l'index du filtre après les points | graphe sans liens utiles | le créer avant |
| Une seule moyenne pour toutes les questions | régression invisible | un score par genre |
| Copier un réglage lu ailleurs | sens différent selon l'outil | lire la documentation, mesurer |

# Synthèse

- Les mots pour les **références**, les vecteurs pour le **sens**, les deux ensemble pour le public.
- Normalisez une fois, puis un produit scalaire suffit.
- En dessous de quelques dizaines de milliers de vecteurs : **recherche exacte**.
- HNSW se règle à la requête avec `ef` ; les derniers points de rappel sont les plus chers.
- Fusionnez des **rangs**, pas des scores, et vérifiez ce que vaut `k` dans votre outil.
- L'hybride peut faire perdre : le reranker rattrape, au prix du temps.
- Filtrez **dans** la recherche, avec des droits venus du jeton.
- Mesurez par genre de question, avec la recherche exacte pour référence.

# Glossaire

<!-- glossaire -->

# Références en ligne

Consultées le 24 décembre 2026.

- Qdrant, indexation : <https://qdrant.tech/documentation/concepts/indexing/>
- Qdrant, requêtes hybrides : <https://qdrant.tech/documentation/search/hybrid-queries/>
- Qdrant, sécurité : <https://qdrant.tech/documentation/security/>
- Qdrant, dimensionnement : <https://qdrant.tech/documentation/capacity-planning/>
- pgvector : <https://github.com/pgvector/pgvector>
- FAISS : <https://github.com/facebookresearch/faiss>
- Sentence Transformers : <https://sbert.net/>
- BGE-M3 : <https://huggingface.co/BAAI/bge-m3>
- BGE-reranker-v2-m3 : <https://huggingface.co/BAAI/bge-reranker-v2-m3>
- multilingual-e5-small : <https://huggingface.co/intfloat/multilingual-e5-small>
- OpenSearch, recherche vectorielle : <https://docs.opensearch.org/latest/vector-search/>
- Elasticsearch, recherche hybride : <https://www.elastic.co/docs/solutions/search/hybrid-search>
- Comparaison publique d'index : <https://ann-benchmarks.com/>
- Tatoeba, phrases : <https://tatoeba.org/fr/downloads>
- PreviousNext et GovCMS : <https://www.previousnext.com.au/node/941>
