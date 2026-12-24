# Le problème

## Six journaux, une question

- Qui est tombé en premier cette nuit ?
- Un agent lit tout, et relit tout
- 20 000 jetons pour 7 000 jetons de journaux

::: notes
**À dire** : Faire deviner d'où viennent les 13 000 autres.

**Question à poser** : Que renvoie un agent au modèle à chaque tour ?

**Durée** : 4 minutes.
:::

## Une équipe, et une heure perdue

- Un lecteur par journal : 22 causes justes sur 24
- Un rapport « plus propre » : toujours 22 sur 24
- Mais « qui est le premier ? » : de 3 sur 4 à **0 sur 4**

::: notes
**À dire** : Mesuré avec Qwen3.5 4B. Aucune erreur visible.

**Question à poser** : Qu'a-t-on enlevé du rapport ?

**Durée** : 5 minutes.
:::

# Un ou plusieurs

## Qui relit quoi

```text
journaux | un appel | agent seul | équipe
       1 |     1580 |       2140 |   2090
       6 |     7080 |      28140 |  10140
      12 |    13680 |      98280 |  19800
      24 |    26880 |     366000 |  39120
```

- L'équipe ne lit pas moins, elle **relit** moins

::: notes
**À dire** : 01_la_conversation_grossit.py. Calcul sans cache de préfixe : le dire.

**Question à poser** : Quelle colonne est toujours la moins chère ?

**Durée** : 7 minutes.
:::

## Cinq organisations mesurées

| | Causes | Premier | Jetons | Durée |
|---|---|---|---|---|
| Un appel | 15 / 24 | 2 / 4 | 7 996 | 31 s |
| Un agent | 20 / 24 | 3 / 4 | 20 240 | 69 s |
| **Équipe** | **22 / 24** | 3 / 4 | 9 355 | 29 s |
| Sans l'heure | 22 / 24 | **0 / 4** | 9 303 | 27 s |
| Débat | 20 / 24 | 3 / 4 | 24 260 | 57 s |

::: notes
**À dire** : mesures/comparer.py, quatre nuits gardées de côté. Petit échantillon.

**Question à poser** : Pourquoi le débat ne gagne-t-il pas ?

**Durée** : 9 minutes.
:::

## De +80,8 % à −70,0 %

- 260 configurations, cinq architectures
- Analyse financière découpable : **+80,8 %**
- Planification pas à pas : **−70,0 %**
- Agent seul déjà bon : peu à gagner

::: notes
**À dire** : Kim et al., arXiv 2512.08296. Par rapport à l'agent seul.

**Question à poser** : Votre dernière idée d'agent : découpable ?

**Durée** : 6 minutes.
:::

## Dix bons agents en file

| À la suite | Sans contrôle | Avec contrôle |
|---|---|---|
| 1 | 95 % | 99 % |
| 5 | 77 % | 94 % |
| 10 | **60 %** | 89 % |

- Un contrôle vaut mieux qu'un maillon de plus

::: notes
**À dire** : 06_la_chaine_fragile.py. Le contrôle voit 80 % des erreurs.

**Durée** : 5 minutes.
:::

## Quatre questions, dans cet ordre

![](diagrams/decision.dot){height=82%}

::: notes
**À dire** : La réponse par défaut est la plus simple.

**Erreur fréquente** : commencer par la dernière question.

**Durée** : 6 minutes.
:::

# Organiser

## Cinq organisations

![](diagrams/organisations.dot){width=100%}

::: notes
**À dire** : 02_cinq_organisations.py : même réponse, de 2 à 6 messages.

**Question à poser** : Accueil puis expert : laquelle ?

**Durée** : 8 minutes.
:::

## Choisir

| Besoin | Organisation | Risque |
|---|---|---|
| parts indépendantes | superviseur | résumé qui perd |
| un à la fois | relais | renvois sans fin |
| difficile à vérifier | débat | accord sur une erreur |
| dossier commun | tableau noir | écritures écrasées |
| sans plan | essaim | qui dit « fini » ? |

::: notes
**À dire** : Commencer par le superviseur : facile à suivre et à arrêter.

**Durée** : 6 minutes.
:::

## Il n'y a que le message

