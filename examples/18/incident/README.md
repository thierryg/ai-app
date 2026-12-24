# Incident : une action approuvée deux fois s'exécute deux fois

```bash
python3 examples/18/incident/double.py
```

Trente minutes. Trouvez les **deux** défauts, puis comparez avec `double_corrige.py`.

1. Entre quelles lignes l'autre requête a-t-elle pu passer ?
2. Le service d'envoi sait reconnaître un doublon à sa clé. Pourquoi ne l'a-t-il pas fait ?
3. Si le programme s'arrête entre la décision et l'envoi, que se passe-t-il dans la version corrigée ? Le chapitre 20 reprend cette question.
