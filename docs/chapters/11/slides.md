# Le problème

## Deux personnes, deux échecs

- « Je me suis trompé plusieurs fois de code… »
- « AX-4411-A »
- L'une n'a **aucun mot** en commun avec le document
- L'autre les a **tous**, à la lettre près

::: notes
**À dire** : Le bon fragment parle de compte verrouillé. Et AX-4412-A ressemble beaucoup à AX-4411-A.

**Question à poser** : Quel moteur satisfait les deux ?

**Durée** : 3 minutes.
:::

## Deux bibliothécaires

![](diagrams/chaine.dot){width=100%}

::: notes
**À dire** : Le premier tient un fichier de mots. Le second a tout lu. On les fait travailler ensemble.

**Question à poser** : Lequel confond les références ?

**Durée** : 4 minutes.
:::

# Mesurer avant de choisir

## Soixante questions, trois genres

| Genre | Exemple |
|---|---|
| mots | Combien de temps un compte reste-t-il verrouillé ? |
| sens | Quelqu'un m'écrit pour obtenir mes identifiants |
| référence | Délai de livraison de SW-4632-C |

::: notes
**À dire** : Vingt questions par genre, réponses connues. Garder les genres séparés.

**Erreur fréquente** : ne regarder que la moyenne générale.

**Durée** : 4 minutes.
:::

## Le rang réciproque moyen

- En tête : 1
- Deuxième : 1/2
- Cinquième : 1/5
- Absente : 0
- Puis on fait la **moyenne**

::: notes
**À dire** : Exercice : rangs 1, 4, jamais. Réponse : 0,42.

**Question à poser** : Que coûte le passage de la première à la deuxième place ?

**Durée** : 4 minutes.
:::

# Représenter le sens

## Une carte des textes

![](images/carte.png){height=76%}

::: notes
**À dire** : 108 fragments. Personne n'a dit à la machine qu'il y avait quatre gammes de pièces.

**Question à poser** : Que sont ces quatre îlots ?

**Durée** : 5 minutes.
:::

## Entraîner par paires

- Une question et sa réponse : **rapprocher**
- Une question et un texte au hasard : **éloigner**
- Un vecteur par texte
- BGE-M3 : 1 024 nombres

::: notes
**À dire** : Rappel du chapitre 04 : un encodeur, puis un résumé en un vecteur.

**Durée** : 4 minutes.
:::

## Produit ou cosinus ?

```text
                     produit  cosinus
court, bon sujet        2.00     1.00
long, sujet voisin     20.00     0.89
moyen, autre sujet      4.50     0.47
```

- Le produit préfère le vecteur **long**
- Le cosinus ne voit que la **direction**

::: notes
**À dire** : 01_similarites.py. Refaire le premier calcul au tableau.

**Question à poser** : Que se passe-t-il si toutes les longueurs valent 1 ?

**Durée** : 5 minutes.
:::

## Mini-lab 2 : cosinus

- Le long rapport gagne toujours
- Corriger le classement
- Normaliser une fois pour toutes

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Ce que la carte voit mal

| Modèle | Mots | Sens | Référence |
|---|---|---|---|
| BGE-M3 | 20 | 16 | 18 |
| E5 petit | 20 | 9 | **13** |

::: notes
**À dire** : Bonnes réponses en tête, sur 20, recherche exacte. Une référence n'a pas de sens pour un modèle.

**Question à poser** : Pourquoi deux références se touchent-elles ?

**Durée** : 5 minutes.
:::

## Un index, un seul modèle

- Deux modèles, deux cartes
- Changer de modèle : **tout** recalculer
- Trop long : coupé sans avertissement
- Le nom de l'index porte la version

::: notes
**À dire** : E5 lit 512 jetons, BGE-M3 8 192.

**Erreur fréquente** : mélanger deux modèles. Aucune alerte, des voisins absurdes.

**Durée** : 4 minutes.
:::

# Chercher par les mots

## L'index à la fin du livre

- Pour chaque mot, ses documents
- « AX-4411-A » : `ax`, `4411`, `a`
- Même découpage pour le texte et la question
- Sinon, ils ne se rencontrent jamais

::: notes
**À dire** : Index inversé.

**Durée** : 4 minutes.
:::

## BM25 : trois idées de bon sens

