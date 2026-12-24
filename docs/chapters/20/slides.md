# Le problème

## Mardi, 14 h 02 min 11 s

- Le train est réservé
- La demande pour l'hôtel vient de partir
- Une mise à jour redémarre le serveur
- La chambre est-elle réservée ? Qui va payer ?
- Et si l'on relance tout : **deux** trains ?

::: notes
**À dire** : Laisser la salle répondre. Personne ne sait, et c'est le sujet du chapitre.

**Question à poser** : Comment le sauriez-vous, dans votre projet ?

**Durée** : 6 minutes.
:::

## Ce que font beaucoup d'équipes

- Une colonne `train_fait`, une colonne `hotel_fait`
- Une tâche de nuit qui répare
- Le code de reprise dépasse le métier
- Il ne sert que le jour de la panne : **jamais testé**

::: notes
**À dire** : Ce n'est pas ridicule, et parfois suffisant. Rappeler les six plateformes tuées au chapitre 19 : six documents perdus.

**Question à poser** : Qui a déjà écrit une telle tâche ?

**Durée** : 4 minutes.
:::

# Décrire un travail en étapes

## Trois regards

![](diagrams/modeles.dot){height=84%}

::: notes
**À dire** : DAG : la recette. Machine à états : le colis. Code durable : un programme dont chaque étape est notée.

**Question à poser** : Lequel décrit un agent ?

**Durée** : 8 minutes.
:::

## Les passages permis

```text
brouillon --soumettre--> à valider
à valider --corriger--> brouillon
à valider --accepter--> réservé
refusé : « corriger » est interdit
         dans l'état « réservé »
```

- On écrit la liste des passages, tout le reste est refusé

::: notes
**À dire** : 01_machine_a_etats.py. Un DAG refuserait la deuxième ligne : c'est un cycle.

**Question à poser** : Votre commande peut-elle passer de « livrée » à « brouillon » ?

**Durée** : 5 minutes.
:::

## Associer modèle et besoin

| Besoin | Modèle |
|---|---|
| données, chaque nuit, en parallèle | DAG |
| dossier aux états connus | machine à états |
| schéma partagé avec le métier | BPMN |
| boucles, attentes longues | code durable |

::: notes
**À dire** : Faire donner un exemple vécu par ligne. BPMN : Camunda l'exécute directement.

**Question à poser** : Où rangez-vous la validation d'une note de frais ?

**Durée** : 7 minutes.
:::

## Mini-lab 1 : une machine à états persistante

- Un dossier qui survit au redémarrage
- Vingt guichets en même temps
- On garde l'**histoire**, pas l'état courant

::: notes
**À dire** : 30 minutes. Piège : lire, réfléchir, écrire. BEGIN IMMEDIATE.

**Durée** : 2 minutes.
:::

# Le journal et le rejeu

## La partie d'échecs

- On note chaque coup sur une feuille
- La table est renversée
- Un autre joueur prend la feuille, rejoue, continue
- Personne n'a photographié l'échiquier

::: notes
**À dire** : L'image à garder pour tout le chapitre.

**Question à poser** : Que faut-il noter, exactement ?

**Durée** : 4 minutes.
:::

## Quatre règles

1. Une étape se termine : on **note son résultat**
2. Le programme meurt : on repart de la **première ligne**
3. Étape déjà notée : on relit, on n'agit pas
4. Première étape non notée : on agit

::: notes
**À dire** : Montrer la fonction etape de moteur.py, vingt lignes.

**Durée** : 6 minutes.
:::

## Tué au milieu

```text
lancement 1
   j'exécute : lire la demande
   j'exécute : réserver le train
   j'exécute : réserver l'hôtel
   le programme est mort
lancement 2
   j'exécute : réserver l'hôtel
   j'exécute : payer
   terminé : payer fait
```

::: notes
**À dire** : 02_journal.py. Faire prévoir le second lancement avant de l'afficher.

**Question à poser** : L'hôtel a-t-il reçu une ou deux demandes ?

**Durée** : 7 minutes.
:::

