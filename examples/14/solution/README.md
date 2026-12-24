# Interprétation de l'énoncé

Le piège est de croire que l'on compare des frameworks. On compare des **frontières** : ce que chacun décide à votre place, et ce qu'il vous laisse décider. Le bon rendu n'est pas « LangGraph gagne ». C'est un tableau, et une phrase : « nous choisissons X parce que… ».

# Démarche

1. Lire `metier.py`, qui contient déjà toutes les règles.
2. Porter le chemin heureux : une réparation, une relecture, une fin.
3. Faire passer les tests un par un, en commençant par les freins.
4. Intercepter les requêtes, et noter chaque surprise.
5. Remplir la grille à la fin, jamais avant.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|-------|-------|
| Règles dans chaque agent | court au début | trois copies qui divergent |
| Règles communes, habillage mince | on change de framework en moins de cent lignes | le framework sert peu |
| Tout confier au framework | moins de code | ses règles remplacent les vôtres |

# Architecture retenue

La deuxième. `commun/metier.py` compte 125 lignes et n'importe que la bibliothèque standard. Chaque agent en compte moins de 90.

# Implémentation

## LangGraph : deux nœuds

```{include="examples/14/solution/langgraph/agent.py" lignes="67-73"}
```

Le suivi est un champ de l'état. Il est donc enregistré avec le reste. Chaque nœud en fait une **copie** avant de le changer : LangGraph enregistre en arrière-plan, et une modification sur place fausserait l'état après une coupure. Un frein ne lève donc pas d'exception : il remplit le champ `arret`, et une arête mène à la fin. LangChain range les appels illisibles dans `invalid_tool_calls`, à part : les oublier fait attendre le modèle sans fin.

## Pydantic AI : la fin est un type

```{include="examples/14/solution/pydantic_ai/agent.py" lignes="28-30"}
```

Le framework tient déjà les compteurs. On les recopie, au lieu de compter deux fois. `sequential=True` empêche deux réparations en parallèle.

## CrewAI : reprendre la main

```{include="examples/14/solution/crewai/agent.py" lignes="20-30"}
```

Le crochet est **global** au programme : une seule mission à la fois, d'où le dictionnaire `MISSION`. Une exception levée dans un outil devient un texte pour le modèle. On la garde donc de côté, et le crochet suivant la relance.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------|------------|
| Exception ordinaire dans le crochet | `budget_de_tours` |
| Frein levé dans un outil CrewAI | `tourne_en_rond` |
| Appels illisibles oubliés | `appel_invalide_sans_effet` |
| Texte accepté comme une fin | `du_texte_n_est_pas_une_fin` |
| Ancien état servi par un cache | `relire_apres_une_reparation_donne_le_nouvel_etat` |

# Différences entre langages

Un seul langage ici, Python. Les différences sont entre frameworks.

**L'historique après un refus.** LangGraph et Pydantic AI le gardent. CrewAI recommence avec deux messages. C'est la différence la plus lourde de conséquences pour un agent qui agit.

**La liberté.** LangGraph laisse écrire chaque appel, donc envoie exactement ce que l'on a écrit : 3 351 caractères au premier appel, contre 3 321 sans framework. Pydantic AI ajoute `strict` et `tool_choice: required`. CrewAI ajoute un rôle, un but et des phrases en anglais : 3 780 caractères.

**La rigueur.** Pydantic AI refuse une réponse de serveur mal formée. C'est agaçant avec un moteur local, et précieux en production.

# Tests et résultats

Les 13 tests communs passent avec les trois frameworks. Mission récitée, démarrage compris : 2,5 s pour LangGraph, 3,1 s pour Pydantic AI, 14,7 s pour CrewAI, 0,1 s sans framework.

| Dix missions, Qwen3.5 4B | Réussies | Succès annoncés à tort | Tours | Jetons par mission |
|--------|--|--|--|---|
| Sans framework (chapitre 13) | 7 | 0 | 10,0 | 16 458 |
| LangGraph | 7 | 0 | 10,0 | 16 458 |
| Pydantic AI | 8 | 0 | 10,8 | 18 145 |
| CrewAI | 8 | 0 | 10,1 | 15 123 |

: Le même modèle, les mêmes règles, quatre programmes. Un seul passage par mission {#tbl:reel}

La branche demandée à l'étape « reprise » tient en trois lignes dans `apres_decision` : comptez dans `suivi["journal"]` les réparations acceptées pour ce service, et envoyez vers la fin au-delà d'une.

# Améliorations possibles

- Une colonne de plus : le SDK d'agents de votre fournisseur, avec les mêmes 13 tests.
- Un test qui compare la première requête à une copie de référence : il casse à chaque changement caché.
- Le même graphe avec PostgreSQL à la place de SQLite, pour plusieurs programmes à la fois.
- Une politique de reprise par outil : rejouer un redémarrage, jamais un paiement.
