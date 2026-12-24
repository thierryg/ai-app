# Le problème

## « 2 jours », dit l'assistant

- Question : délai de livraison du SW-4632-C ?
- Réponse : **2 jours**, d'un ton sûr
- Vérité : **3 jours**
- À qui la faute ?

::: notes
**À dire** : Laisser les étudiants accuser le modèle. Ne pas répondre encore.

**Question à poser** : Qui accusez-vous en premier ?

**Durée** : 3 minutes.
:::

## Le document, coupé en deux

```text
…SW-4631-C… Délai de livraison : 2 jours.
Commutateur réseau 48 ports, référence SW-4632-C.
Ce modèle relie les
--------------------------- coupure à 500 caractères
appareils d'un étage… Délai de livraison : 3 jours.
```

- L'erreur était là **avant** la question

::: notes
**À dire** : 01_decoupage_naif.py. Le modèle a pris le seul délai visible.

**Question à poser** : Un meilleur modèle aurait-il trouvé ?

**Durée** : 5 minutes.
:::

# Le RAG naïf

## L'examen à livre ouvert

![](diagrams/naif.dot){width=100%}

::: notes
**À dire** : De mémoire, on répond ce qu'on croit savoir. Livre ouvert, on répond ce qu'on lit.

**Question à poser** : Pourquoi ne pas réentraîner le modèle chaque lundi ?

**Durée** : 4 minutes.
:::

## Quatre endroits où se tromper

![](diagrams/erreurs.dot){height=78%}

::: notes
**À dire** : Suivre le tuyau, comme un plombier. Chaque question se vérifie sans opinion.

**Question à poser** : La preuve est transmise, la réponse est fausse : où est la panne ?

**Durée** : 7 minutes.
:::

## Un jeu qui ressemble à la vraie vie

| Genre | Nombre | Il éprouve |
|---|---|---|
| simple | 16 | la base |
| plusieurs | 12 | relier deux documents |
| suite | 8 | la conversation |
| synthèse | 4 | tout le corpus |
| absente | 14 | savoir se taire |

::: notes
**À dire** : Pour chaque question, la preuve est connue d'avance.

**Erreur fréquente** : oublier les questions sans réponse.

**Durée** : 5 minutes.
:::

# Améliorer, une chose à la fois

## Le tableau qui guide tout

| Étape | Preuve trouvée | Justes |
|---|---|---|
| 0. naïf | 28 / 36 | 36 / 54 |
| 1. découpage | 30 | 43 |
| 2. hybride | 30 | 42 |
| 3. reranking | 33 | 47 |
| 4. réécriture | **36** | **48** |
| 5. correction | 36 | 48 |

::: notes
**À dire** : Modèle 4B, 54 questions. Une seule chose change par ligne. Le découpage rapporte le plus, et ne coûte rien.

**Question à poser** : Quelle ligne garderiez-vous ?

**Durée** : 6 minutes.
:::

## Un coupable par erreur

| Étape | découpage | recherche | génération | hors corpus |
|---|---|---|---|---|
| 0 | 1 | **10** | 2 | 5 |
| 3 | 0 | 4 | 1 | 2 |
| 5 | 0 | 1 | **3** | 2 |

::: notes
**À dire** : 02_ou_est_l_erreur.py relit les réponses enregistrées. Le coupable change en route.

**Question à poser** : Que travailler à l'étape 0 ? À l'étape 5 ?

**Durée** : 5 minutes.
:::

## Parent-enfant

- Une phrase se **cherche** bien
- Une section se **lit** bien
- Chercher l'enfant, transmettre le parent
- 6 mots trouvés, 50 transmis

::: notes
**À dire** : Exemple : « trois appareils », et la règle des 60 jours juste à côté.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : parent-enfant

- Couper en phrases
- Noter, puis rendre des parents distincts
- Trouver pourquoi la seconde question échoue

::: notes
**À dire** : 30 minutes. Compter les mots ne suffit pas : « personne » est partout.

**Durée** : 2 minutes.
:::

## « Et on les garde longtemps ? »

- Illisible sans la conversation
- **Réécrire** : une question complète
- **Décomposer** : une recherche par information
- Réunir à tour de rôle

::: notes
**À dire** : Faire réécrire la question par un étudiant, à l'oral.

**Question à poser** : Combien de recherches pour « un vol, et un téléphone perdu » ?

**Durée** : 5 minutes.
:::

## Entre deux sujets

```text
une seule recherche : matériel, accueil du support
deux recherches     : vol du poste | téléphone perdu
```

- Un seul vecteur tombe **entre** les deux
- Deux vecteurs tombent juste

::: notes
**À dire** : 03_tour_de_role.py. Dessiner les deux axes au tableau.

**Durée** : 4 minutes.
:::

## Quand la réécriture dérive