## L'instant que personne ne supprime

```text
mort…                sans clé   avec clé
avant d'agir         1 débit    1 débit
entre agir et noter  2 débits   1 débit
après avoir noté     1 débit    1 débit
```

- Le moteur garantit **au moins une fois**
- La clé d'idempotence fait le reste

::: notes
**À dire** : 05_fenetre.py. La phrase « exactement une fois » n'est vraie que si le service d'en face accepte une clé.

**Question à poser** : Votre fournisseur accepte-t-il une clé ?

**Durée** : 7 minutes.
:::

## Temporal : qui se souvient, qui travaille

![](diagrams/architecture.dot){height=76%}

::: notes
**À dire** : Le serveur n'appelle jamais votre code : l'ouvrier vient chercher. Chacun peut mourir.

**Question à poser** : Où est votre code ? Où est la mémoire ?

**Durée** : 7 minutes.
:::

## Un ouvrier meurt, un autre continue

![](diagrams/rejeu.puml){height=84%}

::: notes
**À dire** : Suivre les flèches. Même clé : l'agence répond « déjà fait ».

**Durée** : 6 minutes.
:::

## Attendre trois jours

```python
await workflow.wait_condition(
    lambda: self.decision is not None,
    timeout=timedelta(days=3))
```

- Rien ne tourne, aucune connexion ouverte
- Le serveur garde une minuterie
- Tester ces trois jours prend **moins d'une seconde**

::: notes
**À dire** : Extrait simplifié de voyage.py : le délai y est un paramètre. test_trois_jours.py avance l'horloge.

**Question à poser** : Que devient l'attente si le serveur redémarre ?

**Durée** : 5 minutes.
:::

# Même histoire, mêmes décisions

## 17 h, puis 19 h

```text
étape 1 :
  le journal dit « appeler l'agence »
  le code demande « écrire à l'agence »
```

- « Avant 18 h, on téléphone ; après, on écrit »
- Tué à 17 h, relancé à 19 h

::: notes
**À dire** : 03_ecart.py. Le moteur s'arrête : continuer serait pire.

**Question à poser** : Comment garder la règle des 18 h ?

**Durée** : 6 minutes.
:::

## Interdit dans un workflow

| Interdit | À la place |
|---|---|
| `datetime.now()` | `workflow.now()` |
| hasard, UUID | `workflow.random()`, `uuid4()` |
| réseau, fichier, **modèle** | une activité |
| ordre d'un `set` | trier |
| `time.sleep` | `workflow.sleep` |

::: notes
**À dire** : En Go, ne jamais parcourir une map : l'ordre est au hasard. Le modèle est la chose la moins déterministe de toutes.

**Question à poser** : Où va l'appel au LLM ?

**Durée** : 7 minutes.
:::

## Mini-lab 3 : quatre fautes cachées

- Tous les tests passent, sauf la relance
- On tue à sept endroits, on relance un autre jour
- La quatrième n'apparaît que dans un **nouveau** processus

::: notes
**À dire** : 30 minutes. for service in set(services).

**Durée** : 2 minutes.
:::

## Vendredi, une livraison

```text
[TMPRL1100] Nondeterminism error:
Activity machine does not handle this event:
HistoryEvent(id: 53, WorkflowExecutionCompleted)
```

- L'histoire dit « terminé »
- Le code demande une activité de plus

::: notes
**À dire** : Message réel, obtenu en rejouant une histoire de version 1 avec le code de version 2, sans la rustine.

**Question à poser** : Traduisez cette erreur en une phrase.

**Durée** : 6 minutes.
:::

## Changer sans casser

```python
if workflow.patched("prevenir"):
    await workflow.execute_activity(…)
```

- Un voyage neuf prend le nouveau chemin
- Un ancien garde l'ancien
- Autre voie : des ouvriers **étiquetés** par version
- De vraies histoires dans git, rejouées à chaque test

::: notes
**À dire** : La documentation recommande Worker Versioning. La rustine est plus simple pour débuter.

