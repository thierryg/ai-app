# Incident du chapitre 11

Depuis le nouveau moteur, les clients ne trouvent plus les pièces par leur référence. `releve.jsonl` contient, pour 60 questions, les cinq premières réponses de l'ancien moteur (BM25), du nouveau (vecteurs et HNSW), et d'une recherche exacte avec les mêmes vecteurs. Les réponses sont réelles : `fabriquer.py` les a produites avec multilingual-e5-small et FAISS.

```bash
python3 examples/11/incident/analyser.py
```

Cherchez d'abord avec votre propre script : que perd-on à cause de l'index, et que perd-on à cause du modèle ? Le cours donne ensuite l'explication.