```text
origine : NE PAS redémarrer la base

réponse finale : … Proposition :
                 redémarrer la base.
« interdiction » perdu par : resumeur
```

- Le rédacteur n'a commis aucune faute

::: notes
**À dire** : 03_message_fautif.py. Cacher la dernière ligne et faire chercher.

**Question à poser** : Comment trouver le fautif ?

**Durée** : 7 minutes.
:::

## Trouver le message fautif

- Écrivez les faits qui doivent arriver
- Comparez l'entrée et la sortie de chaque maillon
- Le premier qui reçoit sans rendre est le fautif
- Il faut avoir **gardé** les messages

::: notes
**À dire** : Le contrat à champs obligatoires prévient la perte.

**Durée** : 5 minutes.
:::

## Mini-lab 2 : juste assez

- Une cliente, 80 messages, deux pannes, un interdit
- Que reçoit l'agent réparateur ?
- Un interdit ne se résume pas

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Pas d'accord ?

- Un fait vérifiable : le **programme** vérifie
- Un seul avis prouvé : il gagne
- Deux avis prouvés : un arbitre, contrôlé
- Toujours rien : une personne

::: notes
**À dire** : Même modèle, mêmes défauts : l'accord ne prouve rien.

**Question à poser** : Deux agents citent la même ligne inventée. Que faites-vous ?

**Durée** : 6 minutes.
:::

## Mini-lab 3 : le désaccord

- `verifier`, puis `trancher`
- Les tests comptent les appels à l'arbitre

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Deux écrivains, une fiche

```text
sans version :
  Panne du 12. Clients prévenus.
avec version :
  rédacteur : la fiche a changé, je relis
  Panne du 12. Cause : disque plein.
  Clients prévenus.
```

- Plus simple : **un seul** écrivain

::: notes
**À dire** : 05_deux_ecrivains.py.

**Question à poser** : Où est passée la cause ?

**Durée** : 5 minutes.
:::

# A2A

## Une mission, ou un outil

![](diagrams/mcp_a2a.dot){width=100%}

::: notes
**À dire** : L'agent juridique garde ses outils pour lui.

**Question à poser** : Un capteur de température : A2A ou MCP ?

**Durée** : 7 minutes.
:::

## MCP et A2A

| | MCP | A2A |
|---|---|---|
| En face | un outil | un agent |
| Vous envoyez | des arguments | un but |
| Il rend | un résultat | une **tâche** |
| Il peut | échouer | refuser, questionner, durer |

::: notes
**À dire** : Ils se complètent.

**Question à poser** : Traduire 200 pages, avec des questions ?

**Durée** : 5 minutes.
:::

## La carte de visite

- `/.well-known/agent-card.json`
- Où et comment parler : `supportedInterfaces`
- Ce qu'il sait faire : `skills`
- Ce qu'il accepte : `capabilities`
- Comment s'identifier, **jamais** le secret

::: notes
**À dire** : Montrer la carte réelle de lecteur-node.

**Erreur fréquente** : une carte d'avant la 1.0, avec url à la racine.

**Durée** : 6 minutes.
:::

## Mini-lab 1 : la carte

- Un traducteur, deux langues
- Le schéma officiel juge
- Puis choisir le bon agent parmi plusieurs

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Une tâche a une vie

![](diagrams/tache.dot){height=78%}

::: notes
**À dire** : Quatre fins, deux attentes. Une tâche finie ne repart jamais.

**Question à poser** : Et pour continuer après la fin ?

**Durée** : 7 minutes.
:::

## Message, tâche, artefact

- **Message** : une parole
- **Tâche** : le travail suivi, avec son état
- **Artefact** : le produit
- Les résultats vont dans les artefacts

::: notes
**À dire** : 04_une_tache_a2a.py montre les trois.

**Durée** : 4 minutes.
:::

## Suivre, puis couper

![](diagrams/delegation.puml){height=82%}

::: notes
**À dire** : Partir sans annuler laisse l'autre travailler, et facturer.

**Question à poser** : Que se passe-t-il si la première réponse se perd ?

**Durée** : 8 minutes.
:::

## « Annulé » ne suffit pas