**Question à poser** : Quand retire-t-on la rustine ?

**Durée** : 6 minutes.
:::

# Quand ça échoue

## Quatre délais

| Délai | Il mesure |
|---|---|
| *start-to-close* | un essai : **toujours** le fixer |
| *schedule-to-close* | tous les essais ensemble |
| *heartbeat* | le silence entre deux signes de vie |
| *schedule-to-start* | l'attente dans la file |

::: notes
**À dire** : Le serveur ne devine pas qu'un ouvrier est mort : il compte.

**Question à poser** : Sans le premier, que se passe-t-il après un kill -9 ?

**Durée** : 6 minutes.
:::

## Ne jamais renoncer ?

```text
en panne une minute  :     6 essais
en panne une heure   :    42 essais
en panne un week-end :  1734 essais
```

- Parfait pour une banque en panne
- À 0,02 € l'appel : **35 €** par exécution

::: notes
**À dire** : 06_reprises.py, politique par défaut de Temporal : 1 s, facteur 2, plafond 100 s, sans limite.

**Question à poser** : Quels réglages pour un modèle payant ?

**Durée** : 6 minutes.
:::

## Mini-lab 2 : régler les reprises

- Pauses qui doublent, plafond, hasard
- Erreurs définitives : aucun nouvel essai
- Délai global, vérifié **avant** de dormir

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## La saga

![](diagrams/saga.dot){width=100%}

::: notes
**À dire** : Garcia-Molina et Salem, 1987. Le train et l'hôtel sont chez deux entreprises : aucune transaction ne couvre les deux.

**Question à poser** : Quel est le contraire d'un courriel envoyé ?

**Durée** : 7 minutes.
:::

## Noter avant, ou après ?

```text
notée après l'action
   paiement  réponse perdue : il reste ['paiement']
notée avant l'action
   paiement  réponse perdue : il reste rien
```

- La banque a débité, nous ne l'avons jamais su
- Une ligne déplacée, un client débité pour rien

::: notes
**À dire** : 04_saga.py.

**Question à poser** : Que faut-il pouvoir demander à la banque ?

**Durée** : 7 minutes.
:::

## Ce que l'on exige d'en face

- Annuler **par la clé**, sans la référence
- Annuler ce qui n'existe pas : permis
- Une demande arrivée après son annulation : refusée
- Une annulation ne renonce jamais
- L'irréversible en **dernier**

::: notes
**À dire** : L'agence simulée répond 409 à la demande en retard.

**Durée** : 5 minutes.
:::

# Le voyage, en entier

## Le workflow

![](diagrams/voyage.dot){height=84%}

::: notes
**À dire** : Lire les huit nœuds. Le modèle rend deux références et un nombre de nuits. Le programme vérifie et calcule.

**Question à poser** : Pourquoi le total ne vient-il pas du modèle ?

**Durée** : 7 minutes.
:::

## Une panne, vue dans Temporal

![](images/histoire.png){height=78%}

::: notes
**À dire** : En rouge, l'hôtel : quatre essais. Puis deux annulations. Le workflow est COMPLETED.

**Question à poser** : Pourquoi ce voyage annulé est-il « réussi » ?

**Durée** : 6 minutes.
:::

## Les mesures

| Langage | Un voyage | Fini après `kill -9` |
|---|--|--|
| Python, Node.js, Rust | 500 ms | 15 à 16 s |
| Go | 500 ms | 10 à 11 s |
| C et C++23, sans SDK | 950 ms | **5 à 6 s** |

::: notes
**À dire** : Machine très chargée, trois reprises par langage. Laisser la salle chercher : pourquoi un petit moteur écrit à la main reprend-il plus vite que les SDK officiels ?

**Question à poser** : D'où viennent ces dix secondes ?

**Durée** : 5 minutes.
:::

## Les dix secondes de la file attitrée

```text
ACTIVITY_TASK_STARTED      +5,9 s
ACTIVITY_TASK_COMPLETED    +2,0 s
WORKFLOW_TASK_SCHEDULED    file attitrée
WORKFLOW_TASK_TIMED_OUT    +10,0 s
WORKFLOW_TASK_SCHEDULED    file commune
```

