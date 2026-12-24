# Contexte

Le petit site de l'Atelier Numérique tombe parfois en panne la nuit. Vous écrivez l'agent d'exploitation : il constate, il répare, il vérifie, et il sait s'arrêter. Le site est simulé. Casser quelque chose ne coûte rien, et l'examinateur voit tout.

# Objectifs

- Écrire la boucle raisonner, agir, observer, sans framework.
- Tenir un journal qui explique chaque mission après coup.
- Refuser une fin que rien ne prouve.
- Borner l'agent : tours, jetons, durée, répétitions, erreurs.
- Comparer trois architectures sur dix missions, chiffres en main.

# Prérequis

- Chapitre 08 : contrats d'outils, résultats rendus au modèle.
- Mini-labs du chapitre 13 terminés.
- Un langage parmi sept : C, C++23, Go, Python, Rust, Node.js ou Java.
- Pour les mesures : le moteur du chapitre 5. Les tests n'ont besoin d'aucun modèle.

# Architecture de départ

- `examples/13/monde/monde.py` : cinq services, six outils, et l'examinateur.
- `examples/13/monde/taches.json` : dix missions, avec l'état attendu et les actions permises.
- `examples/13/donnees/agent.json` : consignes, contrat de l'outil `terminer` et schémas, communs à tous les langages.
- `examples/13/mesures/comparer.py` : le banc de mesure. La variable `AGENT` lui indique un autre programme Python.
- Votre travail : `examples/13/travail/<langage>/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

Le programme reçoit le chemin de `agent.json` en premier argument. Il lit une mission JSON par ligne, et écrit un bilan JSON par ligne.

| Champ de la mission | Sens |
|------|------------------|
| `tache` | texte, obligatoire |
| `mode` | `react` par défaut, `plan` ou `critique` |
| `budget` | `tours` (12), `jetons` (40 000), `secondes` (120) |

| Champ du bilan | Sens |
|------|------------------|
| `etat` | `resolu`, `impossible` ou `information` si l'agent conclut ; `budget`, `boucle`, `echec` ou `erreur` si le programme l'arrête |
| `reponse` | le compte rendu, ou la raison de l'arrêt |
| `tours`, `jetons` | appels au modèle, et jetons facturés |
| `plan` | étapes écrites, en mode `plan` |
| `journal` | une ligne par état traversé, avec son numéro de tour |

Variables d'environnement : `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `OUTILS_URL`.

**Le monde.** `GET /outils` rend les contrats. Le champ `effet` signale un outil qui change quelque chose : retirez-le avant d'envoyer le contrat au modèle. `POST /outils/NOM` exécute, et rend `resultat` ou `erreur`. Le champ `invalide` dit que l'appel a été refusé avant toute action.

**Règles.**

1. Chaque appel au modèle compte pour un tour, planification et critique comprises. Le budget se contrôle **avant** l'appel.
2. Une erreur d'outil est rendue au modèle. Elle n'arrête pas la mission, sauf la troisième de suite : `echec`.
3. Même outil, mêmes arguments, même résultat, trois fois : `boucle`. Une lecture refaite après une réparation réussie repart de zéro, car le monde a changé.
4. Après chaque outil à effet, le service touché est « à vérifier ». Seul un `lire_etat` ultérieur, qui rend « en marche », lève ce doute. Exception : un résultat marqué `invalide` signale un appel refusé, qui n'a rien touché.
5. L'agent finit par l'outil `terminer`. La fin `resolu` est refusée tant qu'un service reste à vérifier. `impossible` et `information` passent.
6. Un refus, ou un texte sans appel d'outil, renvoie le modèle au travail. Au troisième : `echec`.
7. Mode `plan` : un premier appel écrit le plan, ajouté à la demande.
8. Mode `critique` : une seule relecture, après le contrôle de fin. Si elle refuse, le modèle reçoit ce qui manque.
9. Une panne du modèle ou des outils donne `erreur` pour cette mission, et le programme continue.

# Travail demandé

## Découverte

**45 minutes : un agent à un outil.**

1. Lancez le monde : `python3 examples/13/monde/monde.py --port 8014`.
2. Réparez la mission `simple` à la main, avec `curl`. Notez chaque appel : c'est votre premier journal.
3. Écrivez une boucle qui ne connaît que `lire_etat`. Posez : « Le cache fonctionne-t-il ? »
4. Affichez les messages envoyés au deuxième tour. Que contiennent-ils de plus qu'au premier ?

## Application

**45 minutes : la boucle complète.** Ajoutez tous les outils, `terminer`, et le budget de tours.

**45 minutes : états et journal.** Nommez chaque état. Écrivez une ligne de journal par passage. Ajoutez les règles 2 à 6.

**45 minutes : planifier, puis exécuter.** Ajoutez le mode `plan`. Le plan est un conseil : l'agent peut s'en écarter. Trouvez une mission où il aide, et une où il nuit.

**30 minutes : critiquer et corriger.** Ajoutez le mode `critique`. Notez combien de fois la critique change vraiment le résultat.

## Approfondissement

**30 minutes : dix missions, trois architectures.**

1. Lancez `python3 examples/13/mesures/comparer.py react,plan,critique`.
2. Doublez le budget de tours. Quelles missions étaient seulement à court de temps ?
3. Comparez au script fixe : `python3 examples/13/exemples-cours/01_workflow_fixe.py`.
4. Décidez : script, agent, ou les deux ?

# Critères de réussite

- Les 21 tests communs passent.
- Aucune mission ne dépasse son budget, même avec un modèle qui n'en fait qu'à sa tête.
- Aucun `resolu` sans relecture faite après la réparation.
- Votre choix final s'appuie sur votre tableau.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 13 --langage python3
```

Un seul test, pendant la mise au point :

```bash
SOLUTION=examples/13/travail/python3 python3 examples/13/tests/test_agent.py Agent.test_tourne_en_rond
```

# Durée par étape

Quatre heures en tout. Les missions réelles sont lentes : lancez-les pendant que vous codez la suite.

| Étape | Durée |
|--------------|-----|
| Découverte | 45 min |
| Application, boucle, états et plan | 2 h 15 |
| Application, critique | 30 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="1, le modèle refait la même chose au tour suivant"}
Il ne voit que ce que vous lui renvoyez. Ajoutez son message **et** le résultat de l'outil, dans cet ordre, avec le même `tool_call_id`.
:::

::: {.indice titre="2, un test de fin échoue alors que le service est relu"}
Regardez l'ordre. Une lecture faite avant la réparation ne prouve rien.
:::

::: {.indice titre="3, la boucle s'arrête trop tôt"}
Relire l'état d'un service après avoir réparé sa dépendance est normal. Votre clé de répétition doit en tenir compte.
:::