- Un mot **rare** compte plus : 0,981 contre 0,134
- Répéter rapporte **de moins en moins** : plafond 2,2
- Un **long** document a moins de mérite

::: notes
**À dire** : Donner les idées avant la formule.

**Question à poser** : Combien vaut « le » dans un corpus français ?

**Durée** : 5 minutes.
:::

## La formule

$$\ln\left(1 + \frac{N - n + 0{,}5}{n + 0{,}5}\right) \times \frac{f \,(k_1 + 1)}{f + k_1 \left(1 - b + b \, \frac{L}{\overline{L}}\right)}$$

- À gauche, la rareté
- À droite, la répétition et la longueur

::: notes
**À dire** : Faire « plein » à la main : 0,981 fois 0,924, soit 0,907.

**Durée** : 6 minutes.
:::

## Mini-lab 1 : BM25 au crayon

- Trois documents, « serveur lent »
- D'abord le papier, puis le code
- Résultats : 0,499, 1,299 et 0

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Aller vite

## Tout comparer : est-ce si lent ?

- 100 000 vecteurs de 384 nombres
- Un seul cœur
- **6 millisecondes**
- En dessous de 50 000 : ne cherchez pas plus loin

::: notes
**À dire** : Faire parier avant de montrer.

**Question à poser** : Et pour dix millions ?

**Durée** : 4 minutes.
:::

## L'autoroute, puis les rues

![](diagrams/hnsw.dot){height=78%}

::: notes
**À dire** : Trois points à l'étage, huit en bas. À chaque carrefour, on prend la direction qui rapproche.

**Durée** : 4 minutes.
:::

## Le cul-de-sac

```text
ef = 1   visite H (3.61)            réponse H, fausse
ef = 2   visite H, puis D (4.00)
         puis B (2.24)             réponse B, exacte
```

- Il fallait accepter de s'éloigner
- `ef` : le nombre de pistes gardées

::: notes
**À dire** : Question en (1 ; 6). Dérouler au tableau, les étudiants calculent les distances.

**Question à poser** : Pourquoi ne pas prendre ef très grand ?

**Durée** : 8 minutes.
:::

## Trois réglages

- `m` : liens par point, à la construction
- `ef_construct` : soin, à la construction
- `ef` : effort, **à chaque requête**

::: notes
**À dire** : Ce soir, on ne peut changer que ef.

**Question à poser** : Rappel de 0,80 et pas de reconstruction avant dimanche ?

**Durée** : 4 minutes.
:::

## Rappel contre latence

| Index | Rappel | Médiane |
|---|---|---|
| exact | 1,000 | 6,02 ms |
| m = 16, ef = 10 | 0,789 | 0,04 ms |
| m = 16, ef = 32 | 0,927 | 0,08 ms |
| m = 16, ef = 100 | **0,984** | 0,20 ms |
| m = 16, ef = 300 | 0,997 | 0,57 ms |

::: notes
**À dire** : 100 000 phrases réelles, FAISS. Trente fois plus vite pour 1,6 % de perte.

**Question à poser** : Que coûtent les derniers points ?

**Durée** : 6 minutes.
:::

## Des quartiers, ou moins de bits

- **IVF** : visiter 16 quartiers sur 400, rappel 0,849
- **8 bits** : quatre fois moins de mémoire
- **1 bit** : rappel 0,68
- 1 bit, puis 20 recalculés : **0,97**

::: notes
**À dire** : 04_ivf.py et 07_quantifier.py.

**Durée** : 5 minutes.
:::

## Filtrer après ? Presque rien

| Groupe | Après | Pendant |
|---|---|---|
| 10 % | 0,9 sur 10 | 10 |
| 1 % | 0,1 sur 10 | 10 |
| 0,1 % | 0 sur 10 | 10 |

::: notes
**À dire** : Mesuré dans Qdrant. L'index du champ se crée avant les points.

**Erreur fréquente** : retirer les documents interdits de la page de résultats.

**Durée** : 5 minutes.
:::

# Fusionner et reclasser

## Des rangs, pas des scores

```text
somme des scores   S 14.60   R 6.78
RRF, k = 60        R 0.0320  S 0.0318
RRF, k = 1         S 0.6667  R 0.5833
```

