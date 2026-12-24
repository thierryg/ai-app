# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitre 02, Python, SQL |
| Chapitres liés | 11 (recherche), 12 (RAG), 20 (opérations reprenables), 23 (sécurité) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les étapes d'une ingestion documentaire | Pipeline ordonné sans oubli |
| Expliquer | Expliquer l'effet du découpage sur la recherche | Comparaison mesurée de deux stratégies |
| Développer | Développer une ingestion rejouable | Deux exécutions donnent le même résultat |
| Diagnostiquer | Diagnostiquer un document mal extrait | Cause localisée entre parsing, OCR et nettoyage |
| Concevoir | Concevoir un pipeline avec qualité et lignage | Chaque fragment remonte à sa source |

# Le problème

Votre assistant répond bien, mais il ne connaît pas votre entreprise. Vous lui donnez donc les documents internes. Une collègue demande alors : « En combien de temps répond-on à une alerte P1 ? » L'assistant cite un document et répond : « deux heures ».

La bonne réponse est 15 minutes. Elle est écrite dans un tableau. Que s'est-il passé ? Plusieurs suspects :

- le tableau a été lu ligne par ligne, et ses colonnes se sont mélangées ;
- il a été coupé en deux : « P1 » d'un côté, « 15 minutes » de l'autre ;
- une ancienne version du document traîne encore dans la base ;
- la page est une photo, et la machine a mal lu un chiffre.

Dans les quatre cas, **le modèle n'y est pour rien**. L'erreur est arrivée avant lui. Un meilleur modèle citerait la même mauvaise phrase, avec plus d'assurance.

**La question de ce chapitre** : comment transformer un dossier de fichiers imparfaits en fragments propres, à jour, et dont on peut toujours retrouver l'origine ?

::: attention
**Conditions des mesures.** Docling 2.159.2, Tesseract 5.5.0, Poppler 25.03, NATS 2.15.4, PostgreSQL 18, sur processeur (i7-1360P), le 24 décembre 2026. Les documents sont fictifs. Les défauts sont fabriqués par `examples/10/donnees/fabriquer.py`, toujours de la même façon.
:::

# Concepts

Pensez à la cuisine d'un restaurant. Le client ne voit que l'assiette. Mais tout se joue avant : recevoir les légumes, jeter ceux qui sont abîmés, laver, couper, étiqueter avec une date. L'**ingestion** est cette préparation, appliquée aux documents.

