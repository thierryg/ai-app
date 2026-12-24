# Le problème

## « Deux heures », répond l'assistant

- La bonne réponse : **15 minutes**
- Elle est dans un tableau
- Coupé, mélangé, périmé ou mal lu ?
- Le modèle n'y est pour rien

::: notes
**À dire** : Un meilleur modèle citerait la même mauvaise phrase.

**Question à poser** : Où chercheriez-vous en premier ?

**Durée** : 3 minutes.
:::

## La cuisine avant l'assiette

![](diagrams/chaine.dot){width=100%}

::: notes
**À dire** : Recevoir, trier, laver, couper, étiqueter. L'ordre compte.

**Question à poser** : Que se passe-t-il si l'on découpe avant de nettoyer ?

**Durée** : 4 minutes.
:::

# Lots, flux et courtiers

## Boîte aux lettres ou sonnette

| Rythme | Attente moyenne | Calcul |
|---|---|---|
| nuit | 676 min | 7 min |
| heure | 33 min | 12 min |
| minute | 1 min | **92 min** |
| flux | 2,5 s | 7 min |

::: notes
**À dire** : 200 documents, simulation. Un lot par minute paie le démarrage à chaque fois.

**Question à poser** : Trois changements par semaine : que choisir ?

**Durée** : 5 minutes.
:::

## Le mauvais moment pour tomber

```text
acquitter avant d'écrire        : un perdu
écrire, puis acquitter, ajout   : un en double
écrire, puis acquitter, clé     : juste
```

::: notes
**À dire** : 06_rejouer.py. Faire deviner chaque ligne avant de l'afficher.

**Question à poser** : Laquelle de ces erreurs se voit le moins ?

**Durée** : 5 minutes.
:::

## Écrire, puis acquitter

![](diagrams/reprise.puml){height=78%}

::: notes
**À dire** : Le message revient, la base le reconnaît. Ascenseur : idempotent. Sucre dans le café : non.

**Durée** : 4 minutes.
:::

## Une version, une pierre tombale

- L'ancien message arrive **après** le nouveau
- La base refuse de reculer
- Une suppression laisse une trace
- Sinon, le document revit

::: notes
**À dire** : Montrer la clause WHERE excluded.version > document.version.

**Erreur fréquente** : effacer la ligne à la suppression.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : rejouer sans doublon

- Rejeu, puis désordre
- Les 24 ordres possibles
- Un seul résultat

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Lire le journal de la base

```text
UPDATE document  astreinte.md, version 2
DELETE fragment  5270a99e…
INSERT fragment  f4929a67…
```

- Un seul fragment à réindexer
- Un lecteur abandonné remplit le disque

::: notes
**À dire** : Capture de changements. Sortie réelle, abrégée.

**Question à poser** : Pourquoi interroger la base chaque minute rate-t-il les suppressions ?

**Durée** : 4 minutes.
:::

# Extraire le texte

## Un octet n'est pas une lettre

```text
UTF-8 lu en Windows : ClÃ©   réparable
Windows lu en UTF-8 : Cl�    perdu
```

- Essayer UTF-8, **strictement**
- Garder les octets d'origine

::: notes
**À dire** : 02_encodage.py. Le signe � veut dire : il y avait quelque chose ici.

**Erreur fréquente** : décoder avec errors=ignore.

**Durée** : 5 minutes.
:::

## Un PDF est une affiche

```text
ligne par ligne :
Les travaux Le Wi-Fi est commencent coupé…
par colonne :
Les travaux commencent lundi. Le Wi-Fi est…
```

::: notes
**À dire** : Des signes à des coordonnées. Ni paragraphe, ni tableau.

**Question à poser** : Qui vous avertit de l'erreur ?

**Durée** : 4 minutes.
:::

## Ce que voit Docling

![](images/zones.png){height=78%}

::: notes
**À dire** : Suivre les numéros. La seconde colonne est lue après le tableau.

**Question à poser** : Quels sont les deux défauts ?

**Durée** : 5 minutes.
:::

## Une page est parfois une photo

![](images/scan.png){height=74%}

::: notes
**À dire** : Aucun texte dedans. pdftotext rend zéro mot, avec un code de succès.

**Durée** : 3 minutes.
:::

## Trois outils, deux pages

| Page | Outil | Erreur | Mots perdus |
|---|---|---|---|
| colonnes | Tesseract | 12 % | 9 % |
| colonnes | Docling | 66 % | 4 % |
| scan | Tesseract | 0 % | 0 % |
| scan | Docling | 1 % | 1 % |

::: notes
**À dire** : Les 66 % viennent d'un bloc déplacé. Une bonne mesure doit répondre à une question précise.

**Question à poser** : Lequel choisiriez-vous, et pourquoi ?

**Durée** : 6 minutes.
:::

## Les petites erreurs sont les pires

- « 4 h » lu « **ah** »
- « 2 » lu « **EE** »
- Une faute sur cent mots
- Sur le seul mot qui compte

::: notes
**À dire** : Sorties réelles. Un contrôle de format sur la colonne les attrape.

**Durée** : 3 minutes.
:::

## Mini-lab 1 : un tableau complexe