- $1/(k + \text{rang})$, puis on additionne
- Qdrant : k = 2 par défaut, rangs depuis 0

::: notes
**À dire** : R est troisième et deuxième, S cinquième et premier.

**Question à poser** : Qui gagne si k est petit, et pourquoi ?

**Durée** : 6 minutes.
:::

## L'hybride n'est pas magique

| Recherche | Mots | Sens | Réf. | MRR |
|---|---|---|---|---|
| BM25 | 17 | 5 | **20** | 0,75 |
| BGE-M3 | 20 | **16** | 18 | 0,93 |
| hybride | 20 | 10 | **20** | 0,86 |
| et 20 reclassés | 20 | 15 | **20** | **0,94** |

::: notes
**À dire** : Bonnes réponses en tête sur 20. L'avis de BM25 sur « je », « de » et « plusieurs » ne vaut rien, mais il vote.

**Question à poser** : Pourquoi le sens recule-t-il ?

**Durée** : 7 minutes.
:::

## Trois façons de comparer

![](diagrams/encodeurs.dot){width=100%}

::: notes
**À dire** : Interaction tardive : chaque mot cherche son meilleur correspondant. Lecture conjointe : la plus juste, la plus lente.

**Durée** : 6 minutes.
:::

## Mini-lab 3 : reclasser

- Notes déjà calculées
- 0, 5, 10 ou 20 candidats
- 20 candidats : environ **10 s** sur processeur

::: notes
**À dire** : 30 minutes. Reclasser 5 candidats ne fait pas entrer le sixième.

**Durée** : 2 minutes.
:::

# En vrai, avec Qdrant

## Neuf nœuds

![](diagrams/workflow.dot){height=72%}

::: notes
**À dire** : En haut l'indexation, en bas la recherche. Le nœud orange est le mode dégradé.

**Durée** : 5 minutes.
:::

## Où passe le temps ?

![](diagrams/requete.puml){height=78%}

::: notes
**À dire** : Encoder : 150 ms. Chercher : 4 ms. Reclasser : 5 s. Regarder cela avant de régler HNSW.

**Question à poser** : Que faut-il accélérer en premier ?

**Durée** : 5 minutes.
:::

## Ce que l'essai révèle

- Second passage : 0 fragment réencodé
- Encodeur arrêté : les mots répondent encore
- Sans droit : aucune fuite…
- … mais des réponses **hors sujet**

::: notes
**À dire** : Les plus proches voisins existent toujours, même loin. Le chapitre 12 y revient.

**Durée** : 5 minutes.
:::

## Choisir une base

![](diagrams/choix.dot){height=78%}

::: notes
**À dire** : Partir de ce qu'on a déjà. FAISS est une bibliothèque, pas un serveur.

**Question à poser** : Votre entreprise a PostgreSQL : que faites-vous ?

**Durée** : 5 minutes.
:::

## Incident : les références perdues

- BM25 remplacé par des vecteurs
- Une référence tapée, une autre pièce en tête
- L'équipe veut augmenter `ef`
- A-t-elle raison ?

::: notes
**À dire** : 30 minutes. Deux défauts : l'index, rappel 0,48 à 0,72 ; et le modèle, 13 références sur 20 même en exact.

**Question à poser** : Que prouve la recherche exacte ?

**Durée** : 3 minutes.
:::

## Étude de cas : Cancer Australia

- OpenSearch, mots et vecteurs ensemble
- Résumé par IA **sur demande**, pipeline séparé
- L'écran n'a presque pas changé
- Aucune mesure publiée

::: notes
**À dire** : PreviousNext, août 2026. Contrepoint indien : BM25 0,864, vecteurs 0,66, hybride 0,88.

**Question à poser** : Quelle mesure auriez-vous demandée ?

**Durée** : 6 minutes.
:::

## À retenir

- Les mots pour les références, les vecteurs pour le sens
- La recherche exacte est la règle graduée
- `ef` se règle à la requête
- Fusionner des rangs, filtrer dedans
- Mesurer par genre

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Recherche exacte, puis BM25
- Fusion des deux classements
- Qdrant, avec filtre
- Courbe rappel contre latence

::: notes
**À dire** : 16 tests, sept langages. Les vecteurs sont fournis.

**Durée** : 2 minutes.
:::