- L'agent répond CANCELED
- La page affiche « annulé »
- Le modèle calcule encore…
- Un seul test le voit : il compte les connexions

::: notes
**À dire** : Tester l'effet, pas l'étiquette.

**Question à poser** : Comment couper, dans votre langage ?

**Durée** : 5 minutes.
:::

## Une carte est un texte de tiers

- Elle peut désigner une **autre machine**
- Votre jeton partirait là-bas
- Même origine, ou refus
- « Pas à vous » = « n'existe pas »

::: notes
**À dire** : Fonction decouvrir de la solution. Les cartes peuvent aussi être signées.

**Question à poser** : Quel test l'aurait trouvé ?

**Durée** : 5 minutes.
:::

## Incident : tout est vert

```text
c-1  agent api   COMPLETED
c-1  agent base  COMPLETED
c-1  agent api   COMPLETED
c-1  agent base  COMPLETED
… 40 tâches, 60000 jetons, 0 échec
```

::: notes
**À dire** : 30 minutes. Ne pas donner la cause.

**Question à poser** : Quel champ ne change jamais ?

**Durée** : 3 minutes.
:::

## La correction

- Le **trajet** voyage avec la demande
- Transmettre n'est pas réussir
- Personne ne prend : on demande à une personne
- Alerte : trop de tâches pour un contexte

::: notes
**À dire** : 2 tâches, 3 000 jetons, une question claire.

**Durée** : 4 minutes.
:::

# En vrai

## Trois langages, un protocole

![](diagrams/equipe.dot){height=80%}

::: notes
**À dire** : Le modèle intervient trois fois. Le programme garde les faits.

**Question à poser** : Pourquoi ne pas confier l'étape 5 au modèle ?

**Durée** : 7 minutes.
:::

## Le programme compare les heures

- Le modèle a reçu 02:45:33 et 02:01:40
- Il a choisi la première comme plus ancienne
- Un `min` ne se trompe pas
- Et il montre une ligne, il ne la recopie pas

::: notes
**À dire** : C'est la seule nuit perdue par l'équipe.

**Durée** : 5 minutes.
:::

## Une enquête réelle

![](images/equipe.png){height=78%}

::: notes
**À dire** : courriel était en panne à 02:21:32. Son lecteur l'a manqué.

**Question à poser** : Quelle phrase de la réponse est fausse ?

**Durée** : 7 minutes.
:::

## Le SDK officiel nous comprend

- Client officiel → notre agent
- Notre superviseur → agent officiel
- Kit de conformité : 64 réussis, 5 échoués, 194 sautés
- Les 5 : contenus propres à l'agent du kit

::: notes
**À dire** : Pas un certificat. En production, prenez le SDK.

**Durée** : 4 minutes.
:::

## Étude de cas : le coût réel

| Recherche d'Anthropic, 2025 | |
|---|---|
| Gain, évaluation interne | +90,2 % |
| Jetons d'un agent | × 4 |
| Jetons de l'équipe | **× 15** |
| Variance due aux jetons | 80 % |

::: notes
**À dire** : Par rapport à une conversation. L'équipe gagne surtout parce qu'elle dépense assez.

**Question à poser** : Quand × 15 est-il une bonne affaire ?

**Durée** : 6 minutes.
:::

## Le prix de l'erreur décide

- Agent : 4, réussit 40 %
- Équipe : 15, réussit 76 %
- Erreur reprise par une personne : 30
- 4 + 0,6 × 30 = **22**
- 15 + 0,24 × 30 = **22,2**

::: notes
**À dire** : Le 76 % est un chiffre d'exercice.

**Question à poser** : Et si l'erreur coûte 100 ?

**Durée** : 6 minutes.
:::

## À retenir

- Un appel, puis un agent, puis une équipe
- Des parts **indépendantes**
- Un contrat entre agents, une preuve copiée
- MCP pour un outil, A2A pour une mission
- Annuler, c'est arrêter le calcul

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Mesurer l'agent seul, et écrire son critère
- Un spécialiste A2A, un superviseur
- Pannes, annulation, remplaçant
- Puis décider, chiffres en main

::: notes
**À dire** : 4 heures, 23 tests communs.

**Durée** : 2 minutes.
:::
