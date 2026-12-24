# Incident : un client ancien échoue face à un serveur récent

- `client_ancien.py` : le SDK officiel, paquet `mcp` 1.30.0. Il commence toujours par `initialize`.
- `serveur_deux_epoques.py` : la correction, à lire après avoir cherché.
- `test_incident.py` : la panne, puis la correction, en HTTP et en `stdio`.

```bash
python3 scripts/conteneur.py agents /venv/crewai/bin/python -m unittest discover -s examples/16/incident
```

Le fichier `.image-agents` indique au banc d'essai l'environnement qui contient cette version du SDK.
