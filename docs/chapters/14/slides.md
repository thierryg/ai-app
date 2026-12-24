# Le problème

## Une mise à jour, un petit chiffre

```text
version 1.8.1  →  1.9.0

Thought: je continue
Action: lire_etat
Action Input: {"service": "cache"}
```

- Aucune erreur
- Aucun outil exécuté
- Le service est toujours en panne

::: notes
**À dire** : Cas réel, CrewAI. Une intention rendue comme une réponse.

**Question à poser** : Où chercheriez-vous la cause ?

**Durée** : 5 minutes.
:::

## Ce que nous allons comparer

- Le même agent, trois fois
- Les mêmes 13 tests
- Les mêmes dix missions
- Et les requêtes, mot à mot

::: notes
**À dire** : Versions du 24 décembre 2026. La méthode compte plus que les chiffres.

**Durée** : 3 minutes.
:::

# Trois façons de penser

## Qui tient la boucle ?

- **Bibliothèque** : vous l'appelez
- **Framework** : il vous appelle
- La cuisine est installée, vous préparez votre plat

::: notes
**À dire** : Caisse à outils contre cuisine de restaurant.

**Question à poser** : Django est-il une bibliothèque ou un framework ?

**Durée** : 5 minutes.
:::

## Les mêmes pièces

| Chapitre 13 | LangGraph | Pydantic AI | CrewAI |
|---|---|---|---|
| boucle | arêtes | `run_sync` | `kickoff` |
| `terminer` | nœud, arête | type | outil final |
| `verifier` | nœud | validateur | garde-fou |
| budget | limite | `UsageLimits` | crochet |

::: notes
**À dire** : Devant un framework inconnu : ajoutez une colonne.

**Question à poser** : Où est passé notre « Arret » ?

**Durée** : 7 minutes.
:::

## LangGraph : un plan de métro

- **État** : le sac du voyageur
- **Nœud** : une station, une fonction
- **Arête** : la ligne
- **Arête conditionnelle** : l'aiguillage

::: notes
**À dire** : Un nœud rend seulement ce qu'il change.

**Durée** : 5 minutes.
:::

## Le graphe raconte sa mission

```text
{'redemarrer': {'essais': 1}}
{'relire': {'marche': False}}
{'redemarrer': {'essais': 2}}
{'relire': {'marche': True}}
```

- Une ligne par nœud, sans rien écrire

::: notes
**À dire** : 01_graphe_minimal.py.

**Question à poser** : Que manque-t-il pour éviter un cycle sans fin ?

**Durée** : 5 minutes.
:::

## Mini-lab 1 : trois nœuds

- D'abord sur papier
- Diagnostiquer, réparer, vérifier
- Où passe la flèche du retour ?

::: notes
**À dire** : 30 minutes. Réponse : vers diagnostiquer, car une seconde cause peut se cacher.

**Durée** : 2 minutes.
:::

## L'oubli silencieux

```text
messages: list
  « redémarré, après 1 message »

messages: Annotated[list, add]
  « redémarré, après 2 messages »
```

- Sans réducteur, on **remplace**
- Aucune erreur

::: notes
**À dire** : 02_reducteur.py.

**Erreur fréquente** : chercher la faute dans la consigne.

**Durée** : 5 minutes.
:::

## Pydantic AI : le guichet

- La sortie est une classe Python
- Case mal remplie : refus, avec le motif
- Le modèle corrige et revient

::: notes
**À dire** : Le guichetier dit quelle case corriger.

**Durée** : 4 minutes.
:::

## Refusé, corrigé, accepté

![](diagrams/refus.puml){height=80%}

::: notes
**À dire** : 04_sortie_typee.py. Deux requêtes.

**Question à poser** : Et si le modèle ne corrige jamais ?

**Durée** : 6 minutes.
:::

## Forme juste, fait faux

- « resolu » est une valeur permise
- Le service est pourtant en panne
- Le type garantit la **forme**
- Votre validateur garantit le **fait**

::: notes
**À dire** : C'est le contrôle de fin du chapitre 13, dans output_validator.

**Question à poser** : Sur quel fait s'appuyer ?

**Durée** : 5 minutes.
:::