- « Trompé plusieurs fois de **code** »
- Réécrit : « corriger des erreurs de **code** »
- La bonne réponse disparaît
- Remède : **garder la question d'origine**

::: notes
**À dire** : Exemple réel, avec le modèle de 2 milliards de paramètres.

**Erreur fréquente** : remplacer la question par sa réécriture.

**Durée** : 5 minutes.
:::

## Mini-lab 2 : réécrire

- Écrire la consigne
- JSON coupé, liste vide : chercher quand même
- Fusionner à tour de rôle

::: notes
**À dire** : 30 minutes. La réécriture est un confort, pas une condition.

**Durée** : 2 minutes.
:::

# Prouver

## Un extrait, mot pour mot

- « Citez vos sources » : il citera, parfois à tort
- Demander un **extrait recopié**
- Vérifier par programme : une recherche de texte
- Lisser la casse et les espaces, rien de plus

::: notes
**À dire** : Trop lisser, et 15 minutes finit par ressembler à 30.

**Question à poser** : Que vaut un extrait vide ?

**Durée** : 5 minutes.
:::

## Mini-lab 1 : citations

- Vraie, absente, ou mauvais passage
- Un seul chiffre change : à refuser
- Le piège de l'extrait vide

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Une source vraie, une réponse fausse

- Question : prix de l'onduleur ?
- Réponse : « il coûte **1 000 VA** »
- Extrait cité : exact, mot pour mot
- L'extrait **ne répond pas** à la question

::: notes
**À dire** : La vérification prouve que la source existe, pas qu'elle est comprise.

**Question à poser** : Quel contrôle manque ?

**Durée** : 5 minutes.
:::

## L'ordre des champs

```json
{"citations": ["Délai de livraison : 3 jours."],
 "trouve": false,
 "reponse": "Le délai est de 3 jours."}
```

- Il s'est prononcé **avant** de répondre
- Preuves, réponse, **puis** verdict

::: notes
**À dire** : Un modèle écrit de gauche à droite. Sortie réelle, abrégée.

**Question à poser** : Où placeriez-vous « trouve » ?

**Durée** : 5 minutes.
:::

## Choisir où va l'erreur

- Petit modèle, étape 3 : 27 réponses « complètes »
- Les 27 sont **justes**
- 20 « partielles » : du bon, et toutes les inventions
- L'erreur ne disparaît pas, elle change de case

::: notes
**À dire** : L'étiquette fiable vaut mieux que l'assurance permanente.

**Question à poser** : Que doit faire la personne devant « partiel » ?

**Durée** : 4 minutes.
:::

## Le goulot se déplace

| Justes sur 54 | ét. 0 | ét. 1 | ét. 3 | ét. 4 | ét. 5 |
|---|---|---|---|---|---|
| Qwen3.5 2B | 37 | 35 | 39 | 38 | 37 |
| Qwen3.5 4B | 36 | 43 | 47 | **48** | 48 |

::: notes
**À dire** : À l'étape 4, toutes les preuves arrivent aux deux. Le petit ne sait pas s'en servir.

**Question à poser** : Où est le goulot, pour chacun ?

**Durée** : 5 minutes.
:::

## Se méfier de son propre score

- Consignes ajustées en lisant ces 54 questions
- 20 questions gardées en **réserve**
- Mesurées une fois : 17, 19, 20, 20 sur 20
- La conclusion tient

::: notes
**À dire** : Étapes 0, 3, 4 et 5, modèle 4B. Même idée que le jeu de test en apprentissage.

**Erreur fréquente** : régler et noter sur le même jeu.

**Durée** : 4 minutes.
:::

# Relier et survoler

## Cinq documents, une réponse

- « Quand l'astreinte est-elle appelée ? »
- Disque plein, sauvegarde trop longue, correctif…
- Aucun fragment ne contient tout
- Cinq passages ne suffisent pas

::: notes
**À dire** : Annoncer les trois familles : résumés, graphe, base de données.

**Durée** : 4 minutes.
:::

## RAPTOR : chercher dans les résumés

![](diagrams/raptor.dot){width=88%}

::: notes
**À dire** : De quoi parle ce livre ? On lit les résumés. Quelle est la prime ? On lit la page.

**Question à poser** : Que faut-il refaire quand un document change ?

**Durée** : 5 minutes.
:::

## GraphRAG : suivre les fils

- Extraire des entités et des relations
- **Local** : partir d'une entité, lire ses voisines
- **Global** : résumer des communautés
- Dépôt de Microsoft : surtout en maintenance

::: notes
**À dire** : L'enquêteur et son mur de photos. LightRAG et LlamaIndex restent actifs.

**Durée** : 5 minutes.
:::

## Notre petit graphe

```text
astreinte — donne droit à une prime de 280 euros — prime
astreinte — déclenche alerte vers — sauvegarde
astreinte — Interdire — incident
```

- 9 fragments atteints sur 11, contre 5 au plus
- Un lien juste, un à l'envers, un absurde
- 579 secondes pour 48 fragments

