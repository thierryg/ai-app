# Mini-labs du chapitre 14

| Dossier | Sujet | Durée | Environnement |
|---|---|---|---|
| `1-graphe` | Dessiner puis coder un graphe à trois nœuds | 30 min | `langgraph` |
| `2-dependance` | Injecter une dépendance et tester sans modèle | 30 min | `pydantic` |
| `3-interception` | Intercepter les requêtes d'un framework | 30 min | `langgraph` |

Complétez `depart.py`, puis testez depuis la racine du dépôt :

```bash
python3 scripts/conteneur.py agents env MODULE=depart \
  /venv/langgraph/bin/python -m unittest discover -s examples/14/mini-labs/1-graphe
```

Aucun modèle n'est à installer.