## Mini-lab 2 : la dépendance

- L'agent reçoit son monde
- Un test en donne un faux
- `ALLOW_MODEL_REQUESTS = False` : le disjoncteur

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## CrewAI : une petite entreprise

![](diagrams/equipe.dot){width=100%}

::: notes
**À dire** : Rôle, but, histoire. Des tâches, dans l'ordre.

**Question à poser** : Combien de conversations voyez-vous ?

**Durée** : 5 minutes.
:::

## Ils ne se parlent pas

```text
[system] You are Rédacteur…
[user]   Current Task: Écris la consigne…
         This is the context you're
         working with:
         Le disque du cache est plein.
```

- Un texte collé dans une autre requête

::: notes
**À dire** : 05_equipe.py. L'anglais n'a pas été tapé par nous.

**Durée** : 5 minutes.
:::

# Ce qu'il fait à votre place

## La seule vérité est la requête

![](diagrams/couches.dot){height=70%}

::: notes
**À dire** : Un modèle ne connaît ni graphe, ni rôle, ni type.

**Durée** : 4 minutes.
:::

## Une question, cinq frameworks

| Framework | Caractères | Consigne |
|---|---|---|
| LangGraph | 432 | 28 |
| Pydantic AI | 497 | 28 |
| OpenAI Agents | 504 | 28 |
| CrewAI | 732 | 80 |
| smolagents | **4 356** | **3 500** |

::: notes
**À dire** : minimal.py. Une consigne de 28 caractères, un outil.

**Question à poser** : Est-ce forcément mauvais ?

**Durée** : 7 minutes.
:::

## Mini-lab 3 : intercepter

- Un relais entre framework et modèle
- Il note tout, ne change rien
- La clé d'API : trois étoiles

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Après une fin refusée

| Framework | Messages renvoyés |
|---|---|
| LangGraph | 8 |
| Pydantic AI | 8 |
| CrewAI | **2** |

- L'agent a oublié sa réparation
- Bien pour écrire, dangereux pour agir

::: notes
**À dire** : requetes.jsonl, quatrième requête.

**Question à poser** : Et si l'outil était un paiement ?

**Durée** : 6 minutes.
:::

## Un frein qui ne freine pas

```text
RuntimeError   1 appel payé   « C'est réparé. »
HookAborted    0 appel payé   arrêté
```

- La première exception est ignorée
- **Un frein se teste en le déclenchant**

::: notes
**À dire** : 06_garde_avalee.py. La leçon la plus coûteuse du chapitre.

**Erreur fréquente** : relire le frein au lieu de le déclencher.

**Durée** : 6 minutes.
:::

## Le cache qui ment

```text
1.15.0    lire, réparer         relit « en panne »
1.15.54   lire, réparer, lire   relit « en marche »
```

- Même outil, mêmes arguments : pas réexécuté
- Dire son intention : `cache_function`

::: notes
**À dire** : Relevé de l'incident.

**Durée** : 5 minutes.
:::

## Reprendre rejoue le nœud

![](diagrams/reprise.dot){width=100%}

::: notes
**À dire** : 03_reprise.py : une purge, puis une seconde.

**Question à poser** : Que faire si le nœud paie une facture ?

**Durée** : 6 minutes.
:::

## Notre propre erreur

```text
état modifié sur place   [0, 1, 0, 1, 0]
état copié               [0, 0, 0, 0, 0]
```

- `suivi["tours"] += 1` sur l'état **reçu**
- Coupure : **parfois**, un tour jamais fini est compté
- L'état se lit ; on en rend un nouveau

::: notes
**À dire** : etat_modifie.py. LangGraph enregistre en arrière-plan, par défaut.

**Question à poser** : Pourquoi les tests ne le voyaient-ils pas ?

**Durée** : 5 minutes.
:::

## Trois règles pour reprendre

- Un effet par nœud
- Rien avant `interrupt`
- Des actions répétables sans dommage

::: notes
**À dire** : La documentation de LangGraph les donne aussi. Suite au chapitre 20.

**Durée** : 3 minutes.
:::

# Choisir

## Dix missions réelles

