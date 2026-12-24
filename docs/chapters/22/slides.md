# Le problème

## Lent, et zéro erreur

- Jeudi, 11 h : « l'agent est devenu lent »
- Missions en échec : **0 %**
- Aucune livraison depuis lundi
- Par où commencer ?

::: notes
**À dire** : Laisser la salle proposer. Noter les idées au tableau : on y reviendra à la fin.

**Question à poser** : Quelle est votre première question ?

**Durée** : 5 minutes.
:::

## L'enregistreur de vol

![](images/enregistreur.jpg){height=70%}

::: notes
**À dire** : Il enregistre toujours, peu de chose, bien choisi, et survit au crash. On ne connaît pas la question d'avance.

**Durée** : 3 minutes.
:::

# Trois signaux

## Trois signaux, trois questions

![](diagrams/signaux.dot){width=100%}

::: notes
**À dire** : Fièvre : métrique. Radio : trace. Récit de la soirée : journal.

**Question à poser** : Lequel est le plus cher à garder ?

**Durée** : 6 minutes.
:::

## Que collecter pour un agent ?

1. L'**issue** de chaque mission
2. Son **coût**
3. L'attente du **premier mot**
4. Les tours et les outils
5. Les jetons, et la part du **cache**

::: notes
**À dire** : Puis les versions, et la qualité sur un échantillon. Un code 200 ne dit pas si la mission a réussi.

**Question à poser** : Une seule mesure : laquelle ?

**Durée** : 6 minutes.
:::

## Une trace est un arbre

![](diagrams/arbre.dot){height=66%}

::: notes
**À dire** : Un span : nom, début, fin, parent, attributs. Le parent finit en dernier.

**Durée** : 5 minutes.
:::

## Le temps propre

```text
invoke_agent           9.0 s  propre 0.5 s
  chat                 1.2 s  propre 1.2 s
  redemarrer           6.3 s  propre 0.2 s
    POST /redemarrer   6.1 s  propre 6.1 s
```

- Durée, moins celle des enfants
- L'outil semblait coupable : il **attendait**

::: notes
**À dire** : 01_arbre.py, extrait.

**Question à poser** : Qui faut-il appeler ?

**Durée** : 5 minutes.
:::

## Une vraie mission

![](images/trace.png){width=100%}

::: notes
**À dire** : 25 secondes, moins de 6 millisecondes dans les outils. Faut-il accélérer les outils ?

**Durée** : 4 minutes.
:::

## Mini-lab 1 : un span

- Un parent, une durée, une erreur
- L'erreur est **notée**, puis repart
- Et après une erreur ?

::: notes
**À dire** : 30 minutes. Le piège : un span resté ouvert devient le parent de tout le monde.

**Durée** : 2 minutes.
:::

## Le fil entre deux programmes

![](diagrams/contexte.puml){height=82%}

::: notes
**À dire** : traceparent : 32 chiffres de trace, 16 chiffres de span. Même trace, nouveau span à chaque appel.

**Durée** : 6 minutes.
:::

## La panne silencieuse

```text
agent    trace 4bf92f35…  suite de 00f0…
outils   trace 6030c2d2…  nouvelle trace
```

- Un service oublie l'en-tête
- Deux demi-histoires, **aucune erreur**
- Un en-tête faux s'ignore, il ne se refuse pas

::: notes
**À dire** : 04_traceparent.py. Gateways, files, tâches de fond : tester la traversée.

**Durée** : 5 minutes.
:::

# Des noms communs

## OpenTelemetry pour les modèles

| Attribut | Sert à |
|---|---|
| `gen_ai.operation.name` | savoir quelle étape |
| `gen_ai.usage.input_tokens` | le coût |
| `gen_ai.usage.cache_read.input_tokens` | le **vrai** coût |
| `gen_ai.response.time_to_first_chunk` | le ressenti |
| `error.type` | compter les échecs |

::: notes
**À dire** : Des noms, des bibliothèques, un protocole : OTLP. Tableau complet dans le cours.

