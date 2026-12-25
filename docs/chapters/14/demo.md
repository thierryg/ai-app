# Objectif de la démonstration

Voir trois frameworks travailler de l'intérieur : un graphe qui avance, un type qui refuse, une équipe dont on lit les messages.

# Préparation

- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- La page d'accord (`examples/14/workflows/accord`) est démarrée. Ouvrez-la à l'adresse <http://127.0.0.1:8115>.
- Un terminal ouvert dans l'image des frameworks : `docker run --rm -it cursus-ia/agents:1 bash`, avec les exemples copiés.
- Les requêtes relevées, ouvertes dans un éditeur : `examples/14/donnees/requetes.jsonl`.

# Déroulé

**Partie 1, 45 minutes : le graphe LangGraph s'exécute nœud par nœud.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | dessiner le graphe au tableau, avec la salle | trois nœuds, un cycle | où est la sortie de secours ? |
| 10 min | exemple `01` | une ligne par nœud | la trace est gratuite |
| 5 min | exemple `02` | un message contre trois | l'oubli silencieux |
| 15 min | page : lancer « Le cache est en panne », attendre la demande d'accord, **couper**, attendre le retour, accepter | la mission se termine | l'état vit dans SQLite |
| 10 min | exemple `03` | deux purges | un nœud entier est rejoué |

**Partie 2, 45 minutes : Pydantic AI refuse une sortie invalide.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | exemple `04` | deux requêtes, deux erreurs nommées | le modèle reçoit le motif |
| 10 min | ajouter un champ `cause: str`, relancer | nouveau refus, puis échec | le faux modèle ne sait pas s'adapter |
| 15 min | mini-lab 2, test du faux succès | forme juste, fait faux | valider n'est pas prouver |
| 10 min | la salle propose un validateur | une règle par groupe | sur quel fait s'appuie-t-elle ? |

**Partie 3, 30 minutes : une équipe CrewAI et ses échanges réels.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | exemple `05` | deux requêtes complètes | ils ne se parlent pas |
| 10 min | dans `requetes.jsonl`, 4e requête de CrewAI | deux messages seulement | l'historique a disparu |
| 10 min | exemple `06` | un appel payé, puis zéro | un frein se teste |

```bash
python3 scripts/conteneur.py agents /venv/langgraph/bin/python examples/14/exemples-cours/01_graphe_minimal.py
python3 scripts/conteneur.py agents /venv/pydantic/bin/python examples/14/exemples-cours/04_sortie_typee.py
python3 scripts/conteneur.py agents /venv/crewai/bin/python examples/14/exemples-cours/05_equipe.py
```

# Solution de repli

Les six exemples fonctionnent sans carte graphique et sans réseau : un faux modèle récite. Sans l'image Docker, lisez les sorties reproduites dans le cours et les requêtes relevées. La capture remplace la page d'accord.
