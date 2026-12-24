# Incident du chapitre 10

Des caractères illisibles apparaissent dans un tiers des fragments. `fragments.jsonl` contient 60 documents, avec le lignage de chaque fragment : source, extracteur, version de la chaîne et date d'ingestion. Le corpus est **fabriqué** par `fabriquer.py`, mais le défaut est réel : la version 8 du nettoyage exécute le code fautif.

```bash
python3 examples/10/incident/analyser.py
```

Cherchez d'abord avec votre propre script : quel champ du lignage sépare les fragments abîmés des autres ? Le cours donne ensuite l'explication.
