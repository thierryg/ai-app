# Incident du chapitre 14

Depuis une mise à jour « mineure » de CrewAI, l'agent rend des phrases étranges et ne répare plus rien. Aucune erreur n'apparaît.

`releve.jsonl` contient huit essais réels, faits par `sonde.py` : quatre versions de CrewAI (1.8.1, 1.9.0, 1.15.0 et 1.15.54), et deux façons de répondre pour le modèle. Le programme et les réponses récitées sont toujours les mêmes. Chaque ligne garde les requêtes envoyées, les outils exécutés et l'état final du service.

```bash
python3 examples/14/incident/analyser.py
```

Lisez d'abord les deux premières requêtes des versions 1.8.1 et 1.9.0. Pour ajouter une version, installez-la dans un environnement neuf, puis lancez `sonde.py texte` et `sonde.py natif` avec son interprète.