**Durée** : 5 minutes.
:::

## Statut : « Development »

- Version 0.1.0, 21 novembre 2026
- `…token.usage` est devenu `…usage.input_tokens`
- Le graphique devient **vide**, sans erreur
- L'alerte ne sonnera plus jamais

::: notes
**À dire** : Noter la version, écrire les noms à un seul endroit, alerter sur le silence.

**Question à poser** : Comment voir un nom qui a changé ?

**Durée** : 6 minutes.
:::

# Mesurer sans se tromper

## Attendre, puis lire

- **Attente** : file, puis lecture de la consigne
- **Écriture** : jetons × vitesse
- Lent à commencer : consigne ou cache
- Lent à finir : réponse trop longue

::: notes
**À dire** : La personne ressent l'attente du premier mot, pas la durée totale.

**Durée** : 4 minutes.
:::

## La moyenne ment

```text
moyenne        0.96 s
50% attendent moins de  0.40 s
95% attendent moins de  6.00 s
   (7.68 s d'après les cases)
```

- Personne n'a attendu 0,96 s
- Un histogramme **estime** le centile

::: notes
**À dire** : 02_centiles.py. Quatre-vingt-dix à 0,4 s, dix à 6 s.

**Question à poser** : Que montrez-vous à votre direction ?

**Durée** : 6 minutes.
:::

## Le double compte

```text
tous les spans     18000 jetons  0.00816 €
les appels seuls    9000 jetons  0.00408 €
sans le cache                    0.00840 €
```

- L'agent contient **déjà** ses appels
- Le cache est **compris** dans l'entrée

::: notes
**À dire** : 03_double_compte.py. Comparer à la facture une fois par mois.

**Durée** : 5 minutes.
:::

## Mini-lab 2 : le premier mot

- Mesurer un flux sans le retarder
- Le rôle n'est pas un mot
- Et si la personne part au milieu ?

::: notes
**À dire** : 30 minutes. Inconnu n'est pas zéro.

**Durée** : 2 minutes.
:::

## L'étiquette de trop

```text
modèle × outil × erreur       3 672 séries
× 5000 conversations     18 360 000 séries
```

- Peu de valeurs, toutes connues
- La conversation va dans la **trace**
- Un outil inventé devient `inconnu`

::: notes
**À dire** : 05_cardinalite.py. Sinon, c'est le modèle qui écrit dans votre base.

**Durée** : 5 minutes.
:::

## Garder quoi ?

```text
décision au début :   6 erreurs sur 112
décision à la fin : 112 erreurs sur 112
```

- À la fin, **on sait**
- Jamais de taux sur des traces triées : 17 % au lieu de 1 %
- La décision suit le **numéro de trace**

::: notes
**À dire** : 06_echantillon.py, dix mille missions.

**Question à poser** : Pourquoi ne pas lancer un dé par service ?

**Durée** : 7 minutes.
:::

## Que faire du contenu ?

| Niveau | Quand |
|---|---|
| **Rien** | par défaut |
| Dans la trace, masqué | mise au point |
| **À part**, avec une référence | production |

::: notes
**À dire** : Voir qu'une demande a été lente, et lire ce qu'elle disait : deux droits différents.

**Durée** : 5 minutes.
:::

## Mini-lab 3 : masquer

- Ce qui doit disparaître
- Ce qui doit **rester**
- Un mot de passe n'a pas de forme

::: notes
**À dire** : 30 minutes. Un masque est un filet, pas une garantie. La vraie protection : ne pas enregistrer.

**Durée** : 2 minutes.
:::

# La plateforme

## De l'agent à l'alerte

![](diagrams/plateforme.dot){height=72%}

::: notes
**À dire** : Neuf nœuds. L'application ne connaît qu'une adresse : le collecteur.

**Question à poser** : Que se passe-t-il si Prometheus tombe ?

**Durée** : 7 minutes.
:::

## La télémétrie ne gêne jamais

