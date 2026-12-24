# Contexte

Chaque matin, l'équipe d'exploitation reconstitue la nuit : quels services sont tombés, pourquoi, et lequel en premier. Les journaux appartiennent à plusieurs équipes, qui n'utilisent pas le même langage. Vous allez mesurer un agent seul, puis construire une équipe qui se parle en A2A.

# Objectifs

- Mesurer un agent seul : qualité, jetons, durée.
- Écrire un spécialiste joignable en A2A 1.0.
- Écrire un superviseur qui répartit, suit, annule et rassemble.
- Signaler ce qui manque au lieu de le cacher.
- Décider, chiffres en main, si l'équipe vaut son coût.

# Prérequis

- Agent borné (chapitre 13), JSON-RPC et jetons (chapitre 16).
- Mini-labs du chapitre 17 terminés.
- Aucun modèle n'est nécessaire pour les tests. La découverte et l'approfondissement utilisent le moteur du chapitre 05.

# Architecture de départ

- `examples/17/donnees` : huit nuits, leur vérité, et les consignes des modèles.
- `examples/17/mesures/comparer.py` : la mesure des cinq organisations.
- `examples/17/tests/test_equipe.py` : 23 comportements, communs à tous les langages.
- `examples/17/tests/a2a-1.0.json` : le schéma officiel. Chaque réponse lui est comparée.
- Votre travail : `examples/17/travail/<langage>/`, avec un `Makefile` et les cibles `construire`, `commande` et `executer`.

# Contrat d'entrée et de sortie

**`agent PORT`** écoute en HTTP : la carte sur `/.well-known/agent-card.json`, les demandes sur `/a2a`.

**`superviseur`** lit une ligne JSON par enquête et rend une ligne :

```json
{"demande": "Que s'est-il passé ?", "services": ["api", "base"], "delai": 60}
```

`services` et `delai` sont facultatifs. Sans `services`, le modèle choisit. La réponse contient `etat` (`complet`, `partiel` ou `echec`), `premiere`, `rapports`, `manquants`, `reponse`, `jetons` et `suivi`.

Un rapport : `{"service", "cause", "heure", "preuve"}`. La cause est l'une des six de `consignes.json`. Sans panne, `heure` et `preuve` sont nulles.

| Variable | Pour | Rôle |
|------|---|----------|
| `CONSIGNES` | les deux | fichier des consignes et du schéma |
| `LLM_BASE_URL`, `LLM_MODEL` | les deux | le modèle |
| `NOM` | agent | nom dans la carte et dans le trajet |
| `JOURNAUX` | agent | dossier des fichiers `.log` |
| `JETONS` | agent | jeton → nom du client |
| `PLACES` | agent | enquêtes simultanées, 2 par défaut |
| `AGENTS`, `JETON` | superviseur | adresses des agents, et son jeton |

**Règles à respecter.**

- Le modèle montre un numéro de ligne. Le programme recopie la ligne et l'heure.
- Annuler coupe l'appel au modèle. Un résultat tardif est jeté.
- Le même `messageId`, du même client, donne la même tâche.
- Une tâche d'un autre client n'existe pas.
- La demande d'origine ne part pas chez les agents : seulement le service.
- Le jeton ne part jamais vers une adresse d'une autre machine que celle de la carte.

# Travail demandé

## Découverte

**45 minutes : mesurer l'agent unique de référence.**

1. Démarrez le moteur, comme dans `mesures/README.md`.
2. Lancez `comparer.py un_appel,agent`. Notez les causes justes, les jetons et la durée.
3. Classez les erreurs : panne manquée, panne inventée, mauvaise cause.
4. Écrivez **avant de continuer** : à partir de quel résultat garderez-vous une équipe ?

## Application

**45 minutes : superviseur et spécialistes.** D'abord dans un seul programme, sans réseau. Une fonction par journal, puis le rassemblement. Où placez-vous la comparaison des heures ?

**45 minutes : exposer un agent en A2A.** La carte, `SendMessage`, `GetTask`, puis les erreurs. Validez avec le schéma officiel.

**45 minutes : exécuter en parallèle et fusionner.** Une tâche par service, avec `returnImmediately`. Rapports et manques restent séparés.

**30 minutes : panne et annulation.** Un agent absent, un agent trop lent, un agent qui répond à côté. Puis un remplaçant.

## Approfondissement

**30 minutes : comparer qualité, durée et coût.** Lancez les cinq organisations. Remplissez la phrase du cours : « elle coûte … fois plus, elle répond juste … fois de plus ». Avez-vous respecté votre critère du début ?

**Pour aller plus loin** : lancez votre agent dans `workflows/equipe`, à la place de l'un des trois. Personne ne doit voir la différence.

# Critères de réussite

- Les 23 tests communs passent.
- Le client officiel interroge votre agent (`examples/17/interop/client_officiel.py`).
- Votre décision s'appuie sur vos chiffres, et sur un critère écrit avant la mesure.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 17 --langage python3
```

Un seul test, pendant la mise au point :

```bash
SOLUTION=$PWD/examples/17/travail/python3 python3 examples/17/tests/test_equipe.py -k annulation
```

# Durée par étape

Quatre heures. Si le temps manque, gardez la découverte, l'agent A2A et la panne.

| Étape | Durée |
|--------------|-----|
| Mesure de référence | 45 min |
| Superviseur et spécialistes | 45 min |
| Agent A2A | 45 min |
| Parallèle et fusion | 45 min |
| Panne et annulation | 30 min |
| Comparaison | 30 min |

# Indices

::: {.indice titre="1, toutes mes demandes reçoivent -32009"}
L'en-tête `A2A-Version` manque. Son absence veut dire « 0.3 ».
:::

::: {.indice titre="2, SendMessage ne rend jamais la main"}
C'est le comportement normal, sans `returnImmediately` : il attend la fin ou une pause. Pensez à réveiller ceux qui attendent quand l'état change, y compris pour INPUT_REQUIRED.
:::

::: {.indice titre="3, la tâche annulée redevient COMPLETED"}
Le travail s'est terminé après l'annulation. Avant d'écrire un résultat, relisez l'état, sous le même verrou.
:::

::: {.indice titre="4, l'annulation ne coupe rien"}
L'appel au modèle se fait dans un autre fil. Il faut garder de quoi l'interrompre : la prise réseau, un `AbortController`, un `context`.
:::