![Sept étapes, et une porte de sortie pour ce qui ne va pas](diagrams/chaine.dot){#fig:chaine width=100%}

Retenez l'ordre. Chaque étape suppose que la précédente a bien travaillé. On ne découpe pas un texte illisible, et on ne cherche pas un secret dans une image.

## Lots, flux et courtiers

### Quand traiter ?

**La question.** Un document est déposé à 10 h. Quand l'assistant doit-il le connaître ?

**L'intuition.** Vous pouvez relever votre boîte aux lettres une fois par jour, ou installer une sonnette. La première méthode est un traitement par **lot** : on accumule, puis on traite tout. La seconde est un traitement en **flux** : on réagit à chaque arrivée.

Simulons 200 dépôts dans la journée. Chaque document demande 2 secondes, et chaque démarrage du programme 30 secondes :

```text
rythme            attente moyenne   attente maximale   calcul
chaque nuit           675.9 min          965.9 min       7.2 min
chaque heure           32.5 min           60.1 min      11.7 min
chaque minute           1.0 min            1.6 min      92.2 min
au fil de l’eau         2.5 s              3.8 s         6.7 min
```

Regardez la troisième ligne. Lancer un lot *chaque minute* coûte treize fois plus de calcul que le lot de nuit : on paie le démarrage à chaque fois. Si une minute d'attente est trop, passez au flux. Le programme reste alors allumé, et ne démarre qu'une fois.

::: arret
Votre base de procédures change trois fois par semaine. Lot de nuit, lot horaire ou flux ?
:::

::: reponse
Un lot de nuit suffit sans doute, et c'est le plus simple à exploiter. Une exception doit vous arrêter : la **suppression**. Un document retiré parce qu'il est faux ou confidentiel ne peut pas attendre la nuit. Demandez toujours le délai de suppression, pas seulement le délai d'ajout.
:::

### ETL ou ELT ?

Deux sigles, trois lettres, un ordre différent. **ETL** (*extract, transform, load*) : on extrait, on transforme, puis on charge le résultat propre. **ELT** (*extract, load, transform*) : on charge d'abord les données brutes, puis on les transforme sur place.

Pour des documents, choisissez l'esprit ELT : **gardez toujours les octets d'origine**. Vos règles de nettoyage vont changer dix fois. Sans l'original, chaque changement vous oblige à tout redemander à la source, si elle existe encore.

### Le courtier

En flux, qui se souvient des documents en attente quand le programme est arrêté ? Un **courtier de messages**. C'est le guichet d'une poste : l'expéditeur dépose, le destinataire retire quand il peut. L'un peut être absent sans bloquer l'autre.

Le courtier garde un message tant que le destinataire n'a pas renvoyé un **accusé de réception**. Que se passe-t-il si le programme tombe au mauvais moment ? Trois écritures, trois résultats :

```text
3 messages, arrêt brutal pendant le deuxième
acquitter avant d'écrire             : 2 fragments, un perdu
écrire puis acquitter, simple ajout  : 4 fragments, un en double
écrire puis acquitter, clé unique    : 3 fragments
```

La première perd un document en silence. La deuxième en crée un double. La troisième seule est juste. La règle tient en une phrase :

> Écrire, **puis** acquitter, avec une écriture qu'on peut répéter sans dommage.

Une opération qu'on peut répéter sans changer le résultat est dite **idempotente**. Vous l'avez rencontrée au chapitre 02 avec les clés d'idempotence. Appuyer deux fois sur le bouton d'un ascenseur est idempotent. Verser deux fois un sucre ne l'est pas.

![Le message revient, la base le reconnaît](diagrams/reprise.puml){#fig:reprise width=72%}

::: question
**« Mon courtier promet "exactement une fois". Suis-je dispensé de tout cela ? »** Non. NATS, par exemple, ignore un message publié deux fois avec le même identifiant, pendant deux minutes par défaut. Cela protège *sa* file. Votre base, elle, est un autre système : personne ne peut valider les deux d'un seul geste sans une technique particulière. L'écriture répétable coûte une clause SQL. Gardez-la.
:::

### Les messages arrivent dans le désordre

Rejouer ne suffit pas. Imaginez deux versions d'un même document. La version 1 échoue, attend, et revient *après* la version 2. Si vous écrivez tout ce qui arrive, l'ancien texte écrase le nouveau.

Chaque message porte donc un **numéro de version**, et la base refuse de reculer :

```{include="examples/10/mini-labs/3-rejouer/corrige.py" lignes="22-24"}
```

`excluded` désigne la ligne que l'on essayait d'insérer. Tout tient dans le dernier `WHERE`.

Et une suppression ? Si vous effacez la ligne, vous effacez aussi le souvenir de sa version. Un vieux message en retard ferait alors *revivre* le document. On garde donc une trace vide, appelée **pierre tombale**.

::: {.minilab titre="n° 3, rejouer un message sans créer de doublon (30 min)"}
Dossier `examples/10/mini-labs/3-rejouer`.

1. Exécutez `depart.py`. Quel message provoque l'erreur ?
2. Complétez la requête pour accepter un rejeu, puis un désordre.
3. Le test essaie les 24 ordres possibles. Pourquoi est-ce plus sûr qu'un seul ?

**Point de contrôle** : `corrige.py` mélange les messages mille fois et n'obtient qu'un seul résultat.
:::

### Capturer les changements d'une base

Et si vos données vivent déjà dans une base ? Demander chaque minute « quoi de neuf ? » fatigue la base et rate les suppressions : une ligne effacée ne répond plus.

Or la base tient déjà un journal de tout ce qu'elle fait, pour se réparer après une panne. La **capture de changements**, ou CDC (*change data capture*), lit ce journal. PostgreSQL le permet avec le décodage logique. Voici ce qu'on y a lu, une phrase ajoutée à un document plus tard :

```text
BEGIN 781
table public.document: UPDATE: source[text]:'astreinte.md' version[bigint]:2 …
table public.fragment: DELETE: id[text]:'5270a99e27b3edce'
table public.fragment: INSERT: id[text]:'f4929a6756327935' source[text]:'astreinte.md' …
COMMIT 781
```

Un fragment sort, un fragment entre. Les trois autres fragments du document n'ont pas bougé. Au chapitre 11, l'index de recherche n'aura donc qu'un seul vecteur à recalculer. Debezium, l'outil libre le plus connu dans ce domaine, publie ces changements vers un courtier.

::: attention
**Un lecteur absent remplit le disque.** PostgreSQL garde le journal tant que le lecteur déclaré ne l'a pas lu. Si vous abandonnez un *slot* de réplication, le journal grossit sans fin. Surveillez-le, et supprimez ceux qui ne servent plus.
:::

## Extraire le texte

### Un octet n'est pas une lettre

**La question.** Pourquoi voit-on parfois « ClÃ© » au lieu de « Clé » ?

Un fichier contient des nombres. Un **encodage** est la table qui les associe à des lettres. En UTF-8, « é » s'écrit avec deux octets, `c3 a9`. En Windows-1252, l'ancienne table de Windows, un seul suffit : `e9`. Lisez avec la mauvaise table, et voici les accidents :

```text
correct               43 6c c3 a9   Clé     réparé : Clé
Windows lu en UTF-8   43 6c e9      Cl�     réparé : Cl�
UTF-8 lu en Windows   43 6c c3 a9   ClÃ©    réparé : Clé
```

La différence est capitale. « Ã© » est **réparable** : l'information est là, on refait le chemin à l'envers. « � » ne l'est **pas** : ce signe veut dire « ici, il y avait quelque chose ». Il faut revenir aux octets d'origine. Une raison de plus de les garder.

Comment choisir la table quand personne ne l'a déclarée ? Un texte français en Windows-1252 n'est presque jamais du UTF-8 valide. On essaie donc UTF-8, strictement, puis on se rabat :

```{include="examples/10/solution/python3/ingerer.py" lignes="36-48"}
```

Le même essai strict sert deux fois. Un texte correct contenant « âge » ne survit pas au chemin inverse : il n'est donc jamais « réparé » à tort.

Dernier piège : « é » peut aussi s'écrire en deux signes, un « e » suivi d'un accent. À l'écran, rien ne les distingue. Pour une recherche, ce sont deux mots différents. La **normalisation** NFC leur donne une seule écriture.

### Un PDF ne contient pas de texte

Cette phrase surprend toujours. Un PDF décrit une *page* : « place ces signes à 57 points du bord gauche, à 286 points du haut ». Pas de paragraphe, pas de colonne, pas de tableau. C'est une affiche, pas un livre. L'analyse, ou **parsing**, doit deviner la structure.

Voyez ce que donne une lecture naïve sur deux colonnes :

```text
ligne par ligne : Les travaux Le Wi-Fi est commencent coupé pendant lundi. le samedi.
par colonne     : Les travaux commencent lundi. Le Wi-Fi est coupé pendant le samedi.
```

La première ligne est grammaticalement presque correcte, et complètement fausse. Aucun message d'erreur. Pour s'en sortir, on cherche le grand vide vertical entre les colonnes : la **gouttière**.

```{include="examples/10/exemples-cours/03_colonnes.py" lignes="13-17"}
```

Les outils modernes vont plus loin. Un modèle de vision regarde la page et dessine des zones : titre, paragraphe, tableau, pied de page. **Docling**, publié par IBM puis confié à une fondation, fonctionne ainsi [@auer2024docling]. Voici ce qu'il a vu de notre bulletin, avec l'ordre de lecture qu'il propose :

![Zones et ordre de lecture proposés par Docling](images/zones.png){#fig:zones width=82%}

Le tableau et les titres sont reconnus. L'en-tête est mis à part. Mais regardez les numéros : la seconde colonne est lue **après** le tableau, et le pied de page est pris pour un paragraphe. Un très bon outil reste un outil à contrôler.

### Lire une image

Une page numérisée est une photo. Aucun texte dedans, pas même mal rangé. Il faut une **reconnaissance optique de caractères**, ou OCR (*optical character recognition*).

![Notre page de test : de travers, grise et bruitée](images/scan.png){#fig:scan width=70%}

Comparons les outils sur ces deux pages, dont nous connaissons le texte exact :

| Page | Outil | Durée | Erreur, ordre compris | Mots perdus |
|----------|--------|---|---|---|
| Deux colonnes | `pdftotext` | 0,01 s | 65 % | 4 % |
| | Tesseract | 1,2 s | **12 %** | 9 % |
| | Docling | 1,7 s | 66 % | 4 % |
| Numérisée | `pdftotext` | 0,01 s | 100 % | 100 % |
| | Tesseract | 7,1 s | **0 %** | 0 % |
| | Docling | 2,3 s | 1 % | 1 % |

: Une page de chaque type, médiane de trois passages, sur processeur {#tbl:extracteurs}

Lisez ce tableau avec méfiance. Il cache trois leçons.

**Une bonne note peut cacher un mauvais texte, et l'inverse.** Docling obtient 66 % d'erreur sur le bulletin. C'est pourtant la sortie la plus utile : un vrai tableau, des titres. Il a seulement déplacé un bloc, et notre première mesure compte chaque mot déplacé comme faux. La colonne « mots perdus » ignore l'ordre et le montre.

**Les petites erreurs sont les pires.** Tesseract a lu « **ah** » au lieu de « **4 h** ». Docling, sur la page numérisée, a transformé le numéro « **2** » en « **EE** ». Une erreur sur cent mots, mais sur le seul mot qui compte. Un pourcentage moyen ne le dit pas.

**Zéro mot est un signal, pas une erreur.** `pdftotext` rend une page vide, avec un code de succès. Comptez les mots par page : c'est le test le plus simple pour décider d'appeler l'OCR.

::: attention
Deux pages propres ne classent pas des outils. Refaites la mesure sur *vingt de vos pages*, choisies parmi les plus laides.
:::

### Les tableaux

Un tableau mérite son propre soin, car son sens vient de la **position**. Sans ses colonnes, « 4 h » ne veut rien dire. Et les cellules fusionnées compliquent tout : dans notre bulletin, « Coupure » couvre à la fois « Date » et « Durée ».

La méthode : regrouper les mots par hauteur, ranger chacun dans une colonne selon son *centre*, puis répéter l'étiquette fusionnée.

```text
| Étage | Coupure Date | Coupure Durée | Contact |
| 1 | 16 janvier | 4 h | poste 4101 |
| Sous-sol | 6 février | 2 h 30 | poste 4110 |
```

Un tableau a aussi un avantage : ses colonnes ont une **forme attendue**. Une durée ressemble à `4 h`. Un contrôle de format attrape donc « ah » tout de suite, là où un paragraphe ne dirait rien.

::: {.minilab titre="n° 1, extraire un tableau complexe (30 min)"}
Dossier `examples/10/mini-labs/1-tableau`. `mots.json` contient les mots du bulletin et leurs coordonnées.

1. Regroupez les mots en lignes. Quelle tolérance choisir, et pourquoi pas zéro ?
2. Répartissez l'en-tête fusionné sur ses deux colonnes.
3. Écrivez `anomalies`, puis glissez l'erreur « ah » dans le tableau.

**Point de contrôle** : cinq lignes, quatre colonnes, et une anomalie trouvée au bon endroit.
:::

## Nettoyer et contrôler

### Ce qui doit partir, ce qui doit rester

Une page web contient surtout ce qui n'est pas la page : menus, scripts, mentions légales. Indexez-les, et chaque recherche du mot « compte » ramènera le menu « Mon compte ». On retire donc ces zones.

Mais nettoyer, c'est détruire. Trop de zèle fait disparaître un symbole utile, un signe moins, un nom propre. Deux règles vous protègent :

- **corriger l'écriture, jamais le sens** : les espaces insécables, oui ; les fautes d'orthographe, non ;
- **noter chaque correction** : notre atelier inscrit `double-encodage` ou `windows-1252` dans la fiche du document.

### La quarantaine

**La question.** Que faire d'un document douteux ? Le laisser passer pollue la base. Le jeter en silence est pire : personne ne saura qu'il manque.

On l'isole, avec un **motif** lisible. C'est la quarantaine :

| Motif | Exemple dans notre corpus | Qui agit |
|---------|-----------------|----------|
| `vide` | transfert interrompu | l'équipe qui dépose |
| `trop_court` | « À compléter. » | l'auteur |
| `illisible` | 15 signes « � » | nous : revenir aux octets |
| `secret` | un mot de passe oublié | la sécurité, **vite** |
| `doublon`, `quasi_doublon` | une copie, une ancienne version | personne, c'est normal |
| `format` | un PDF sans extracteur | nous |

: Un motif désigne toujours quelqu'un {#tbl:motifs}

Le motif `secret` donne le numéro de ligne, **jamais la valeur**. Sinon votre fichier de quarantaine devient lui-même une fuite. Et retirer le document ne suffit pas : le mot de passe a été lu par d'autres, il faut le changer.

![La vie d'un document](diagrams/etats.puml){#fig:etats width=62%}

### Les doublons

**La question.** Pourquoi un doublon gêne-t-il un assistant ? On lui donne trois fragments pour répondre. Si les trois sont le même texte copié trois fois, il en manque deux. Et si l'un d'eux est l'ancienne version, il se contredit.

Pour une copie exacte, une **empreinte** suffit : même texte, même empreinte. Mais changez une virgule, et tout change. Pour les versions proches, il faut mesurer une *ressemblance*.

**L'idée.** On découpe le texte en suites de cinq mots qui se chevauchent, comme les tuiles d'un toit. On les appelle des **bardeaux**. Puis on compte ce que deux textes ont en commun, rapporté à tout ce qu'ils contiennent. C'est l'indice de **Jaccard** :

$$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$

**À la main.** A = {1, 2, 3} et B = {2, 3, 4}. En commun : 2 éléments. Au total : 4. Donc $J = 0{,}5$.

Entre `acces-vpn.md` et son ancienne version, où seuls la date et un nombre changent, on trouve 0,89. Entre deux procédures différentes, 0,00.

Pourquoi cinq mots, et pas un ? Parce que deux textes français partagent toujours « le », « de », « est ». Avec des bardeaux d'un mot, nos deux procédures sans rapport montent à 0,14.

::: {.minilab titre="n° 2, détecter les doublons et les quasi-doublons (30 min)"}
Dossier `examples/10/mini-labs/2-doublons`.

1. Complétez `normaliser` et `jaccard`.
2. Baissez le seuil de 0,9 à 0,3. Quelle nouvelle paire apparaît, et est-ce un vrai doublon ?
3. Lequel garder ? Écrivez la règle avant le code.

**Point de contrôle** : la copie et l'ancienne version sont écartées, jamais l'original.
:::

**Et avec un million de documents ?** Comparer toutes les paires demanderait 500 milliards de calculs. **MinHash** résume chaque texte en une courte signature [@broder1997resemblance]. La part de valeurs identiques entre deux signatures *estime* l'indice de Jaccard. Sur notre exemple : 0,89 exact, 0,89 estimé avec 128 valeurs.

On découpe ensuite la signature en bandes. Deux textes ne sont comparés que s'ils partagent une bande entière :

```text
ressemblance    16 × 8    32 × 4
         30%        0%       23%
         50%        6%       87%
         80%       95%      100%
```

Avec 16 bandes de 8 valeurs, une paire ressemblante à 80 % est presque toujours examinée, et une paire à 30 % presque jamais. Avec 32 bandes de 4, on ne rate rien, mais on compare beaucoup plus. C'est un réglage, pas une vérité.

Ce travail compte aussi pour entraîner les modèles. Dans le corpus C4, une même phrase de 61 mots était répétée plus de 60 000 fois [@lee2021dedup].

## Découper

### Pourquoi couper, et où

**La question.** Pourquoi ne pas donner le document entier au modèle ? Parce qu'il coûte cher à lire (chapitre 09), et que le passage utile s'y noie (chapitre 07). On le coupe donc en **fragments** (*chunks*).

Mais où ? Voici un tableau coupé tous les 40 mots. Le fragment qui contient « P1 » :

```text
… | Priorité | Exemple | Qui | Délai de réponse | |---|---|---|---| | P1 | boutique inaccessible |
```

Et la réponse, « 15 minutes » ? Dans le fragment suivant, sans « P1 ». Aucun des deux ne permet de répondre. Souvenez-vous de la collègue du début.

![Le même tableau, coupé à la règle ou par section](diagrams/decoupage.dot){#fig:decoupage width=100%}

### Mesurer

Assez d'intuition. Prenons nos dix documents, 30 questions réelles, et une recherche par mots, BM25, que le chapitre 11 expliquera. Un fragment est « bon » s'il contient *toute* la réponse.

| Découpage | Fragments | Bon en 1^er^ | Bon dans les 3 | Réponses coupées | Mots lus |
|------------|---|---|---|---|---|
| 20 mots | 91 | 13 | 16 | **7** | 59 |
| 40 mots | 47 | 15 | 20 | 4 | 114 |
| 40 mots, 10 en commun | 58 | 17 | 27 | 0 | 114 |
| 120 mots | 20 | 25 | 28 | 1 | 298 |
| Par section, sans titre | 41 | 23 | 28 | 0 | 121 |
| **Par section, avec titres** | 41 | 25 | **29** | 0 | **138** |
| Document entier | 10 | 28 | 30 | 0 | 519 |

: Trente questions, dix documents, trois fragments rendus {#tbl:decoupage}

Prenez le temps de lire.

**Couper une réponse la rend introuvable.** Avec 20 mots, 7 réponses sur 30 n'existent plus dans *aucun* fragment. Aucune recherche, aucun modèle ne les retrouvera.

**Le recouvrement répare, sans comprendre.** Répéter 10 mots d'un fragment à l'autre passe de 20 à 27 questions. C'est une rustine efficace quand le document n'a pas de structure.

**La structure fait mieux.** Couper aux titres donne 29 sur 30 avec 138 mots lus. Le bloc de 120 mots obtient 28, mais en lit deux fois plus.

**Les titres ajoutent du contexte.** « Le délai est de 15 minutes » ne dit pas de quoi on parle. « Surveillance > Priorités » devant le texte le dit. Deux questions de plus en première place.

**Et le document entier gagne !** Oui, avec dix petites pages. On lit alors quatre fois plus de mots par question. Avec mille documents de cent pages, ce choix n'existe plus.

::: question
**« Et le découpage sémantique ? »** Il compare le sens des phrases et coupe quand le sujet change. L'idée séduit. Une étude de 2024 l'a comparé à des tailles fixes sur trois tâches de recherche : le gain n'était pas constant, et ne justifiait pas toujours le calcul [@qu2024chunking]. Commencez par la structure. Mesurez avant de payer plus.
:::

### Nos règles

Un fragment ne traverse jamais un titre. Il regroupe des blocs entiers, jusqu'à 120 mots. Un tableau ou un bloc de code n'est **jamais** coupé, même s'il dépasse. Attention au piège : dans un bloc de code, `# commentaire` n'est pas un titre.

```{include="examples/10/solution/python3/ingerer.py" lignes="184-193"}
```

## Le lignage

**La question.** L'assistant affirme quelque chose de faux. D'où vient la phrase ?

Le **lignage** est la chaîne d'étiquettes qui remonte de la réponse au fichier. Chaque fragment porte la source, l'empreinte des octets lus, les numéros de ligne et la **version de la chaîne** qui l'a produit.

![Du fragment aux octets d'origine](diagrams/lignage.dot){#fig:lignage width=100%}

La version de la chaîne est l'étiquette la plus oubliée. Vous corrigez une règle de nettoyage : quels fragments faut-il refaire ? Sans elle, tous. L'incident de ce chapitre se résout grâce à elle.

### Une identité stable

Quel identifiant donner à un fragment ? Un numéro d'ordre ? Ajoutez un paragraphe au début du document, et tous les numéros glissent. Il faudrait recalculer tous les vecteurs du chapitre 11.

Nous calculons l'identité à partir du **contenu** :

```{include="examples/10/solution/python3/ingerer.py" lignes="175-178"}
```

Une section inchangée garde son identité, même si elle descend de vingt lignes. Le rang ne sert qu'à distinguer deux passages identiques sous le même titre.

# Architecture

| Pièce | Responsabilité | Où dans l'atelier |
|---------|-------------|---------|
| Décodeur | octets vers texte, corrections notées | `decoder` |
| Extracteur | une fonction par format | `extraire_html`, Docling |
| Nettoyeur | une seule écriture par signe | `normaliser` |
| Contrôleur | refuser avec un motif | `controler` |
| Dédoublonneur | garder le plus récent | `separer_doublons` |
| Découpeur | blocs entiers, chemin des titres | `decouper` |
| Écrivain | tout ou rien | `ecrire`, transaction SQL |

: Les pièces de l'ingestion {#tbl:pieces}

**La sortie est une fonction de l'entrée.** C'est le principe qui rend tout le reste simple. Mêmes octets, même résultat, à l'octet près. Pas de date du jour dans les fragments, pas d'ordre de dossier, pas de hasard. Nos trois solutions, en Python, Java et Node.js, produisent les mêmes 48 fragments avec les mêmes identités.

**Alors, reconstruire est un droit.** Si vous doutez de la base, effacez-la et relancez. Une base que l'on n'ose plus reconstruire est une base que l'on ne comprend plus.

**Remplacer, jamais retoucher.** Chaque fichier est écrit à côté, puis renommé d'un coup. Un lecteur voit l'ancien ou le nouveau, jamais une moitié.

**Dans le fil rouge.** L'incrément 10 ajoute un service `ingestion` qui remplit un volume avec les fragments, puis s'arrête. Relancé, il produit un fichier identique.

# Workflow complet

**Dossier** : `examples/10/workflows/ingestion`. NATS garde les annonces, Docling lit les PDF, PostgreSQL reçoit les fragments. Aucun accès à Internet pendant l'exécution.

![Huit nœuds, de l'annonce à l'accusé](diagrams/workflow.dot){#fig:workflow width=88%}

```bash
make images                     # une fois : l'image d'extraction pèse 3 Go
cd examples/10/workflows/ingestion
cp .env.example .env            # puis remplacez les valeurs
docker compose up -d --build --wait
python3 essai.py                # environ une minute
```

**Nœud 1, annoncer.** *Entrée* : un fichier. *Sortie* : un message avec la source, la version, le chemin et l'empreinte. **Pas le contenu** : NATS refuse par défaut les messages de plus de 1 Mio, et un courtier n'est pas un disque. On envoie le ticket de vestiaire, pas le manteau. *Erreur possible* : le fichier change après l'annonce. *Reprise* : l'empreinte ne correspond plus, le nœud 4 refuse.

**Nœud 2, garder.** *Sortie* : le message est écrit sur disque, dans un flux JetStream conservé sept jours. *Erreur possible* : la même annonce envoyée deux fois. *Reprise* : l'en-tête `Nats-Msg-Id` l'écarte pendant deux minutes.

**Nœud 3, prendre un message.** L'ouvrier demande quand il est prêt. Personne ne le noie. *Condition* : huit messages au plus en attente d'accusé. *Erreur possible* : aucun message. *Reprise* : redemander.

**Nœud 4, extraire.** *Condition* : Docling pour un PDF, lecture directe sinon. *Erreur possible* : extraction trop longue. *Reprise* : toutes les dix secondes, l'ouvrier signale « je travaille encore ». Sinon, au bout de 30 secondes, le courtier donnerait le même travail à un autre.

**Nœud 5, nettoyer et contrôler.** Le code est celui de l'atelier, importé tel quel. *Erreur possible* : un refus. *Reprise* : aucune, c'est un résultat. Il s'écrit en base avec son motif.

**Nœud 6, découper.** *Sortie* : des fragments avec identité stable.

**Nœud 7, écrire.** Document et fragments dans **une** transaction. *Condition* : la version doit être plus récente. *Erreur possible* : arrêt au milieu. *Reprise* : PostgreSQL annule tout.

```{include="examples/10/workflows/ingestion/ouvrier.py" lignes="66-73"}
```

**Nœud 8, acquitter.** Toujours en dernier.

### Ce que l'essai révèle

```text
3. l'ouvrier s'arrête après l'écriture, avant l'accusé
   12 documents, 47 fragments, 0 en quarantaine
   comptes.md              essai 1 : écrit, puis arrêt brutal
   comptes.md              essai 2 : déjà fait, 0.01 s
4. un PDF tronqué
   tronque.pdf             essai 1 : ConversionError, nouvel essai
   tronque.pdf             essai 2 : ConversionError, nouvel essai
   tronque.pdf             essai 3 : quarantaine : extraction, 0.02 s
   13 documents, 47 fragments, 1 en quarantaine
```

**L'arrêt brutal ne laisse aucune trace.** Le message est revenu 30 secondes plus tard. La base a répondu « déjà fait ». Toujours 47 fragments.

**Le fichier corrompu ne bloque pas la file.** Sans limite d'essais, ce qui est le réglage par défaut de NATS, il reviendrait éternellement. On appelle cela un **message empoisonné**. Trois essais, puis la quarantaine.

**Mais tout n'est pas parfait.** Ouvrons la base :

```text
| Ordre   | Équipement              | Délai maximal   |
| 1       | Serveurs de test        | 2 minutes       |
| EE      | Serveurs d'applications | 8 minutes       |
```

L'erreur d'OCR est passée. Nos contrôles cherchent des textes vides, abîmés ou dangereux. Aucun ne vérifie qu'une colonne « Ordre » contient des nombres. Autre défaut discret : Docling donne le même niveau à tous les titres de ces PDF. Le titre du document disparaît donc du chemin de ses sections.

Enfin, ce workflow ne cherche pas les quasi-doublons. Un ouvrier seul voit un document à la fois. L'atelier, lui, compare tout à chaque message : c'est juste, mais trop lent au-delà de quelques milliers de documents.

::: retenir
**Un pipeline vert n'est pas un corpus juste.** Prenez dix fragments au hasard chaque semaine, et lisez-les à côté de l'original.
:::

# Technologies

Ce chapitre **pratique** Docling, NATS, Tesseract, Poppler et PostgreSQL. Les autres outils sont comparés d'après leur documentation.

<!-- acteurs analyse-documents : Analyse de documents -->

<!-- acteurs messagerie : Courtiers et journaux d'événements -->

<!-- acteurs ingestion : Connecteurs et ingestion -->

| Situation | Choix raisonnable |
|----------------|-------------|
| Quelques centaines de fichiers texte | un script, comme l'atelier, lancé la nuit |
| PDF avec texte et mise en page simple | `pdftotext`, puis contrôle du nombre de mots |
| PDF complexes, tableaux | Docling ou équivalent |
| Pages numérisées | OCR, avec relecture des chiffres importants |
| Des dizaines d'applications en ligne à brancher | Airbyte ou dlt, plutôt que dix connecteurs maison |
| Un service, quelques files | NATS, ou même une table PostgreSQL |
| Historique long, nombreux lecteurs | Kafka ou compatible |
| Changements d'une base existante | décodage logique, avec Debezium |

**Et le stockage des originaux ?** Un dossier sauvegardé suffit au début. Un stockage objet compatible S3 prend le relais : SeaweedFS ou Garage. Le dépôt communautaire de MinIO est archivé depuis avril 2026. Pour versionner un corpus à côté du code, voyez DVC au chapitre 26.

# Référence technique

Quatre aide-mémoire, à garder ouverts pendant l'atelier : les symptômes, les réglages du courtier, la fiche d'un fragment et les commandes utiles.

## Reconnaître un défaut

Partez de ce que vous lisez, pas de l'outil que vous soupçonnez. Chaque symptôme désigne presque toujours une seule étape. Ouvrez ensuite l'original à côté du fragment.

| Ce que vous lisez | Étape en cause | Réparable ? |
|----------|-------------|--------|
| `Ã©`, `Ã¨`, `â€™` | nettoyage : UTF-8 lu en Windows-1252 | oui, par le chemin inverse |
| `�` | décodage : octets invalides remplacés | non, revenir aux octets |
| Deux phrases entrelacées | parsing : colonnes ignorées | refaire l'extraction |
| Aucun mot | parsing d'une image | passer à l'OCR |
| `ah` pour `4 h`, `l` pour `1` | OCR | relire, contrôler les formats |
| Mot coupé par un tiret | parsing : césure de fin de ligne | recoller avec un dictionnaire |
| « Accueil Annuaire Mon compte » | extraction HTML | cibler le contenu principal |
| Recherche qui rate un mot visible | nettoyage : accent décomposé | normaliser en NFC |

## Réglages de NATS JetStream

| Réglage | Valeur par défaut | Dans notre workflow |
|------------|-----------|--------------|
| `ack_wait` | 30 s | 30 s, prolongé par `in_progress` |
| `max_deliver` | sans limite | trois essais, comptés par l'ouvrier |
| `max_ack_pending` | 1 000 | 8 |
| fenêtre de doublons | 2 min | 2 min |
| `max_payload` | 1 Mio | messages de moins de 1 Kio |
| conservation | jusqu'aux limites du flux | sept jours |

## Fiche d'un fragment

| Champ | Rôle |
|--------|-----------------|
| `id` | identité calculée sur la source, le titre, le rang et le texte |
| `source`, `empreinte` | quel fichier, et quels octets exactement |
| `chaine` | version des règles appliquées |
| `titre` | chemin des titres, à placer devant le texte pour la recherche |
| `debut`, `fin` | lignes dans le texte nettoyé |
| `date`, `equipe` | filtres de recherche, et droits au chapitre 23 |

## Outils en ligne de commande

La langue compte : sans `-l fra`, Tesseract suppose de l'anglais.

| Commande | Usage |
|-----------------|-----------------|
| `file -i fichier` | deviner l'encodage |
| `pdffonts fichier.pdf` | aucune police : c'est sans doute une image |
| `pdftotext -bbox` | les mots et leurs coordonnées |
| `pdftoppm -r 300 -gray` | une page en image pour l'OCR |
| `tesseract image - -l fra` | lire en français |


# Sécurité

- **Un document est une entrée non fiable.** Il peut contenir des instructions destinées au modèle, en blanc sur blanc ou dans un commentaire. Notre extraction retire les commentaires HTML. Cela ne suffit pas : le chapitre 23 traite l'injection indirecte.
- **Un analyseur de fichiers est une cible.** Un PDF piégé peut exploiter une faille du lecteur. L'ouvrier tourne sans privilège, sans Internet, avec un système de fichiers en lecture seule.
- **Un nom de fichier aussi.** `../../etc/passwd` est un nom possible. L'atelier n'accepte que des noms simples.
- **Les droits suivent le document.** Un fragment lisible par tous, tiré d'un document réservé, est une fuite. Copiez les droits dans les métadonnées *dès l'ingestion*.
- **Supprimer veut dire partout** : base, index, caches, sauvegardes. Le lignage dit où chercher.

# Coûts et performance

| Étape | Mesure sur notre poste |
|----------------|-------------|
| Un document Markdown, de bout en bout | environ 0,01 s |
| Une page de PDF par Docling | 1,7 à 2,3 s |
| Chargement des modèles de Docling, une fois | environ 5 s |
| Mémoire de l'ouvrier avec Docling | 670 Mio |
| Mémoire de NATS | 8 Mio |

: Un facteur cent entre un texte et une page de PDF {#tbl:couts}

À deux secondes par page, 100 000 pages occupent ce poste plus de deux jours. Trois leviers, du plus simple au plus coûteux :

1. **Ne pas refaire.** Même empreinte et même version de chaîne : rien à faire.
2. **Trier.** N'envoyez à l'OCR que les pages sans texte.
3. **Multiplier les ouvriers.** Le courtier répartit déjà les messages.

::: {.incident titre="Des caractères illisibles dans un tiers des fragments (30 min)"}
**Alerte.** Des utilisateurs voient « dÃ©ploiement » dans les réponses. Sur 282 fragments, 94 sont abîmés. Le problème est apparu ce mois-ci. Les fragments et leur lignage sont dans `examples/10/incident/fragments.jsonl`. Ils sont fabriqués, mais le défaut est réel.

1. Le symptôme est-il réparable ? À quoi le voyez-vous ?
2. Croisez-le avec l'extracteur. Que concluez-vous ?
3. Croisez-le avec un autre champ du lignage.
4. L'étape en cause : parsing, OCR ou nettoyage ?
5. Réparer les textes, ou réingérer ?
:::

::: reponse
```text
extracteur                      chaine
  ocr       26 / 63    41%        7          0 / 188    0%
  pdf       25 / 108   23%        8         94 / 94   100%
  texte     43 / 111   39%
```

L'OCR est une fausse piste. Il arrive en tête, mais tous les extracteurs sont touchés. La version de la chaîne, elle, sépare parfaitement : 0 % contre 100 %. Le **nettoyage** de la version 8 relit en Windows-1252 un texte déjà correct. Un tiers seulement, parce que seuls les documents modifiés depuis ont été réingérés.

On *pourrait* réparer par le chemin inverse. Mieux vaut corriger le code, passer en version 9 et réingérer les documents marqués 8 : certains signes, comme le guillemet fermant ”, se perdent dans ce trajet. La prévention tient en un test : un document accentué, dont la sortie est comparée à chaque modification.
:::

# Étude de cas

**FinePDFs : 1,29 milliard de PDF** [@kydlicek2025finepdfs].

**Contexte.** L'équipe de Hugging Face cherche de nouveaux textes pour entraîner des modèles. Le web en HTML est déjà exploité. Restent les PDF, environ 0,6 % de la collecte de Common Crawl. Elle publie sa chaîne avec ses chiffres et ses erreurs.

**D'abord, des fichiers coupés.** Common Crawl tronquait les gros fichiers. Dans une collecte de 2023, cela touchait environ 2 % des pages HTML, mais **25,6 % des PDF**. L'équipe a tenté de retélécharger 303 millions de fichiers. Elle en a récupéré 162 millions, dont 137 millions vraiment des PDF.

**Ensuite, un tri.** L'OCR par modèle de vision était la meilleure option en qualité, mais elle demande des cartes graphiques. L'équipe a donc annoté 1 620 PDF, puis entraîné un petit classifieur : cette page a-t-elle besoin d'OCR ?

| Chemin | Documents | Outil |
|----------|----------|--------|
| Texte intégré, sur processeur | 918,5 millions | Docling |
| OCR, sur carte graphique | 368,8 millions | RolmOCR |

**Puis, les surprises.** Sur environ 0,1 % des pages, le modèle de vision *inventait* du texte. Ces pages commençaient souvent par « The … » : ce motif a servi à les trouver. Ailleurs, il tournait en boucle et répétait la même ligne. Un simple détecteur de répétitions a corrigé la qualité, et accéléré le tout.

**Enfin, les doublons.** La déduplication exacte, presque gratuite, a retiré environ la moitié du corpus. Elle passe donc *avant* les filtres coûteux.

::: {.cas titre="À vous"}
1. Retrouvez dans ce récit nos sept étapes. Laquelle est dédoublée ?
2. Pourquoi l'invention de texte est-elle plus grave qu'un « � » ?
3. Le classifieur atteint un score F1 de 0,71 sur la classe OCR. Quelle erreur préférez-vous : envoyer trop de pages à l'OCR, ou pas assez ?
:::

::: reponse
L'extraction, avec un tri devant. Un « � » se voit et se compte ; un texte inventé est propre, plausible, et passe tous nos contrôles. Quant au classifieur, une page envoyée pour rien coûte du calcul ; une page oubliée est perdue sans bruit. L'équipe a réglé son seuil pour en oublier le moins possible, dans la limite de son budget.
:::

# Erreurs classiques

| Erreur | Conséquence | À faire |
|---------|---------|---------|
| Jeter les octets d'origine | défaut irréparable | garder l'original |
| `errors="ignore"` au décodage | lettres disparues sans trace | décodage strict, puis repli noté |
| Acquitter avant d'écrire | document perdu | écrire, puis acquitter |
| Ajouter au lieu de remplacer | doublons à chaque rejeu | clé unique et version |
| Effacer la ligne supprimée | document qui revit | pierre tombale |
| Couper tous les N mots | tableaux brisés | couper aux titres et aux blocs |
| Identifier par numéro d'ordre | tout à recalculer | identité tirée du contenu |
| Ignorer sans le dire | trou invisible | quarantaine avec motif |
| Mettre la date du jour dans la sortie | jamais deux résultats égaux | date du document |

# Synthèse

- Une mauvaise réponse naît souvent **avant** le modèle.
- Sept étapes : collecter, extraire, nettoyer, contrôler, dédoublonner, découper, écrire.
- Un PDF décrit une page, pas un texte. Une page numérisée n'est qu'une image.
- « Ã© » se répare, « � » non : **gardez les octets**.
- Écrire, puis acquitter, avec une écriture **répétable** et une version.
- Coupez aux titres, gardez les tableaux entiers, puis **mesurez**.
- Chaque fragment connaît sa source, ses lignes et la version de la chaîne.

# Glossaire

<!-- glossaire -->

# Références en ligne

Consultées le 24 décembre 2026.

- Docling : <https://docling-project.github.io/docling/>
- NATS, accusés et nouvelles livraisons : <https://docs.nats.io/learn/jetstream/acknowledgment>
- NATS JetStream : <https://docs.nats.io/nats-concepts/jetstream>
- PostgreSQL 18, décodage logique : <https://www.postgresql.org/docs/18/logicaldecoding-example.html>
- Debezium : <https://debezium.io/documentation/>
- Unicode, formes de normalisation : <https://www.unicode.org/reports/tr15/>
- WHATWG, encodages du web : <https://encoding.spec.whatwg.org/>
- Tesseract, améliorer la qualité : <https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html>
- FinePDFs : <https://huggingfacefw-finepdfsblog.hf.space/>