- Envoyer **après** la réponse
- Deux secondes au plus
- Garder ce qui n'est pas parti
- Limiter, jeter, et **compter** les pertes

::: notes
**À dire** : Quatre promesses, quatre tests dans l'atelier.

**Durée** : 4 minutes.
:::

## Le tableau de bord

![](images/tableau.png){height=84%}

::: notes
**À dire** : De haut en bas : les gens souffrent-ils ? où ? montrez-moi. Quelque chose change au milieu : quoi ?

**Question à poser** : Quelle courbe explique les autres ?

**Durée** : 7 minutes.
:::

## Une alerte appelle une action

- Un **symptôme**, pas une cause
- Un volume minimum
- Une durée : cinq minutes
- Une gravité
- Une **action** écrite, sinon on la supprime

::: notes
**À dire** : « Processeur à 80 % », trois heures du matin : que faites-vous ? promtool teste l'alerte sans panne.

**Durée** : 6 minutes.
:::

## Langfuse, sans changer l'agent

![](images/langfuse.png){height=80%}

::: notes
**À dire** : Dix lignes dans le collecteur. Deux limites vues : coût vide, messages mal affichés.

**Durée** : 4 minutes.
:::

# L'enquête

## Éliminer, ne pas deviner

![](diagrams/enquete.dot){height=84%}

::: notes
**À dire** : Quand, où, quoi d'autre, puis essayer de se contredire.

**Durée** : 4 minutes.
:::

## Incident : vingt-quatre missions

- Des signaux réels, pas de code
- Quand cela commence-t-il ?
- Où passe le temps en plus ?
- Quoi d'autre a changé ?

::: notes
**À dire** : 30 minutes, examples/22/incident. Ne montrer la slide suivante qu'après.

**Durée** : 2 minutes.
:::

## Les suspects

| Médianes | Avant | Après |
|---|---|---|
| outils | 0,01 s | 0,01 s |
| écriture, par jeton | 70 ms | 59 ms |
| jetons d'entrée | 2 819 | 2 876 |
| **premier mot** | **0,46 s** | **2,63 s** |
| **part du cache** | **97 %** | **30 %** |

::: notes
**À dire** : Modèle réel. Le modèle relit 70 % de la consigne au lieu de 3 %.

**Question à poser** : Qu'est-ce qui casse un cache ?

**Durée** : 7 minutes.
:::

## La ligne fautive

```text
Nous sommes le 24/12/2026, 22:17:03.412986.
Tu es l'agent d'exploitation…
```

- Tout en **haut** de la consigne, dans la gateway
- Aucun test ne casse
- **3,9 fois plus cher** par mission
- Ce qui change va à la **fin**

::: notes
**À dire** : La version de la gateway dans chaque trace aurait donné la réponse en une minute.

**Durée** : 6 minutes.
:::

## Étude de cas : Anthropic, 2025

- Trois défauts, un seul symptôme : « moins bon »
- 0,8 % des demandes, puis 16 % à la pire heure
- Les évaluations ne montraient rien de net
- Remède : mesurer **la production**

::: notes
**À dire** : Postmortem du 17 septembre 2025. La vie privée limitait l'enquête : cela se prépare avant.

**Question à poser** : Votre cause explique-t-elle tous les symptômes ?

**Durée** : 8 minutes.
:::

## À retenir

- Ça va mal ? Où ? Pourquoi ?
- Le numéro de trace relie tout
- Peu d'étiquettes, aucun contenu par défaut
- Une alerte sans action se supprime
- Zéro erreur ne veut pas dire « tout va bien »

::: notes
**À dire** : Revenir aux idées notées au tableau au début.

**Durée** : 4 minutes.
:::

## L'atelier

- Chaque réponse connaît sa trace et son coût
- Un langage au choix parmi six, vingt-trois tests
- Un tableau, une alerte, un tri

::: notes
**À dire** : Trois heures, en quatre temps.

**Durée** : 2 minutes.
:::