| Qwen3.5 4B | Réussies | À tort | Jetons |
|---|---|---|---|
| sans framework | 7 | 0 | 16 458 |
| LangGraph | 7 | 0 | 16 458 |
| Pydantic AI | 8 | 0 | 18 145 |
| CrewAI | 8 | 0 | 15 123 |

- Le framework ne rend pas le modèle plus malin

::: notes
**À dire** : Un seul passage : une mission d'écart ne classe personne. Zéro faux succès : cela vient de nos règles communes.

**Question à poser** : Que mesure-t-on, au fond ?

**Durée** : 6 minutes.
:::

## Le prix d'une dépendance

| | Lignes | Paquets | Place |
|---|---|---|---|
| sans | 179 | 0 | 0 |
| Pydantic AI | 73 + 125 | 26 | 110 Mo |
| LangGraph | 88 + 125 | 46 | 136 Mo |
| CrewAI | 88 + 125 | 89 | 706 Mo |

::: notes
**À dire** : 125 lignes de règles communes. Le framework n'en épargne aucune.

**Question à poser** : Qui lit ces 89 paquets ?

**Durée** : 5 minutes.
:::

## Incident : la version mineure

- Quatre versions, un seul programme
- 1.8.1 répare, 1.9.0 ne fait plus rien
- Note de version : « Improve tool calling mechanisms »
- Quel test l'aurait arrêtée ?

::: notes
**À dire** : 30 minutes, dossier incident.

**Durée** : 3 minutes.
:::

## La grille : des poids d'abord

| Critère | Poids | Sans | LG | PAI | Crew |
|---|---|---|---|---|---|
| contrôle | 5 | 5 | 5 | 4 | 2 |
| tests | 4 | 5 | 4 | 5 | 2 |
| reprise | 4 | 1 | 5 | 3 | 2 |
| dépendances | 3 | 5 | 3 | 4 | 1 |
| lisible | 2 | 3 | 4 | 4 | 4 |
| **total** | | **70** | **78** | **72** | **37** |

::: notes
**À dire** : Nos notes, pour notre besoin. Faire changer les poids en direct.

**Question à poser** : Quel besoin ferait gagner CrewAI ?

**Durée** : 8 minutes.
:::

## Quatre questions

![](diagrams/choix.dot){height=80%}

::: notes
**À dire** : Première question : en avez-vous besoin ?

**Durée** : 5 minutes.
:::

# En vrai

## Une réparation sous accord

![](diagrams/graphe.dot){width=100%}

::: notes
**À dire** : Le champ « effet » choisit le chemin, pas le modèle.

**Question à poser** : Pourquoi pas une phrase dans la consigne ?

**Durée** : 5 minutes.
:::

## Personne ne calcule, tout attend

![](images/accord.png){height=78%}

::: notes
**À dire** : Couper le programme en direct, puis accepter.

**Durée** : 6 minutes.
:::

## Ce qui sort de chez vous

- CrewAI : rôles et noms d'outils, par défaut
- SDK OpenAI : traces d'exécution, par défaut
- Un état enregistré copie **tout**
- Lire la requête avant les données réelles

::: notes
**À dire** : Rien de malveillant. Mais votre client doit le savoir.

**Question à poser** : Où couper la télémétrie ?

**Durée** : 5 minutes.
:::

## Étude de cas : Octomind

- LangChain, douze mois en production
- Besoins plus complexes : l'équipe réduit son ambition
- Retrait en 2024, briques simples
- **Aucun chiffre** dans l'article

::: notes
**À dire** : Fabian Both, 2024. Un témoignage, pas une mesure. LangGraph répond depuis à une partie des critiques.

**Question à poser** : A-t-elle eu tort de commencer avec ?

**Durée** : 7 minutes.
:::

## À retenir

- Il porte la boucle, pas vos règles
- La requête dit la vérité
- Un frein se déclenche en test
- Version épinglée, changée seule
- Règles hors du framework : choix réversible

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- LangGraph, Pydantic AI, CrewAI
- `metier.py` ne change pas
- 13 tests communs
- À la fin : une grille, et une décision

::: notes
**À dire** : 4 heures.

**Durée** : 2 minutes.
:::