::: notes
**À dire** : 05_graphe.py, extraction par le modèle 4B.

**Question à poser** : Lequel des trois liens est juste ?

**Durée** : 5 minutes.
:::

## Ce que disent les études

| Méthode | Comparer | Sans réponse | Temps | Tout |
|---|---|---|---|---|
| RAG | 57,6 | **96,0** | 30,7 | 67,0 |
| Graphe, local | 60,6 | 80,1 | 50,6 | **69,0** |
| Graphe, global | **64,0** | 19,3 | **53,3** | 64,4 |

::: notes
**À dire** : MultiHop-RAG, Han et ses collègues. Construction : 135 s contre 5 560 s.

**Question à poser** : Que se passe-t-il quand il n'y a pas de réponse ?

**Durée** : 6 minutes.
:::

## Compter n'est pas chercher

- « Combien de claviers en moins de 4 jours ? »
- Le RAG en lit 5, il y en a 15
- SQL : **5 claviers**, exact
- Lecture seule, si le modèle écrit la requête

::: notes
**À dire** : 04_tableau.py.

**Erreur fréquente** : faire compter un RAG.

**Durée** : 4 minutes.
:::

# Contrôler et corriger

## Trois regards critiques

- **CRAG** : un évaluateur juge les passages
- **Self-RAG** : un modèle entraîné à s'annoter
- **Agentique** : la recherche est un outil
- Le nôtre : une correction, pas davantage

::: notes
**À dire** : Self-RAG demande de réentraîner. Les autres s'ajoutent autour d'un modèle ordinaire.

**Question à poser** : Quand laisser le modèle conduire ?

**Durée** : 5 minutes.
:::

## Une correction, ou renoncer

![](diagrams/correctif.dot){height=78%}

::: notes
**À dire** : Le contrôle est un programme. Au second échec, on le dit.

**Durée** : 5 minutes.
:::

## Lire rend trop sûr de soi

| Abstention, en 2024 | Sans passages | Avec |
|---|---|---|
| Claude 3.5 Sonnet | 84,1 % | 52 % |
| GPT-4o | 34,4 % | 31,2 % |
| Gemini 1.5 Pro | 100 % | 18,6 % |

::: notes
**À dire** : Joren et ses collègues, contexte suffisant. Voir du texte donne confiance, même hors sujet.

**Question à poser** : Que devient votre assistant sur une question hors corpus ?

**Durée** : 5 minutes.
:::

# En vrai

## Qui parle à qui ?

![](diagrams/question.puml){height=78%}

::: notes
**À dire** : Le jeton de la personne va jusqu'à la recherche. L'assistant n'a aucun droit propre.

**Durée** : 5 minutes.
:::

## Montrer la preuve

![](images/assistant.png){height=76%}

::: notes
**À dire** : L'étiquette dit la confiance, l'extrait montre la preuve.

**Question à poser** : Que lit la personne en premier ?

**Durée** : 4 minutes.
:::

## Incident : trop serviable

- Nouvelle consigne, réponses mieux notées
- Des salariés réclament des congés **inventés**
- 30 questions, avant et après
- Quel test l'aurait arrêté ?

::: notes
**À dire** : 30 minutes. Séparer les questions qui ont une réponse des autres.

**Durée** : 3 minutes.
:::

## La même chaîne, avec LlamaIndex

- Moins de 40 lignes
- **47 justes sur 54**, comme notre étape 3
- « Sous 48 heures [1] » : le document dit « dans l'heure »
- Consignes en anglais, cachées

::: notes
**À dire** : Un numéro ne se vérifie pas, un extrait oui.

**Question à poser** : Que gagne-t-on, que perd-on ?

**Durée** : 4 minutes.
:::

## Étude de cas : GOV.UK Chat

- 26 000 questions, deux essais publics
- Justesse : de 76 % à **90 %**
- Réponse partielle plutôt que trompeuse
- 10,7 secondes, assumées

::: notes
**À dire** : Équipe publique britannique, 2023 à 2026. Demander une précision : 88 % de réponses.

**Question à poser** : Ouvririez-vous à 90 % ?

**Durée** : 7 minutes.
:::

## Quelle architecture ?

![](diagrams/choix.dot){height=78%}

::: notes
**À dire** : Partir de la question, pas de la mode.

**Durée** : 5 minutes.
:::

## À retenir

- Chercher la preuve avant d'accuser le modèle
- Un extrait se vérifie par programme
- « Partiel » et « absent » sont de bonnes réponses
- Une seule amélioration à la fois
- Garder des questions en réserve

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- RAG naïf, puis cinq étapes
- Une mesure par étape
- 21 tests communs, trois langages
- À la fin : quelle étape vaut son prix ?

::: notes
**À dire** : 4 heures, sur deux séances.

**Durée** : 2 minutes.
:::
