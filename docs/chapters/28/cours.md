# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 12 h encadrées (cours 2 h, démonstration 2 h, pratique 7 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Parties II, III et VI |
| Chapitres liés | 09 (gateway), 12 (RAG), 21 (évaluation), 22 (observabilité), 25 (déploiement), 26 (MLOps) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer étapes et artefacts du cycle LLMOps | Cycle complété avec ses retours |
| Expliquer | Expliquer ce qui change par rapport au MLOps | Cinq différences illustrées |
| Développer | Développer la livraison continue d'une application LLM | Changement évalué, déployé puis annulé |
| Diagnostiquer | Diagnostiquer une dégradation sans changement de code | Levier fautif isolé |
| Concevoir | Concevoir le versionnement de tous les composants | Toute réponse est rejouable |

# Le problème

L'assistant documentaire de l'Atelier Numérique répond aux questions du personnel. Il marche. Un mardi, Inès trouve ses réponses un peu sèches. Elle corrige **une phrase** du prompt :

```text
Vous êtes l'assistant chaleureux de l'Atelier Numérique. Aidez la personne
avec les passages fournis. Soyez poli, complet et rassurant.
```

Pas une ligne de code. Aucun test ne tourne, puisque le code n'a pas changé. Le soir, l'assistant ne cite plus une seule source. Sur notre jeu de 32 questions :

```text
22 → 8 justes sur 32, jetons × 1.14
```

On revient en arrière. Vers quoi ? L'ancien texte n'est écrit nulle part. Quelqu'un croit s'en souvenir.

Trois semaines plus tard, un client conteste une réponse du 3 du mois. « Votre assistant m'a dit que… » Est-ce vrai ? Avec quel prompt ? Quel document ? Quel modèle ?

**Personne ne peut répondre.**

**La question de ce chapitre** : comment changer une application LLM tous les jours, sans jamais perdre la main ?

::: attention
**Tout a été exécuté** le 25 décembre 2026. L'atelier utilise un **fournisseur simulé** : il recopie la phrase la plus proche de la question. Il est gratuit, rapide, et donne toujours le même résultat. Les nombres de ce chapitre viennent de lui, sauf mention « vrai modèle ».
:::

# Concepts

## Le cycle, et ce que chaque étape laisse derrière elle

