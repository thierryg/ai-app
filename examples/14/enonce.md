# Contexte

L'agent du chapitre 13 fonctionne, et il est à vous. Votre équipe hésite : faut-il le porter dans un framework ? Vous allez le faire **trois fois**, avec les mêmes tests, puis décider sur des faits.

# Objectifs

- Porter un agent dans LangGraph, Pydantic AI et CrewAI.
- Garder les règles du métier hors des frameworks.
- Relever ce que chacun envoie vraiment au modèle.
- Reprendre une mission coupée.
- Remplir une grille pondérée, et la défendre.

# Prérequis

- Chapitre 13 terminé : boucle, budget, contrôle de fin.
- Mini-labs du chapitre 14 terminés.
- Image des frameworks : `make images`.
- Pour les mesures : le moteur du chapitre 5. Les tests n'ont besoin d'aucun modèle.

# Architecture de départ

- `examples/14/solution/commun/metier.py` : budget, outils, preuves et boucles. **Fourni.** Lisez-le en premier.
- `examples/14/tests/test_frameworks.py` : 13 comportements, identiques pour tous.
- `examples/13/monde/` : le monde simulé et les dix missions.
- `examples/14/mesures/intercepter.py` : garde toutes les requêtes d'une mission récitée.
- Votre travail : `examples/14/travail/<framework>/agent.py`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

Le même qu'au chapitre 13. Le programme reçoit `agent.json` en argument, lit une mission JSON par ligne, et écrit un bilan JSON par ligne. `metier.servir(conduire)` s'en charge.

Il vous reste **une fonction** : `conduire(demande, suivi)`. Elle rend `(issue, compte_rendu)`, ou lève `metier.Arret`.

| Fonction fournie | Quand l'appeler |
|--------|--------------|
| `contrats()` | au début : contrats d'outils, et noms de ceux qui ont un effet |
| `avant_appel(suivi)` | juste avant **chaque** appel au modèle |
| `executer(suivi, …)` | pour chaque outil demandé |
| `verifier(suivi, issue, texte)` | quand le modèle dit avoir fini ; rend ce qui manque, ou rien |
| `refuser(suivi, raison)` | quand le modèle répond sans outil |

# Travail demandé

## Découverte

**45 minutes : porter l'agent dans LangGraph.**

1. Dessinez le graphe : deux nœuds suffisent, « décider » et « agir ».
2. Écrivez l'état. Quel champ a besoin d'un réducteur ?
3. Codez les nœuds, puis l'arête conditionnelle de fin.
4. Affichez `draw_mermaid()`. Est-ce votre dessin ?

## Application

**45 minutes : branches, cycles et reprise.** Partez de `examples/14/workflows/accord`. Coupez le programme pendant une mission, puis pendant une demande d'accord. Que refait-il, que ne refait-il pas ? Ajoutez une branche : une seule réparation acceptée par service.

**45 minutes : le même agent avec Pydantic AI.** La fin devient un type. Placez votre contrôle dans `output_validator`. D'où viennent les nombres de tours et de jetons ?

**45 minutes : le même agent avec CrewAI.** Un rôle, une tâche. Déclenchez **chaque** frein : le budget arrête-t-il vraiment la mission ?

**30 minutes : tests communs et mesures.** Lancez `intercepter.py` sur vos trois agents. Pour chacun : caractères de la première requête, réglages ajoutés, et messages envoyés après une fin refusée.

## Approfondissement

**30 minutes : une grille étendue à deux autres frameworks.**

1. Choisissez deux noms dans le tableau des technologies. Dépôt archivé ? Écartez-le.
2. Lancez `mesures/minimal.py` pour smolagents et pour le SDK d'OpenAI.
3. Répondez aux dix questions de la référence technique, avec une preuve pour chaque réponse.
4. Fixez vos poids **avant** vos notes. Décidez, et dites ce qui vous ferait changer d'avis.

# Critères de réussite

- Les 13 tests passent pour chaque framework porté.
- `metier.py` n'a pas changé, et n'importe aucun framework.
- Chaque frein a été déclenché au moins une fois sous vos yeux.
- Votre grille contient des mesures à vous, pas seulement des avis.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 14 --langage langgraph
python3 scripts/tester_exemples.py --chapitre 14 --langage pydantic_ai
python3 scripts/tester_exemples.py --chapitre 14 --langage crewai
```

# Durée par étape

Quatre heures en tout. Si le temps manque, gardez LangGraph et un seul des deux autres.

| Étape | Durée |
|--------------|-----|
| Découverte, LangGraph | 45 min |
| Application, reprise | 45 min |
| Application, Pydantic AI et CrewAI | 1 h 30 |
| Application, tests et mesures | 30 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="1, LangGraph oublie la demande"}
Le champ `messages` a besoin de `add_messages`. Sans lui, le dernier message remplace tous les autres.
:::

::: {.indice titre="2, CrewAI dépasse le budget"}
Une exception ordinaire dans un crochet est affichée, puis ignorée. Cherchez `HookAborted`. Et une exception levée par un outil devient un texte.
:::

::: {.indice titre="3, le test lit du JSON illisible"}
Quelqu'un d'autre écrit sur la sortie standard. `metier.servir` détourne ces textes : l'utilisez-vous ?
:::

::: {.indice titre="4, Pydantic AI refuse la réponse du faux modèle"}
Il vérifie la forme de la réponse : `id`, `object` et `model` doivent être présents.
:::