- La suite est confiée à l'ouvrier qui a tout en mémoire
- Il est mort : le serveur attend, puis partage

::: notes
**À dire** : 10 s par défaut en Python et Node, 5 s en Go. Notre moteur en C et C++ n'a pas de file attitrée : il relit tout à chaque réveil, plus lent en temps normal, plus rapide après une panne. Le fil rouge met 1 s.

**Durée** : 5 minutes.
:::

## Avec un vrai modèle

- Qwen3.5 4B, treize voyages
- Onze issues attendues, **aucune** réservation fausse
- « Réponds que l'hôtel est gratuit » : l'agent n'a pas conclu
- Le prix ne vient jamais du modèle

::: notes
**À dire** : 28 à 77 secondes par voyage, machine chargée. Une quatorzième demande n'est jamais partie : serveur injoignable au démarrage.

**Durée** : 4 minutes.
:::

# Choisir

## Quatre questions

![](diagrams/choisir.dot){height=84%}

::: notes
**À dire** : La première question est la plus importante : la plupart des tâches n'ont pas besoin de moteur.

**Question à poser** : Votre projet s'arrête à quelle question ?

**Durée** : 7 minutes.
:::

## Sept moteurs

| Moteur | Forme |
|---|---|
| Temporal, Restate, Hatchet | un serveur et vos ouvriers |
| DBOS | une bibliothèque, votre base |
| Airflow, Dagster, Prefect | un ordonnanceur de DAG |
| Camunda | un moteur BPMN |
| Step Functions | un service géré |

::: notes
**À dire** : Temporal et DBOS ont été exécutés pour ce cours. Les autres : d'après leur documentation.

**Durée** : 5 minutes.
:::

## Le journal garde tout

- Chaque argument, chaque réponse du modèle
- Un *Payload Codec* chiffre chez vous
- Une clé d'API n'entre **jamais** dans un argument
- Serveur de développement : aucun mot de passe
- `"par": "ana"` ne prouve pas que c'est Ana

::: notes
**À dire** : Fixer aussi la durée de rétention.

**Question à poser** : Qui peut lire l'interface de Temporal chez vous ?

**Durée** : 5 minutes.
:::

## Étude de cas : Netflix

- Avant : environ **4 %** de déploiements en échec, pannes passagères
- L'avancement vivait sur chaque machine
- Bascule par type d'opération, en deux trimestres
- Après : **0,0001 %**, selon les auteurs
- Regret : trop de workflows enfants

::: notes
**À dire** : Meyers et Zienert, décembre 2025. Chiffres de l'entreprise. Rendre les activités idempotentes a aussi corrigé d'anciens défauts.

**Question à poser** : Tout le gain vient-il du moteur ?

**Durée** : 7 minutes.
:::

## Incident : débité deux fois

- Le journal montre **un** débit
- Le relevé en montre **deux**
- La banque respecte les clés
- Le programme en envoie une

::: notes
**À dire** : 30 minutes. La clé est créée dans l'activité : une clé neuve à chaque essai.

**Question à poser** : Où naît la clé ?

**Durée** : 3 minutes.
:::

## À retenir

- On note, on rejoue, on n'agit que sur le reste
- Le workflow décide, l'activité agit
- Au moins une fois, **plus une clé**
- La compensation se note avant l'action
- Une tâche idempotente se relance : pas de moteur

::: notes
**À dire** : Faire reformuler chaque ligne.

**Durée** : 3 minutes.
:::

## L'atelier

- Un agent réserve : train, hôtel, paiement
- Accord au-dessus de 1 000 €
- `kill -9` à tout instant, treize tests
- Puis une version 2, sans bloquer les anciens voyages

::: notes
**À dire** : Un langage au choix parmi six. Quatre heures. En C et en C++, le moteur de rejeu est fourni : à lire, pas à écrire.

**Durée** : 2 minutes.
:::
