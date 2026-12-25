# Fiche du chapitre

| | |
|---|---|
| Niveau | Expert |
| Durée | 20 h encadrées (cours 1 h, pratique 16 h, évaluation 3 h) et 16 h personnelles |
| Prérequis | Chapitres 25 (Kubernetes), 28 (LLMOps), 29 (AgentOps), 30 (AIOps) |
| Livrables | un dépôt, huit documents, une soutenance |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|---|---|---|
| Connaître | Citer les livrables et les critères de notation | Plan de travail validé |
| Expliquer | Expliquer ses choix devant un jury | Réponses appuyées sur des mesures |
| Développer | Développer une plateforme complète et testée | Déploiement depuis un clone neuf |
| Diagnostiquer | Diagnostiquer un incident surprise | Service rétabli, retour d'expérience |
| Concevoir | Concevoir une architecture justifiée | Un dossier qu'une autre équipe peut reprendre |

# Le problème

Nous avons fait pour ce chapitre ce que vous allez faire : présenter le fil rouge, notre plateforme, à une recette. **Une recette**, au sens des ingénieurs, est l'examen d'un travail avant de l'accepter.

Des centaines de tests passaient. Voici la dernière ligne de la recette :

```text
{"verdict": "à compléter", "tenues": 6, "exigences": 7, "ouvertes": 1, "reste": ["E6", "M3", "D1"]}
```

Quand la base de données s'arrêtait, notre assistant raccrochait au nez de l'utilisateur. Trente-deux chapitres de travail, et personne ne l'avait vu.

::: question
« Avec autant de tests, comment est-ce possible ? »
:::

::: reponse
Chaque test vérifiait une pièce. Le stockage, dans les tests, était une mémoire qui ne tombe jamais en panne. Personne n'avait posé la question **à l'ensemble** : que voit l'utilisateur quand la base meurt ?
:::

**La question de ce chapitre** : comment prouver, et pas seulement affirmer, qu'un système est prêt ?

::: attention
**Ce qui a été exécuté**, le 25 décembre 2026, sur un poste : la recette complète, plusieurs fois, avec un modèle **factice** qui répond en 300 ms. Elle juge la plateforme, pas l'intelligence des réponses. Les nombres des exemples de coût et de choix sont **inventés** : ils montrent un calcul, à refaire avec les vôtres.
:::

# Concepts

## Vingt-quatre ateliers, un seul projet