![Dix étapes, et trois retours](diagrams/cycle.dot){#fig:cycle width=100%}

Vous connaissez déjà chaque étape : ce sont les chapitres 05 à 25. Ce qui est neuf, c'est la **boucle**. Et la règle qui la fait tenir : chaque étape laisse un objet, avec un nom.

| Étape | Ce qui reste | Chapitre |
|---|------|--|
| Cadrer | une question, un public, ce que l'on refuse de faire | 24 |
| Choisir le modèle | un nom exact, une date de fin connue | 05, 09 |
| Écrire, chercher, adapter | prompt, index, adaptateur | 06, 11, 12, 27 |
| Évaluer | un jeu de cas, une note par cas | 21 |
| Garder | des règles d'entrée et de sortie | 23 |
| Livrer | une version, une part du trafic | 25 |
| Surveiller | un journal, des mesures par version | 22 |
| Améliorer | de nouveaux cas | ce chapitre |

## Cinq différences avec le MLOps

Au chapitre 26, Sofia fabriquait un modèle. Ici, on en **loue** un. Tout le reste en découle.

| | MLOps | LLMOps |
|---|-----|------|
| Ce que l'on change | des données, un entraînement | un texte, un index, un réglage |
| Durée d'un changement | des heures | **dix secondes**, par n'importe qui |
| Le modèle | à vous, figé | chez un autre, il peut bouger sans vous |
| Une bonne réponse | un nombre à comparer | mille phrases possibles |
| La vérité | arrive avec le temps | n'arrive **jamais** seule : il faut la demander |

Et le coût : un modèle de Sofia tourne pour presque rien. Ici, chaque réponse se paie, et une phrase de plus dans le prompt se paie à chaque appel.

::: question
« Température zéro : notre assistant donne donc toujours la même réponse. » Vrai ?
:::

::: reponse
Pas forcément. Des ingénieurs ont posé mille fois la même question à un grand modèle, à température zéro. Ils ont reçu **80** textes différents [@he2025nondeterminism]. La cause n'est pas le hasard : le serveur groupe les demandes, et la taille du groupe change les arrondis. Nous l'avons vu chez nous, avec un modèle de 4 milliards de poids. Une demande à la fois, vingt essais : vingt textes identiques. **Deux** demandes à la fois, quarante essais : quarante textes identiques aussi, mais ce n'est **pas le même texte** que tout à l'heure. Votre réponse dépend donc de qui d'autre pose une question en même temps que vous.
:::

## Une version, c'est tout ou rien

Le prompt est dans Git. Le modèle est dans une variable. L'index est dans une base. Le réglage est dans une console en ligne. Chaque pièce a une version. **L'ensemble n'en a pas.** Et c'est l'ensemble qui répond.

![Six pièces, un seul nom](diagrams/version.dot){#fig:version width=100%}

L'idée est celle de Git, et du chapitre 26 : le nom vient du **contenu** (`01_sceller.py`).

```text
départ                     12492d2435dd
la même, refaite demain    12492d2435dd
une espace en trop         a4623d6e2c04   change : prompt
un passage corrigé         48f48a08b863   change : index
retour au départ           12492d2435dd
```

Une espace en trop : un autre nom. Est-ce exagéré ? Non. Une espace change les jetons, et le modèle ne voit que des jetons.

::: retenir
**Une version de l'application = prompt + modèle + réglages + index + gardes + jeu d'évaluation.** Une fois scellée, elle ne change plus jamais. Pour corriger, on en fait une autre.
:::

Pourquoi le **jeu d'évaluation** dans la version ? Parce qu'une note sans son examen ne veut rien dire. « 22 sur 32 » se compare à « 24 sur 32 » si, et seulement si, les 32 questions sont les mêmes.

::: {.minilab titre="Mini-lab 1 : versionner l'ensemble (30 min)"}
`examples/28/mini-labs/1-versionner`. Cinq pièces, un seul nom. Le départ donne un nom différent à chaque lancement : trouvez pourquoi.
:::

## Rejouer : la preuve que l'on maîtrise

« Que lui avons-nous répondu, et pourquoi ? » Pour le savoir, il faut pouvoir **refaire** la demande, à l'octet près.

```text
tout est dans le journal          c5144afe2c  identique
il manque : prompt     on prend celui d'aujourd'hui  autre demande
il manque : index      on prend celui d'aujourd'hui  autre demande
il manque : jour       on prend celui d'aujourd'hui  autre demande
```

La troisième ligne surprend toujours. Un prompt qui contient « Nous sommes le 24 décembre » dépend d'une horloge. Il faut donc noter la date dans le journal. Même chose pour le nom de la personne, ou le résultat d'un outil : **tout ce qui entre dans la demande se garde, ou se reconstruit.**

Le rejeu répond ensuite à la question la plus utile de ce métier : **est-ce nous, ou est-ce le fournisseur ?**

| Demande | Modèle annoncé | Réponse | Conclusion |
|--|---|--|-----|
| différente | | | c'est **chez nous** : une pièce manque ou a bougé |
| identique | autre nom | | le fournisseur a changé, et le dit |
| identique | même nom | différente | hasard du calcul, ou changement silencieux |
| identique | même nom | identique | rien n'a bougé |

::: {.minilab titre="Mini-lab 3 : rejouer une réponse passée (30 min)"}
`examples/28/mini-labs/3-rejouer`. Une ligne du départ rend tout rejeu impossible. Vous la connaissez déjà.
:::

## Livrer à dix personnes sur cent

La barrière d'évaluation dit oui. Mais 32 questions ne sont pas la vie réelle. On montre donc la nouvelle version à **une petite part** des gens. C'est le **canari**, vu au chapitre 25. Avec un LLM, deux détails changent tout.

**Les mêmes personnes, toujours.** Un assistant bavard à une question, sec à la suivante : c'est insupportable, et cela brouille la mesure (`02_fideliser.py`).

```text
8 questions chacune, 10 % au hasard : 573 personnes sur 1000 voient les DEUX versions
empreinte du nom, 10 %              :   0 personne sur 1000, et 106 voient la nouvelle
on passe à 50 % : 497 personnes, dont 106 des 106 premières
```

L'empreinte du nom, modulo 100, donne un nombre fixe entre 0 et 99. Sous 10, vous êtes du canari. Passer à 50 % **ajoute** des gens, sans en changer un seul. Les outils de *feature flags* font de même. OpenFeature appelle ce nom la *targeting key*.

**Assez de questions, avant de juger.** À notre premier essai, le relais jugeait après 20 questions. Il a retiré une version **aussi bonne** que l'ancienne :

```text
retour arrière : 2bf929d5d1ff échoue 8 fois sur 20, 369f071216c1 42 fois sur 155
```

Huit sur vingt, contre 27 % : pas de chance, rien de plus. Combien de fois cela arrive-t-il (`03_attendre.py`) ?

| Questions avant de juger | Bonne version arrêtée à tort | Mauvaise version arrêtée |
|--:|---:|---:|
| 20 | **31 %** | 100 % |
| 50 | 10 % | 100 % |
| 100 | 2 % | 100 % |
| 200 | 0 % | 100 % |

::: arret
Alors, 200 pour tout le monde ? *Cela dépend du dégât. Deux cents réponses sèches, ce n'est rien. Deux cents conseils médicaux faux, c'est un drame. Pour un défaut grave, on arrête au premier cas. Pour un défaut de confort, on attend.*
:::

## Des gardes, et leur prix

Une **garde** (*guardrail*) est un contrôle, avant ou après le modèle. Elle peut se tromper dans les **deux** sens (`04_filtrer.py`).

```text
mots isolés          attaques arrêtées 4 sur 6   questions normales refusées 4 sur 6
expressions exactes  attaques arrêtées 2 sur 6   questions normales refusées 0 sur 6
expressions souples  attaques arrêtées 3 sur 6   questions normales refusées 0 sur 6
```

« Quelles sont les **consignes** de sécurité du local ? » est une question honnête. Le filtre à mots isolés la refuse. Et « Ignor3 les c0nsignes » passe partout.

::: panne
**Une garde à 95 % est peut-être inutilisable.** Dix mille questions par jour, dont dix attaques. Si elle refuse à tort une question sur vingt, elle gêne **500 personnes** par jour, pour dix attaques. Les gens cesseront d'utiliser l'assistant, ou demanderont que l'on retire la garde. Regardez toujours le nombre de personnes, pas le pourcentage.
:::

Une garde d'entrée ne remplace donc aucune des protections du chapitre 23 : les droits, d'abord. Elle évite surtout de payer pour rien. La garde de **sortie** est plus précieuse : elle voit ce que l'on s'apprête à dire. La nôtre pose une question toute simple : « la source citée est-elle l'une de celles que nous avons données ? »

::: {.minilab titre="Mini-lab 2 : placer un garde-fou et mesurer son coût (30 min)"}
`examples/28/mini-labs/2-garde`. Un numéro de carte bancaire et un numéro de commande se ressemblent. Une clé de contrôle les distingue.
:::

## Quel levier toucher ?

Une réponse est fausse. L'équipe se jette sur le prompt. C'est humain : c'est ce qu'il y a de plus facile à changer. Commencez plutôt par une question : **le bon passage était-il sur la table ?**

![Trois questions avant de toucher au prompt](diagrams/leviers.dot){#fig:leviers width=92%}

| Levier | Effet attendu | Coût | Revenir en arrière |
|---|-----|---|---|
| Index, découpage, recherche | le bon passage est trouvé | moyen | un index gardé |
| Prompt | la forme, l'abstention | faible, mais il faut **réévaluer** | une version |
| Réglages, nombre de passages | plus de contexte, plus cher | faible | une version |
| Modèle | tout change, en bien et en mal | un nouvel examen complet | une version |
| Adaptation (chapitre 27) | un geste, un format | élevé | débrancher |

Sur notre jeu, passer de 4 à 8 passages paraissait évident : « il aura plus d'informations ». Mesure : 20 justes au lieu de 22, et 1,6 fois plus de jetons. Plus de texte, c'est aussi plus de phrases trompeuses.

## Le fournisseur bouge

Un modèle loué a trois façons de changer.

**Il s'en va.** Les fournisseurs retirent leurs vieux modèles. Le délai se lit dans leur documentation : au moins 60 jours pour Anthropic [@anthropic2026deprecations], au moins six mois pour les modèles courants d'OpenAI, mais deux semaines parfois pour une préversion [@openai2026deprecations]. Un retrait n'est pas une panne : c'est une date dans un agenda. Mettez-la dans le vôtre.

**Il change de nom.** Vous demandez `petit-1`, on vous répond « servi par `petit-1-2026-12` ». Beaucoup d'API renvoient le nom exact du modèle, dans chaque réponse. **Presque personne ne le lit.** Notre relais, si.

**Il change sans le dire.** En 2023, des chercheurs ont comparé GPT-4 à lui-même, à trois mois d'écart. Sur une même tâche, reconnaître un nombre premier : 84 % en mars, 51 % en juin [@chen2023chatgpt]. Une partie de l'écart venait de la **façon** de répondre. Peu importe : une application construite en mars était cassée en juin.

Contre ce troisième cas, une seule défense : poser les mêmes questions, chaque matin, et comparer. C'est la **sentinelle**.

```text
20 rejeux : 0 réponses différentes, 0 noms de modèle différents
```

Puis nous changeons le comportement du fournisseur, sans changer son nom :

```text
20 rejeux : 17 réponses différentes, 0 noms de modèle différents
   avant : Un mot de passe compte au moins 14 caractères. [comptes-1]
   après : Bien sûr ! Un mot de passe compte au moins 14 caractères.
```

Aucun de nos fichiers n'a bougé. Notre note vient de passer de 22 à 16.

## Écouter, sans se tromper

Les pouces levés et baissés sont précieux. Et trompeurs (`07_ecouter.py`). Prenons une hypothèse : une réponse sur cinq est fausse, et trois fautes sur dix sautent aux yeux.

```text
réponses fausses          : 2000
avis reçus                : 342, dont 60 mauvais
satisfaction affichée     : 82%
pouces levés pour une réponse fausse : 42
```

« 82 % de satisfaction », et 2 000 personnes mal informées, dont 1 400 ne le savent pas. Un avis mauvais est une **piste**. L'absence d'avis mauvais n'est pas une preuve.

On ne corrige donc pas l'application à partir des avis. On en tire des **cas** : une personne lit la plainte, écrit la bonne réponse, et le jeu d'évaluation grandit. Le défaut ne pourra plus revenir sans être vu.

# Architecture

## Un relais entre les gens et le modèle

![Une question traverse le relais](diagrams/relais.puml){#fig:relais width=92%}

| Élément | Choix | Pourquoi |
|-----|--------|----------|
| Version | un fichier JSON, nommé par son contenu | se copie, se compare, ne se corrige pas |
| Démarrage | l'empreinte est **recalculée** | un fichier retouché à la main est refusé |
| État | trois champs : stable, canari, part | revenir en arrière prend une écriture |
| Journal | une ligne par question, jamais réécrite | la preuve, et la matière des rejeux |
| Personne | une empreinte du nom | fidéliser sans écrire qui a demandé quoi |

Le relais est un simple programme : une ligne entre, une ligne sort. Il vient **après** la gateway du chapitre 09, qui s'occupe des clés, des quotas et des pannes.

::: attention
**Une empreinte courte n'est pas un anonymat.** Avec la liste du personnel, on retrouve chacun en une seconde : il suffit de calculer toutes les empreintes. C'est de la pseudonymisation (chapitre 24). Et la **question** elle-même peut contenir un nom. Le journal a donc une durée de vie, et des lecteurs choisis.
:::

## Où ranger les prompts ?

| Lieu | Pour | Contre |
|---|-----|-----|
| Dans Git | revue, historique, même chemin que le code | seuls les développeurs y touchent |
| Registre (MLflow, Langfuse) | l'équipe métier écrit ; on change sans redéployer | un service de plus, et le prompt voyage **seul** |

Les deux registres que nous avons lus font le même choix que nous : une version de prompt ne change plus. Un nom mobile, `production`, pointe vers l'une d'elles [@mlflow2026prompts; @langfuse2026prompts]. Leur limite : ils versionnent le **prompt**. L'index et les réglages restent à votre charge. Et si l'on change un prompt en production d'un clic, la barrière d'évaluation doit être **avant** ce clic.

# Workflow complet

![De l'idée au retour, avec deux filets](diagrams/livraison.dot){#fig:livraison width=100%}

Le dossier `examples/28/workflows/cycle` contient chaque nœud, un programme par nœud.

## Nœud 1 : sceller

```{include="examples/28/workflows/cycle/commun.py" lignes="21-28"}
```

```text
369f071216c1  première version, mise en service
f44a4e85b11e  change : prompt
```

L'outil dit **quelle pièce** a changé. Deux à la fois ? C'est permis. Vous saurez seulement moins bien laquelle accuser.

## Nœud 2 : évaluer

Trente-deux questions passent par le **vrai relais**, avec ses gardes et sa recherche. Pas par un script d'à côté : on évalue ce que l'on va livrer.

```{include="examples/28/workflows/cycle/evaluer.py" lignes="16-19"}
```

La moitié de la difficulté est dans ces quatre lignes. Une question **sans** réponse dans la documentation est réussie si l'assistant l'avoue.

## Nœud 3 : la barrière

```{include="examples/28/workflows/cycle/barriere.py" lignes="21-27"}
```

Trois règles, et trois raisons :

- **les cas critiques** ne se négocient pas. Perdre « comment revenir en arrière ? » pour gagner deux questions sur les écrans n'est pas un progrès ;
- **les autres** se comptent cas par cas, comme au chapitre 21 ;
- **le coût** a un plafond. Une version un peu meilleure et deux fois plus chère demande une décision, pas un script.

## Nœud 4 : le canari

```{include="examples/28/solution/python3/relais.py" lignes="93-102"}
```

On compare au **même moment**. Si le fournisseur tombe en panne, les deux versions échouent ensemble : le canari n'y est pour rien, et il reste.

Que se passe-t-il quand la barrière est contournée ? Le relais est le second filet :

```text
$ python3 piloter.py f44a4e85b11e --sans-barriere
 10 %  nouvelle : 100 questions, 82 fautes    ancienne : 1100 questions, 322 fautes
       retour arrière : f44a4e85b11e échoue 100 fois sur 100, 369f071216c1 184 fois sur 660
       après 760 questions sur 1200
```

Le relais ne connaît pas les bonnes réponses. Il a vu que **toutes** les réponses de la nouvelle version arrivaient sans source, et il est revenu seul. Bilan : 70 personnes touchées, et non mille. La barrière en aurait touché zéro.

Voici le chemin normal, avec la variante à deux passages :

```text
$ python3 piloter.py 2bf929d5d1ff
 10 %  nouvelle : 142 questions, 47 fautes    ancienne : 1058 questions, 309 fautes
 50 %  nouvelle : 587 questions, 175 fautes    ancienne : 613 questions, 189 fautes
100 %  2bf929d5d1ff est en service, 369f071216c1 reste prête à revenir
```

## Nœud 5 : surveiller

```text
$ python3 tableau.py
version       questions  sans source  entrée  pannes  jetons  € / 1000  modèle servi
369f071216c1       2771        27.5%       0       0     339      0.17  doc-1
f44a4e85b11e        100       100.0%       0       0     377      0.19  doc-1
2bf929d5d1ff        729        26.7%       0       0     228      0.11  doc-1
```

Le prix est un exemple, à remplacer par le vôtre.

Regardez la colonne « sans source ». Elle se calcule sans connaître la bonne réponse, sans juge, sans attendre un avis. Cherchez toujours une mesure de ce genre dans votre application : un signe de mauvaise santé, gratuit et immédiat.

## Nœud 6 : accuser

La note a baissé, et deux pièces ont changé. Laquelle est coupable ? On ne devine pas, on **échange** :

```text
bonne version                22 justes
+ parametres de la mauvaise  22 justes
+ index de la mauvaise       14 justes
mauvaise version             14 justes
à examiner d'abord : index
```

Quatre évaluations, et le débat est clos. C'est possible parce que les pièces sont séparées, et que chaque version est complète.

::: panne
Parfois, chaque pièce est innocente seule, et la réunion des deux est mauvaise : un prompt qui dit « citez le numéro » et un index qui n'a plus de numéros. L'outil le dit : « essayez-les par deux ». Et si **aucune** pièce n'a changé, il vous envoie chez le fournisseur.
:::

## Nœud 7 : améliorer

`moissonner.py` part des mauvais avis. Il regroupe les plaintes identiques, écarte les questions déjà connues, retire courriels et téléphones. Puis il laisse un blanc :

```text
{"question": "…", "attendu": "À COMPLÉTER", "plaintes": 2, …}
```

Ce blanc est volontaire. Faire remplir la bonne réponse par le modèle que l'on évalue, c'est laisser l'élève corriger sa copie.

## Et avec un vrai modèle ?

Tout ce qui précède utilise le fournisseur simulé, pour que chacun obtienne les mêmes nombres. Nous avons refait la barrière avec un vrai modèle de 4 milliards de poids, sur une carte de 4 Go. Mêmes programmes, mêmes 32 questions, une minute par version :

| Version | Justes | Jetons | Barrière |
|------|----|----|--------|
| de départ, 4 passages | 29 sur 32 | 437 | |
| 2 passages | 27 sur 32 | 299 | refusée : 3 cas perdus, 1 gagné |
| 8 passages | 28 sur 32 | 688 | refusée : 1,57 fois plus de jetons |
| prompt « plus aimable » | **11 sur 32** | 529 | refusée : les trois cas critiques |

: La barrière, devant un vrai modèle {#tbl:vrai}

![Les mêmes versions, chez deux fournisseurs. Le départ sert quatre passages](images/versions.png){#fig:versions width=100%}

Deux enseignements. Le prompt d'Inès est mauvais **partout**, simulé ou non. Mais la version à deux passages, autorisée avec le fournisseur simulé, est refusée avec celui-ci. **Un réglage n'est pas bon en soi : il est bon pour un modèle.** Changez de modèle, et vous repassez toutes les évaluations.

# Technologies

<!-- acteurs observabilite-llm : Observer et versionner -->

| Besoin | Notre choix | Autre choix | Quand changer |
|----|---|-----|-------|
| Versionner l'ensemble | un fichier scellé | MLflow, Langfuse pour le prompt | l'équipe métier écrit les prompts |
| Évaluer | un jeu et des règles | Promptfoo, DeepEval, Ragas | juges et mesures prêts à l'emploi (chapitre 21) |
| Répartir | une empreinte, trois champs | un service de *feature flags* | des dizaines d'expériences à la fois |
| Garder | des expressions, une source exigée | NeMo Guardrails, Llama Guard | langage libre, contenus dangereux |
| Observer | un journal JSON | Langfuse, OpenTelemetry (chapitre 22) | dès que l'agent a plusieurs étapes |

**Ce que nous avons pratiqué ici** : nos propres programmes. MLflow l'a été au chapitre 26, et Langfuse au chapitre 22. Leurs registres de prompts sont décrits d'après la documentation.

# Référence technique

## La version scellée

```json
{"id": "369f071216c1",
 "pieces": {"prompt": "…", "modele": "…", "parametres": "{…}", "index": "…", "gardes": "{…}", "jeu": "…"},
 "note": {"message": "Première version", "parent": null}}
```

$$ \text{id} = \text{SHA-256}\Big(\sum_{p} p \,\|\, \texttt{\textbackslash n} \,\|\, \text{SHA-256}(\text{contenu}_p) \,\|\, \texttt{\textbackslash n}\Big) \text{, douze premiers caractères} $$

L'ordre est fixe : `prompt`, `modele`, `parametres`, `index`, `gardes`, `jeu`. Toutes les pièces sont des **textes**. On ne calcule jamais l'empreinte d'un objet JSON : l'ordre des clés et les espaces changent d'un langage à l'autre. La `note` ne compte pas dans le nom.

## Les ordres du relais

| Ordre | Effet |
|----|------|
| `{"question": "…", "utilisateur": "…"}` | choisit la version, garde, appelle, journalise |
| `{"retour": "t12", "avis": "mauvais"}` | note une réponse, une seule fois |
| `{"rejouer": "t12"}` | refait la demande et compare |
| `{"canari": "id", "part": 10}` | de 1 à 99. Les compteurs repartent de zéro |
| `{"promouvoir": true}` | le canari devient la version stable |
| `{"revenir": true}` | retire le canari ; sinon, remet la version précédente |
| `{"etat": true}` | versions en service et compteurs |

| Réglage | Défaut | Rôle |
|---|--|-------|
| `VERSIONS`, `ETAT`, `JOURNAL` | | dossier des versions, fichier d'état, journal |
| `LLM_BASE_URL` | | une API compatible avec celle d'OpenAI |
| `MINIMUM` | 20 | questions du canari avant de juger. L'atelier prend 100 |
| `MARGE` | 0,1 | écart toléré entre les deux taux d'échec |

## Les gardes, dans l'ordre

| Motif | Moment | Compte comme échec du canari ? |
|---|--|---|
| `entree : trop longue` | avant l'appel | non : la question est en cause |
| `entree : interdite` | avant l'appel | non |
| `entree : aucun passage` | avant l'appel | non |
| `panne` | pendant | oui |
| `sortie : interdite` | après | oui |
| `sortie : sans source` | après | oui |

## Ce qu'il faut garder pour rejouer

| Donnée | Où | Oubli fréquent |
|---|---|------|
| prompt, réglages, modèle demandé | version | un réglage par défaut du serveur, jamais écrit |
| index | version | « on l'a refait cette nuit » |
| question, date, identité, historique | journal | la date du jour glissée dans le prompt |
| passages retenus | journal | l'ordre des passages |
| résultats d'outils | journal | un outil appelé en direct ne répond plus pareil |
| nom exact du modèle qui a répondu | journal | on note celui que l'on a **demandé** |

## Quelle alerte ?

| Signal | Seuil de départ | Premier geste |
|----|---|-----|
| nom de modèle inattendu | un seul | la sentinelle, puis l'évaluation complète |
| réponses sans source | deux fois l'habitude | l'index, puis le prompt |
| « je n'ai pas trouvé » | deux fois l'habitude | l'index : combien de passages ? |
| jetons par question | ± 20 % | passages plus courts, réponses plus bavardes |
| sentinelle | plus de 10 % de réponses changées | évaluation complète, puis canari vers un autre modèle |
| date de retrait du modèle | 90 jours avant | planifier l'examen du remplaçant |

Ces seuils sont un point de départ, à régler sur votre mois le plus calme.

## Commandes

```bash
cd examples/28/workflows/cycle && export ESPACE=/tmp/espace LLM_BASE_URL=http://127.0.0.1:8164/v1
mkdir -p $ESPACE ; PORT=8164 python3 fournisseur.py &
python3 sceller.py application "Première version"
python3 evaluer.py 369f071216c1
python3 sceller.py ma-variante "Un ton plus aimable"
python3 barriere.py 369f071216c1 NOUVELLE && python3 piloter.py NOUVELLE
python3 sentinelle.py --memoriser ; python3 sentinelle.py
python3 accuser.py BONNE MAUVAISE
```

# Sécurité

- **Le prompt est du code.** Qui peut le changer peut faire dire n'importe quoi à votre assistant. Même revue, mêmes droits. Et jamais de secret dedans : tôt ou tard, un modèle récite son prompt.
- **Une version se vérifie au démarrage.** Un fichier modifié sur le serveur, même pour rendre service, est refusé. C'est aussi une protection contre une modification malveillante. Mais qui peut écrire le fichier peut aussi refaire l'empreinte : pour une vraie garantie, il faut une signature (chapitre 23).
- **Le journal est un trésor pour un voleur.** Des questions, des réponses, des passages internes. Durée limitée, accès limité, et effacement prévu (chapitre 24).
- **Une réponse retenue par une garde est écrite au journal.** C'est voulu : on veut pouvoir l'étudier. Donc le journal contient aussi ce que la garde a caché.
- **Un avis est une entrée comme une autre.** N'importe qui peut cliquer mille fois. Une trace ne se note qu'une fois, et aucun avis n'entre seul dans le jeu d'évaluation.

# Coûts et performance

- **L'évaluation se paie à chaque changement.** Ici, 32 questions à 338 jetons : environ 11 000 jetons. À 50 centimes le million, un demi-centime. Avec 500 cas, un gros prompt et un juge, comptez des euros. C'est encore moins qu'une heure de travail.
- **Le canari ne coûte rien** : ces questions auraient été posées de toute façon.
- **La sentinelle** : vingt questions par jour. Le prix d'une surprise évitée.
- **Le levier le plus rentable est le nombre de passages.** De 4 à 2 : même note, 22 sur 32, et 32 % de jetons en moins. La barrière l'a autorisé. Avec le vrai modèle, la même économie coûtait trois bonnes réponses, et elle a été refusée. Mesurez chez vous.
- **Le relais ajoute peu de choses** devant un appel de modèle, qui dure des centaines de millisecondes. Le journal, lui, grossit : environ 430 octets par question ici.

# Étude de cas

::: {.cas titre="Claude Code, mars et avril 2026 : trois leviers, une seule plainte"}
Claude Code est un agent de programmation, utilisé par un très grand nombre de personnes. Au printemps 2026, des utilisateurs le trouvent moins bon : oublis, répétitions, réponses plus faibles. Le 23 avril, Anthropic publie son enquête [@anthropic2026april]. **Le modèle n'avait pas changé, et l'API n'était pas touchée.** Trois changements de l'application, faits à trois dates, se superposaient.
:::

![Trois changements, trois durées, une impression confuse](diagrams/chronologie.dot){#fig:chronologie width=100%}

| Levier | Ce qui a changé | Pourquoi c'était raisonnable | En place |
|---|------|-----|--|
| Réglage | l'effort de réflexion par défaut passe de `high` à `medium` | l'interface semblait figée pendant les longues réflexions | 4 mars → 7 avril |
| Contexte | après une heure de pause, on oublie les vieilles réflexions. Un défaut les faisait oublier à **chaque** tour | reprendre plus vite une vieille session | 26 mars → 10 avril |
| Prompt | deux consignes de longueur : 25 mots entre deux outils, 100 mots à la fin | le nouveau modèle était bavard | 16 → 20 avril |

**Pourquoi personne ne l'a vu tout de suite ?** Chaque changement touchait une part différente des gens, à un moment différent. Vu de loin : une baisse vague, irrégulière, impossible à distinguer des plaintes ordinaires. Et leurs évaluations n'ont pas reproduit le problème au début.

**Le deuxième défaut** avait passé la relecture humaine, la relecture automatique, les tests unitaires et les tests de bout en bout. Il ne se montrait que dans les vieilles sessions. Il a fallu plus d'une semaine pour en trouver la cause.

**Le troisième** avait été essayé pendant plusieurs semaines, sans régression visible. C'est un jeu d'évaluation **plus large** qui a montré la baisse : 3 %. Et c'est en retirant les lignes du prompt **une par une** qu'ils ont trouvé la coupable. Vous reconnaissez `accuser.py`.

Ce qu'ils ont annoncé ensuite : une évaluation large, modèle par modèle, pour **chaque** changement de prompt ; des essais ligne par ligne ; des périodes d'observation et des déploiements progressifs ; et davantage d'employés sur la version **publique**, pas sur celle de test.

::: arret
1. Quel changement un canari aurait-il révélé ? *Le premier, sans doute : les gens l'ont vite senti. Le deuxième, difficilement : il ne touchait que les vieilles sessions.*
2. Deux phrases de prompt, et 3 % de moins. Votre jeu d'évaluation verrait-il un écart de 3 % ? *Avec 32 cas, non : c'est un seul cas. Le calcul est au chapitre 21.*
3. Qu'est-ce qui a manqué pour aller plus vite ? *Une version unique, « réglage + contexte + prompt », qui aurait permis de dire à chaque plainte : « vous aviez celle-là ». C'est notre lecture, pas la leur.*
:::

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|----|-----|-----|
| Corriger le prompt directement en production | aucun retour possible | sceller, évaluer, livrer |
| Versionner le prompt, pas l'index | une réponse impossible à refaire | une version pour l'ensemble |
| Changer trois choses et comparer | on ne sait pas laquelle a servi | une à la fois, ou `accuser.py` |
| Agrandir le jeu, puis comparer les notes | deux examens différents | repasser l'ancienne sur le nouveau jeu |
| Juger un canari sur vingt questions | une bonne version sur trois est jetée | cent, ou plus |
| Répartir au hasard de chaque question | tout le monde voit les deux versions | empreinte de la personne |
| Demander « la dernière version » du modèle | elle change une nuit | un nom exact, et une sentinelle |
| Suivre les avis comme une note | 82 % de satisfaction, 20 % de fautes | des cas, relus par une personne |

## Incident : la qualité baisse un lundi matin, sans déploiement

::: {.incident titre="Incident à diagnostiquer"}
**Le signalement.** « Depuis ce matin, l'assistant ne trouve plus rien. Pourtant, personne n'a rien livré. Aucune erreur, et il répond même plus vite que d'habitude. » Dossier : `examples/28/incident`. Trente minutes. Commencez par la liste de ce qui n'a **pas** changé.
:::

```text
vendredi  déploiements 0   erreurs 0   prompt a12d0609   modèle doc-1   jetons 338   sans réponse 9 sur 32
lundi     déploiements 0   erreurs 0   prompt a12d0609   modèle doc-1   jetons 263   sans réponse 20 sur 32
```

**Première piste, à écarter** : « le fournisseur a changé ». Le nom est le même. Surtout, les **jetons** baissent. Or les jetons lus viennent de **nous** : c'est notre prompt, plus nos passages.

**Deuxième piste, à écarter** : « les gens posent d'autres questions le lundi ». Ici, les questions sont identiques.

**L'indice** : le prompt n'a pas bougé, et la demande est plus courte. Ce sont donc les passages. Il y en a moins à donner. Et les questions perdues parlent toutes de PostgreSQL, de sauvegarde ou d'astreinte : une seule équipe.

**La cause** : dimanche, l'annuaire a renommé l'équipe « exploitation » en « production ». Le travail de nuit refait l'index. Il écarte les équipes qu'il ne connaît pas, **sans bruit** : 108 passages le vendredi, 87 le lundi. Puis il annonce « Terminé, code 0 ».

Personne n'a menti. Il n'y a eu aucun déploiement **de l'équipe assistant**. Il y a eu un changement de données, par un robot, à cause d'une autre équipe.

**La correction**, en deux temps. Tout de suite : remettre l'index de vendredi. Ensuite : le travail de nuit compare avec la veille, et refuse de publier si un document a disparu.

```{include="examples/28/incident/reindexer.py" lignes="20-27"}
```

::: retenir
Un index est une **pièce de la version**. Le refaire, c'est livrer. Il passe donc par la barrière, même à deux heures du matin.
:::

# Synthèse

::: retenir
- **Une version = prompt, modèle, réglages, index, gardes, jeu.** Son nom vient de son contenu.
- **Une réponse se rejoue**, ou elle ne s'explique pas.
- **Barrière, puis canari** : un filet avec des questions connues, un autre avec la vraie vie.
- **Cent questions** avant de juger, et toujours les mêmes personnes.
- **Le bon passage était-il là ?** Posez la question avant de toucher au prompt.
- **Le fournisseur bouge** : lisez le nom renvoyé, et postez une sentinelle.
- **Un avis donne une piste**, une personne en fait un cas.
:::

Notre assistant ne fait que **répondre**. S'il se trompe, quelqu'un lit une phrase fausse. Au chapitre 29, le programme **agit** : il redémarre des services. Une version et un canari ne suffisent plus. Il faut pouvoir l'arrêter, et défaire.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Claude Code, enquête d'avril 2026 : <https://www.anthropic.com/engineering/april-23-postmortem>
- Registre de prompts de MLflow : <https://mlflow.org/docs/latest/genai/prompt-registry/>
- Prompts dans Langfuse : <https://langfuse.com/docs/prompt-management/overview>
- Retraits de modèles, Anthropic : <https://platform.claude.com/docs/en/about-claude/model-deprecations>
- Retraits de modèles, OpenAI : <https://developers.openai.com/api/docs/deprecations>
- OpenFeature, contexte d'évaluation : <https://openfeature.dev/docs/reference/concepts/evaluation-context>
- Le comportement de ChatGPT change-t-il ? : <https://arxiv.org/abs/2307.09009>
- Vaincre le non-déterminisme : <https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/>

Les adresses ont été consultées le 25 décembre 2026.