- Des mots et des coordonnées
- Un en-tête fusionné
- Un contrôle par colonne

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Nettoyer et contrôler

## Corriger l'écriture, jamais le sens

- Menus, scripts et pieds de page : dehors
- Espaces et accents : une seule forme
- Fautes d'orthographe : on n'y touche pas
- Chaque correction est **notée**

::: notes
**À dire** : Nettoyer, c'est détruire. Donc avec prudence.

**Durée** : 3 minutes.
:::

## La quarantaine

![](diagrams/etats.puml){height=70%}

::: notes
**À dire** : Un motif, donc quelqu'un qui agit. Jeter en silence est pire que garder.

**Erreur fréquente** : recopier le secret trouvé dans le journal.

**Durée** : 4 minutes.
:::

## Mesurer une ressemblance

$$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

- Suites de cinq mots : les **bardeaux**
- Ancienne version : **0,89**
- Deux sujets différents : 0,00

::: notes
**À dire** : À la main avec {1,2,3} et {2,3,4} : 0,5.

**Question à poser** : Que se passe-t-il avec des bardeaux d'un seul mot ?

**Durée** : 5 minutes.
:::

## Mini-lab 2 : doublons

- Copie, ancienne version, faux ami
- Faire varier le seuil
- Écrire la règle avant le code

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Découper

## P1 d'un côté, 15 minutes de l'autre

![](diagrams/decoupage.dot){width=100%}

::: notes
**À dire** : 04_decouper.py. Revenir à la question du début.

**Durée** : 4 minutes.
:::

## Trente questions, une mesure

| Découpage | Dans les 3 | Coupées | Mots lus |
|---|---|---|---|
| 20 mots | 16 | **7** | 59 |
| 40 mots | 20 | 4 | 114 |
| 40, dont 10 en commun | 27 | 0 | 114 |
| 120 mots | 28 | 1 | 298 |
| sections et titres | **29** | 0 | 138 |

::: notes
**À dire** : Une réponse coupée est introuvable, quel que soit le modèle.

**Question à poser** : Pourquoi le document entier obtient-il 30 sur 30 ici ?

**Durée** : 7 minutes.
:::

## Nos règles

- Ne jamais traverser un titre
- Des blocs entiers, 120 mots au plus
- Tableaux et code : jamais coupés
- Le chemin des titres devant le texte

::: notes
**À dire** : Piège : un dièse dans un bloc de code n'est pas un titre.

**Durée** : 3 minutes.
:::

# Remonter à la source

## Le lignage

![](diagrams/lignage.dot){width=100%}

::: notes
**À dire** : Empreinte des octets, lignes, version de la chaîne. La dernière est la plus oubliée.

**Question à poser** : Une règle change : quels fragments refaire ?

**Durée** : 4 minutes.
:::

## Une identité tirée du contenu

- Numéro d'ordre : tout glisse
- Empreinte du texte et du titre : rien ne bouge
- Moins de vecteurs à recalculer

::: notes
**À dire** : Test : ajouter une section au début, les autres identités restent.

**Durée** : 3 minutes.
:::

# En vrai, avec NATS et Docling

## Huit nœuds

![](diagrams/workflow.dot){height=74%}

::: notes
**À dire** : Le message porte l'adresse, pas le contenu : le ticket de vestiaire.

**Durée** : 5 minutes.
:::

## Deux pannes provoquées

```text
comptes.md   essai 1 : écrit, puis arrêt brutal
comptes.md   essai 2 : déjà fait
tronque.pdf  essai 3 : quarantaine
```

- 47 fragments avant, 47 après
- Message **empoisonné** : trois essais, pas plus

::: notes
**À dire** : Sortie réelle. Par défaut, NATS redonne sans limite.

**Durée** : 5 minutes.
:::

## Incident : un tiers d'illisible

- « dÃ©ploiement » dans les réponses
- 94 fragments sur 282
- Parsing, OCR ou nettoyage ?
- Croiser avec le **lignage**

::: notes
**À dire** : 30 minutes. Cause : version 8 du nettoyage, 100 % contre 0 %. L'OCR est une fausse piste.

**Question à poser** : Quel champ sépare parfaitement ?

**Durée** : 3 minutes.
:::

## Étude de cas : 1,29 milliard de PDF

- 25,6 % de PDF tronqués dans une collecte
- 71 % lus sur processeur, 29 % par OCR
- Du texte **inventé** sur 0,1 % des pages
- Doublons exacts : la moitié du corpus

::: notes
**À dire** : FinePDFs, Hugging Face. Un texte inventé passe tous nos contrôles.

**Question à poser** : Pourquoi dédoublonner avant les filtres ?

**Durée** : 6 minutes.
:::

## À retenir

- Garder les octets d'origine
- Écrire, puis acquitter
- Refuser avec un motif
- Couper aux titres, puis mesurer
- Chaque fragment connaît sa source

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Ingérer dix documents propres
- Traiter le corpus imparfait
- Contrôler et mettre en quarantaine
- Suivre les messages au fil de l'eau

::: notes
**À dire** : 27 tests, trois solutions : Python, Java, Node.js.

**Durée** : 2 minutes.
:::