![Construire n'est que la moitié du chemin](diagrams/parcours.dot){#fig:parcours width=100%}

Regardez ce qui vient après la « revue » : plus de la moitié des étapes. Rendre sûr, livrer, réparer, défendre. Les projets étudiants s'arrêtent souvent à la troisième case. Les projets d'entreprise y meurent.

La flèche en pointillé est la plus utile. À mi-parcours, vous **renoncez** à quelque chose. Par écrit, avec la raison.

## Une exigence se mesure

« Le système doit être rapide. » Tout le monde est d'accord, et le jour de la livraison, personne ne l'est plus. Posez toujours la même question : **comment saurons-nous que c'est faux ?**

```text
refusée  Le système doit être rapide et robuste.
         - « rapide » : à partir de combien ?
         - « robuste » : à partir de combien ?
acceptée 95 % des réponses arrivent en moins de 4 secondes, avec 10 personnes à la fois.
acceptée Aucune commande n'est exécutée sans l'accord d'une personne : test A7.
```

Ce petit programme (`01_exigence.py`) ne comprend rien au français. Il cherche des mots vagues, et l'absence de nombre. Il arrête déjà la plupart des mauvaises exigences.

Un détail compte dans la deuxième phrase acceptée : « avec 10 personnes à la fois ». Un temps de réponse sans charge annoncée ne veut rien dire.

## Choisir, et dire ce que l'on a écarté

Trois architectures, quatre critères, des poids, une moyenne (`02_choix.py`) :

```text
API hébergée   6.18
modèle local   6.91
hybride        6.45
gagnant : modèle local
```

::: question
« C'est objectif, puisque c'est calculé ? »
:::

::: reponse
Non. Changez un seul poids : si « données chez nous » passe de 3 à 2, l'API hébergée gagne. Le tableau ne décide pas. Il montre **de quoi la décision dépend**. Ici, la vraie discussion porte sur la valeur de vos données, et sur rien d'autre.
:::

Une décision s'écrit en une page : la question, ce que l'on a écarté et **ce que cela avait de mieux**, le prix du choix, ce qui prouverait que l'on a eu tort. Le modèle est dans `examples/33/dossier/3-decision.md`, un exemple réel à côté.

## Compter, heures comprises

`03_couts.py` compare un modèle hébergé, payé à l'usage, et une machine louée :

```text
   10000 questions par mois   hébergé     305   local    1620
  200000 questions par mois   hébergé    2680   local    1620
égalité à 115 200 questions par mois
sans compter les heures : 72 000
```

La dernière ligne est l'erreur la plus répandue. Une machine demande des mises à jour, des sauvegardes, une personne. Sans compter ces heures, on croit gagner bien avant de gagner vraiment.

## Une menace sans test est une intention

Pour chaque menace, multipliez la vraisemblance par la gravité, de 1 à 5 chacune. Puis demandez : quelle parade, et **quel test** ? (`04_menaces.py`)

```text
promise    9  un agent boucle et vide le budget
ouverte    8  le fournisseur du modèle est en panne
prouvée   16  un document contient un ordre caché
```

La première ligne a une parade : « dix étapes au plus ». Personne n'a vérifié qu'elle fonctionne. Elle est donc **promise**, pas prouvée.

Notre règle : à partir de 15, personne n'accepte le risque d'une signature. Il faut une parade testée, ou le projet s'arrête.

## La charge : l'attente explose avant la limite

Un modèle traite une demande à la fois, en trois secondes. Il pourrait donc en servir vingt par minute. Que se passe-t-il à dix-neuf ?

![Une place, ou deux : la même demande, une autre attente](images/charge.png){#fig:charge width=88%}

```text
demandes    occupation   médiane     95 %      95 % avec deux places
  4 par min       20%       2.6 s    11.3 s       9.1 s
 16 par min       80%      10.1 s    39.7 s      10.4 s
 19 par min       95%      34.9 s   130.0 s      11.0 s
```

Pensez à la caisse d'un magasin. Les clients n'arrivent pas toutes les trois minutes exactement : ils arrivent par paquets. Plus la caisse est occupée, moins elle rattrape son retard.

- **Ne remplissez jamais une place à plus de 70 %** environ.
- **Deux places valent bien plus que deux fois une place** : la file se vide deux fois plus vite, et un client long ne bloque plus tout le monde.

C'est une simulation, avec un hasard fixé (`05_charge.py`). Vos durées ne suivront pas la même loi. La forme de la courbe, si.

## Seul, ou à plusieurs

Seize heures d'ateliers. À plusieurs, avec un nombre idéal de mains : neuf heures, pas moins (`06_planning.py`). Certaines étapes en attendent d'autres, et aucune embauche n'y change rien.

Les étapes qui **peuvent glisser** sont les menaces, les coûts, l'évaluation et l'observabilité. Ce sont exactement celles que l'on oublie. Donnez-leur un nom dans l'équipe dès le premier jour.

::: arret
1. « L'interface doit être simple. » Réécrivez. *Exemple : quatre personnes sur cinq envoient leur première demande en moins d'une minute, sans aide.*
2. Votre modèle est occupé à 90 %. On vous propose un modèle 10 % plus rapide, ou une deuxième machine. *La machine : la file disparaît. Dix pour cent vous ramènent à 81 %, encore dans la partie raide.*
3. Quelle décision de votre projet dépend d'un seul poids ? *Celle-là mérite une réunion. Les autres, non.*
:::

# Architecture

Trois questions, dans cet ordre : quelles pièces, quelles preuves, quels cycles d'exploitation.

## Une plateforme déjà en pièces

![Les pièces des chapitres précédents, et leurs liens](diagrams/plateforme.dot){#fig:plateforme width=100%}

Vous connaissez toutes ces pièces. Le projet n'en ajoute aucune. Il demande trois choses nouvelles :

- **Refuser.** Une pièce qui ne sert aucune exigence ne sert à rien. Un projet sans MCP, avec la raison écrite, vaut mieux qu'un MCP que personne n'appelle.
- **Relier.** Les défauts se cachent entre les pièces.
- **Dire ce que voit l'utilisateur** quand chacune tombe.

| Si ceci tombe | L'utilisateur doit voir | Et surtout pas |
|---|------|------|
| Le modèle | « réessayez dans un instant », tout de suite | une attente d'une minute |
| La base | la même chose | une connexion coupée |
| La recherche | « je n'ai pas accès aux documents » | une réponse inventée, sans source |
| La console | sa demande est enregistrée, et attend | l'action exécutée sans accord |
| Les traces | rien : le service continue | une panne causée par la surveillance |

## Tout pend à une exigence

![Ce qui n'est relié à aucune preuve n'existe pas](diagrams/preuve.dot){#fig:preuve width=100%}

Lisez ce schéma de droite à gauche. Le verdict vient d'un juge. Le juge lit des preuves. Une preuve n'a de valeur que sur **la version livrée**. Et une menace ou une décision n'ont pas d'état à elles : elles valent ce que vaut leur exigence.

## Quels cycles d'exploitation ?

DevOps, DataOps, MLOps, LLMOps, AgentOps : vous n'avez pas à tous les avoir. Une question suffit pour chacun.

| Cycle | La question | Si la réponse est non |
|---|------|---|
| DevOps | livrons-nous du code ? | toujours oui |
| DataOps | des documents changent-ils sans nous ? | une version figée suffit |
| MLOps | entraînons-nous un modèle ? | sans objet |
| LLMOps | changeons-nous une consigne ou un modèle ? | presque toujours oui |
| AgentOps | le programme choisit-il ses actions ? | sans objet |

« Sans objet, parce que nous n'entraînons rien » est une très bonne ligne de dossier.

# Workflow complet

Notre recette part d'un dépôt et finit par un verdict (`examples/33/workflows/recette`). Une commande, deux minutes, rien à préparer.

![Huit nœuds, du clone au verdict](diagrams/recette.dot){#fig:recette width=95%}

## Nœud 1 : cloner

```{include="examples/33/workflows/recette/passer.py" lignes="29-33"}
```

Pourquoi ne pas tester votre dossier de travail ? Parce qu'il contient ce que vous avez oublié de dire. Un fichier jamais ajouté à Git, un réglage dans votre terminal, une image construite le mois dernier. **Ce qui n'est pas dans Git n'existe pas.**

## Nœud 2 : démarrer

Quatre conteneurs : base, modèle factice, gateway, API. Le mot de passe est tiré au hasard à chaque fois. Personne ne peut donc l'avoir écrit quelque part.

## Nœud 3 : tester le contrat

Les tests du chapitre 02, inchangés. Ils visaient un programme ; ils visent maintenant la plateforme entière, par la même adresse. C'est la récompense d'avoir testé une **API** et non des fonctions.

## Nœud 4 : charger

```{include="examples/33/workflows/recette/passer.py" lignes="51-56"}
```

Regardez la dernière ligne. Une erreur 503 arrive très vite. Si on la comptait telle quelle, un service en panne aurait un excellent temps de réponse. Un échec compte donc comme la pire des lenteurs.

## Nœud 5 : lire les journaux

Chaque question de la charge contient un mot rare, `zebre-4827`. Il ne doit apparaître dans aucun journal. Le mot de passe et la clé non plus. On cherche **après** le trafic, là où les fuites se voient.

## Nœud 6 : tout perdre, restaurer

Sauvegarde, puis `drop table`, puis restauration, et l'on compte. Une sauvegarde que l'on n'a jamais restaurée est un espoir.

## Nœud 7 : six pannes

```{include="examples/33/workflows/recette/plateforme.py" lignes="51-57"}
```

Pour chacune : casser, poser une question, réparer, attendre une vraie réponse. Remarquez « gelée » à côté de « arrêtée ». Une base arrêtée **refuse** : l'erreur arrive aussitôt. Une base gelée **se tait** : sans délai, on attend pour toujours.

## Nœud 8 : juger

La recette écrit ses mesures dans un fichier. Un autre programme les juge. Celui qui mesure n'est pas celui qui décide : vous pouvez relire, archiver, ou rejuger plus tard avec des seuils plus sévères.

```{include="examples/33/solution/python3/recette.py" lignes="84-100"}
```

L'ordre des questions est la règle elle-même. Une mesure excellente, faite sur une autre version, n'est même pas lue.

# Ce que nous avons mesuré

## Trois passages

| | Premier | Deuxième | Troisième |
|----|--|--|--|
| Base arrêtée | **aucune réponse** | 503, tout de suite | 503, tout de suite |
| Base gelée | **aucune réponse en 30 s** | 503 en 5,0 s | 503 en 5,0 s |
| Modèle arrêté | 503 en 0,1 s | 503 en 0,0 s | 503 en 0,1 s |
| Modèle très lent | 503 en 0,0 s | **réponse en 25,0 s** | 503 en 8,0 s |
| Gateway arrêtée | 503 en 0,1 s | 503 en 0,1 s | 503 en 0,1 s |
| Mauvaise clé | aucune réponse | 503 en 0,0 s | 503 en 0,0 s |
| Verdict | à compléter | à compléter | **recevable** |

: Ce que l'utilisateur reçoit, panne par panne {#tbl:passages}

**Entre le premier et le deuxième**, nous avons corrigé l'API : une erreur de la base devient un 503, et aucune opération ne dure plus de cinq secondes. Voici la garde, dans `fil-rouge/api` :

```{include="fil-rouge/api/assistant/adaptateurs.py" lignes="116-119"}
```

Un minuteur coupe la connexion. Celui qui attendait se réveille avec une erreur, que l'on sait traiter. Demander un délai **à la base** ne servirait à rien : une base gelée n'applique plus ses propres délais.

**Entre le deuxième et le troisième**, nous avons changé un nombre : le délai de la gateway, de soixante secondes à huit.

Et la ligne « modèle très lent » ? Elle était bonne, puis mauvaise, alors que rien n'avait changé dans la plateforme. Gardez cette question. C'est l'incident du chapitre.

## Le reste du verdict

| Exigence | Seuil | Mesuré |
|-----|--|--|
| Démarrage | 5 min | 1 min 49 la première fois, 6 s depuis un clone, images déjà en cache |
| 95 % des réponses, six personnes | 2 s | 0,33 s, dont 0,3 s de modèle factice |
| Secret ou question dans les journaux | 0 | 0 |
| Échanges perdus à la restauration | 0 | 0 |
| Retour après réparation | 30 s | 1,6 s au pire |

Lisez la deuxième ligne avec prudence : le modèle factice répond toujours en 300 ms, et à tout le monde en même temps. Un vrai modèle fait la queue. Cette mesure dit que **la plateforme** ne ralentit rien, et rien de plus.

# Technologies

Aucune n'est nouvelle. Pour chacune, le jury posera la même question : pourquoi pas l'autre ?

| Besoin | Fil rouge | L'autre choix sérieux | Changer quand | Chapitre |
|---|---|---|---|--|
| Servir un modèle | Ollama, llama.cpp | vLLM, une API hébergée | plusieurs personnes à la fois | 05 |
| Passer par un point unique | notre gateway | LiteLLM | un deuxième fournisseur | 09 |
| Chercher dans les documents | PostgreSQL et pgvector | Qdrant | des millions de passages | 11 |
| Boucle d'agent | notre code | LangGraph | des branches et des reprises | 13, 14 |
| Outils partagés | MCP | une API HTTP | un seul client : l'API suffit | 16 |
| Travaux longs | notre automate | Temporal, DBOS | des jours d'attente, plusieurs machines | 20 |
| Suivre une question | OpenTelemetry | Langfuse | on veut relire les réponses | 22 |
| Déployer | Compose, puis Helm | un service géré | plus d'une machine | 25 |

Compose ou Kubernetes ? Compose tant qu'une machine suffit. Le jury n'est jamais impressionné par un cluster vide.

**Le paquet Helm du chapitre 25 accueille maintenant la gateway** (`gateway.actif: true`). Elle devient la seule à pouvoir joindre le modèle. Le rendu a été vérifié avec `helm template` et par le contrôleur du chapitre 25, qui a d'ailleurs refusé notre première version. Il n'a pas été installé sur un cluster pour ce chapitre.

# Référence technique

## Le dossier que lit le juge

```{include="examples/33/donnees/dossier.json" lignes="2-6"}
```

| Liste | Champs |
|--|-------|
| (racine) | `commit`, `jour` (AAAA-MM-JJ), `validite_jours` (0 à 3650) |
| `preuves` | `id`, `commit`, `jour`, `calcul`, `valeurs` (entiers positifs, un au moins) |
| `exigences` | `id`, `bloquante`, `sens` (`max` ou `min`), `seuil`, `preuve` (ou `null`) |
| `menaces` | `id`, `vraisemblance` et `gravite` (1 à 5), `exigence` (ou `null`), `acceptee_par` (ou `null`) |
| `decisions` | `id`, `ecartes`, `exigences` |

Les autres champs, comme `enonce`, sont pour les lecteurs humains. Le juge les ignore.

## Les calculs

| Calcul | Résultat | Pour |
|---|------|----|
| `max`, `min` | la pire mesure | une promesse sans exception |
| `p50` | rang (n + 1) / 2, arrondi en bas | un ordre de grandeur |
| `p95` | rang 95 n / 100, arrondi en haut ; **20 mesures au moins** | un temps de réponse |
| `somme` | total | des erreurs que l'on ne tolère pas |
| `part` | pour mille, valeurs non nulles | un taux de réussite |

## Les états

| Objet | État | Condition |
|--|--|-------|
| Exigence | `sans preuve` | aucune, ou un p95 sur moins de vingt mesures |
| | `périmée` | autre version, trop ancienne, ou datée du futur |
| | `tenue`, `manquée` | la mesure, comparée au seuil |
| Menace | `couverte` | son exigence est tenue |
| | `acceptée` | une personne a signé, et le risque est sous 15 |
| | `ouverte` | sinon |
| Décision | `sans alternative` | rien n'a été écarté |
| | `étayée` | toutes ses exigences sont tenues, et il y en a |
| | `à revoir` | sinon |

| Verdict | Condition | Code |
|--|-----|--|
| `refusé` | une exigence bloquante manquée, ou une menace ouverte de 15 ou plus | 1 |
| `à compléter` | il reste quelque chose | 1 |
| `recevable` | il ne reste rien | 0 |
| `erreur` | dossier illisible ou mal rempli | 2 |

## Les huit documents

| Document | Pages | Il est bon si |
|---|--|------|
| Cahier des charges | 2 | un utilisateur le comprend et le signe |
| Architecture | 5 | la colonne « s'il tombe » est pleine |
| Décisions | 1 chacune | on y lit ce que l'on perd |
| Menaces | 2 | chaque risque de 15 ou plus nomme un test |
| Coûts | 1 | il donne le coût d'une demande **réussie** |
| Exploitation | 3 | une autre équipe dépanne avec lui, sans vous appeler |
| Retour d'expérience | 2 | chaque fait a sa source |
| Soutenance | 1 | chaque nombre a sa commande |

## La grille

| Critère | Points |
|------|--|
| Besoin et exigences | 2 |
| Architecture et décisions | 4 |
| Fonctionnement | 3 |
| Tests et évaluation | 3 |
| Sécurité | 3 |
| Incident | 2 |
| Coûts | 1 |
| Soutenance | 2 |

Le détail des niveaux est dans `examples/33/grille.md`. **Éliminatoire** : un secret réel dans l'historique Git, ou une mesure inventée.

## Vingt minutes devant le jury

![La panne se montre en direct, pas sur une slide](diagrams/soutenance.dot){#fig:soutenance width=100%}

| Le jury demande | Répondez par | Pas par |
|------|-----|---|
| « Pourquoi ce modèle ? » | vos trente questions relues, et les deux modèles écartés | un classement public |
| « Et si dix fois plus de monde ? » | l'occupation mesurée, et la première pièce qui sature | « on ajoute des serveurs » |
| « Que peut faire un document piégé ? » | le test, lancé devant eux | « le modèle refuse » |
| « Que feriez-vous autrement ? » | une vraie décision, et sa date | « rien » |
| ce que vous ignorez | « je ne sais pas, voici comment je le mesurerais » | une phrase longue |

## Commandes

```bash
cd examples/33/workflows/recette
python3 passer.py                       # clone neuf, code 0 si recevable
python3 passer.py --sur-place           # votre dossier de travail
python3 surprise.py demarrer            # puis provoquer, verifier, reveler, arreter
python3 ../../solution/python3/recette.py < ../../donnees/dossier.json
```

# Sécurité

- **Un projet étudiant est un vrai projet.** S'il écoute sur Internet, il sera visité dans l'heure. Le nôtre n'écoute que sur `127.0.0.1`.
- **Des données que vous avez le droit d'utiliser.** Pas la boîte de messages d'un collègue, même anonymisée à la main.
- **L'historique Git garde tout.** Un secret retiré au commit suivant est encore là. Changez-le : l'effacer ne suffit pas.
- **Pendant la démonstration**, fermez vos messages, vos onglets, l'historique du terminal. L'écran est projeté, et souvent filmé.
- **La recette casse des choses.** Elle porte son propre nom de projet Compose, son réseau et son volume. Ne la dirigez jamais vers un service utilisé.
- **Les menaces acceptées ont un nom et une date.** « L'équipe accepte » ne désigne personne.

# Coûts et performance

- **Le coût d'une demande réussie**, pas d'une demande. À 80 % de réussite, une réponse à un centime en coûte 1,25, sans compter la personne qui refait.
- **Une nuit sans surveillance** : calculez la pire dépense possible. Si vous ne trouvez pas de borne, il vous en manque une dans le code.
- **La recette doit rester courte.** Deux minutes, on la lance à chaque fois. Deux heures, on la lance la veille, trop tard.
- **Optimisez ce que la mesure désigne.** Chez nous, l'API ajoute quelques dizaines de millisecondes. Les améliorer n'aurait servi à personne.

# Étude de cas

::: {.cas titre="GOV.UK Chat : renoncer à publier, et le dire"}
En 2023, l'équipe des services numériques du gouvernement britannique essaie un assistant qui répond à partir du site officiel GOV.UK. Elle publie ses résultats le 18 janvier 2024 [@gregory2024govuk].
:::

Leur chemin ressemble au vôtre :

1. **Trois phases internes**, d'environ deux semaines, dont une où l'on attaque le système exprès.
2. **Une douzaine d'utilisateurs**, observés.
3. **Un essai privé**, avec mille personnes invitées.

Les résultats de l'enquête, sur 157 réponses : près de 70 % trouvent les réponses utiles, un peu moins de 65 % sont satisfaits.

::: question
70 % d'avis favorables. Vous publiez ?
:::

Eux, non. Les réponses n'atteignaient pas le plus haut niveau d'exactitude, celui qu'exige un site comme GOV.UK. Quelques-unes étaient inventées. Et l'équipe a remarqué autre chose : certaines personnes **ne croyaient pas au risque d'erreur**, parce que le site officiel inspire confiance.

Que retenir ?

1. **« Utile » et « exact » sont deux exigences.** Une bonne note de satisfaction ne prouve pas la seconde.
2. **Le seuil dépend de qui parle.** La même erreur est plus grave avec un en-tête officiel.
3. **Agrandir par étapes** : chaque phase avait le droit de tout arrêter.
4. **Publier un « pas encore »** a servi à toutes les équipes qui ont suivi, la vôtre comprise.

::: attention
L'enquête porte sur 157 personnes qui ont choisi de répondre. L'équipe a poursuivi ses essais ensuite ; nous ne décrivons que ce rapport.
:::

::: arret
1. Quelle exigence, écrite **avant** l'essai, aurait rendu la décision évidente ? *Un taux d'exactitude, relu par des spécialistes, avec son seuil.*
2. Votre assistant affiche le logo de votre école. Qu'est-ce que cela change ? *On le croit davantage : le seuil monte.*
:::

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|---|------|------|
| Commencer par l'agent | rien ne tourne à mi-parcours | le chemin le plus court d'abord, avec un modèle factice |
| Tout garder | huit pièces à moitié finies | renoncer à la revue, par écrit |
| Tester chez soi | « chez moi, ça marche » | un clone neuf, à chaque fois |
| Écrire le dossier à la fin | des justifications inventées après coup | une décision, une page, le jour même |
| Montrer le cas heureux | le jury casse autre chose | casser soi-même, avant lui |
| Abaisser le seuil | recevable, et inutile | l'historique du cahier des charges est lu |
| Croire une recette verte | l'incident qui suit | la voir rouge une fois |

## Incident : la recette était verte, et fausse

::: {.incident titre="503 en 0,0 seconde"}
**Le signalement.** La recette annonce que, face à un modèle très lent, l'utilisateur reçoit une erreur claire tout de suite. Le lendemain, il attend vingt-cinq secondes. Dossier : `examples/33/incident`. Trente minutes.
:::

**L'indice** est le nombre lui-même. Le modèle factice attend 25 secondes avant de répondre. Comment l'API pouvait-elle savoir, en 0,0 seconde, qu'il serait lent ?

![La recette a mesuré un démarrage](diagrams/incident.puml){#fig:incident height=30%}

**La cause.** Pour rendre le modèle lent, la recette remplaçait son conteneur. Elle posait aussitôt sa question. Le nouveau modèle n'avait pas fini de démarrer : sa porte était **fermée**. La gateway a répondu 503, à juste titre. Nous avons mesuré la panne « modèle arrêté » une seconde fois, sous un autre nom.

**La même faute a produit l'erreur inverse.** Pour « mauvaise clé », c'est l'API que l'on remplaçait. « Aucune réponse » : elle démarrait. La plateforme n'avait pas ce défaut.

Une seule option manquait, `--wait`, qui attend que chaque conteneur soit prêt. Une ligne rouge est devenue verte, et une verte est devenue rouge.

**Pourquoi personne n'a rien vu.** Nous avons cherché la cause de chaque ligne rouge. Aucune des lignes vertes n'a été relue. **On ne vérifie que les mauvaises nouvelles.**

**Les corrections**, de la plus sûre à la plus faible :

1. Un test exige que tout remplacement de conteneur attende (`test_passer.py`).
2. Avant de mesurer une panne, la recette devrait prouver que la panne **est là**. C'est à vous de l'écrire.
3. Pour chaque ligne verte, demandez : cette durée est-elle plausible ?

::: {.panne}
**Une autre, à provoquer.** Coupez la base pendant que le modèle répond. L'utilisateur reçoit un 503, et réessaie avec la même clé. Que reçoit-il ? Notre fil rouge a encore ce défaut. Il est décrit dans `dossier/exemple/retour-d-experience.md`.
:::

# Synthèse

::: retenir
- Une exigence dit comment on saurait qu'elle est **fausse**.
- Une décision nomme ce que l'on a écarté, et ce que l'on perd.
- Une menace sans test est une intention.
- Une preuve vaut pour **une** version, pendant quelques jours.
- Ce qui n'est pas dans Git n'existe pas.
- Une pièce **arrêtée** refuse ; une pièce **gelée** se tait. Il faut un délai contre le silence.
- Relisez aussi les lignes vertes.
- « Je ne sais pas, voici comment je le mesurerais » est une réponse d'ingénieur.
:::

Au premier chapitre, vous avez envoyé une phrase à un modèle, et attendu. Vous savez maintenant ce qu'il y a autour : ce qui le nourrit, ce qui le retient, ce qui le remplace quand il se tait, et qui décide à la fin. La suite ne se trouve plus dans ce cours. Bonne soutenance.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Premiers résultats de GOV.UK Chat : <https://insidegovuk.blog.gov.uk/2024/01/18/the-findings-of-our-first-generative-ai-experiment-gov-uk-chat/>
- Décisions d'architecture, l'article d'origine : <https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions>
- Retours d'expérience sans coupable : <https://sre.google/sre-book/postmortem-culture/>
- Docker Compose, attendre qu'un service soit prêt : <https://docs.docker.com/reference/cli/docker/compose/up/>
- Problèmes décrits en HTTP, RFC 9457 : <https://www.rfc-editor.org/rfc/rfc9457>

Les adresses ont été consultées le 25 décembre 2026.
