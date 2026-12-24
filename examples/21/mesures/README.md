# Mesurer un juge

`juger.py` fait noter par le modèle local des réponses **déjà étiquetées par une personne** au chapitre 12. Trois essais : une réponse seule, la même réponse allongée (dans les deux ordres), une réponse juste contre une fausse (dans les deux ordres).

```bash
examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/21/mesures/juger.py > /tmp/juge.jsonl
```

Mesuré le 24 décembre 2026, 982 avis de Qwen3.5 4B, conservés dans `../donnees/juge-4b.jsonl`. Le cours les relit sans modèle avec `03_accord_du_juge.py` et `04_biais_du_juge.py`.

| Le juge reçoit | Accord avec la personne | Kappa |
|---|---|---|
| la question et la réponse | 47 % | −0,01 |
| les extraits en plus | 72 % | 0,39 |
| la réponse de référence, avec `barriere etalonner` | 69 % | 0,43 |

**Dans le troisième cas, toutes les erreurs vont dans le même sens** : 41 bonnes réponses refusées, aucune mauvaise acceptée. Ce juge est trop sévère. Il ne peut pas bloquer une livraison, mais il peut servir de tri : une personne ne relit que ce qu'il refuse. Avec prudence : zéro erreur sur 47 mauvaises réponses laisse possible un taux de 6 %.

**À ne pas généraliser.** Le juge et l'auteur des réponses sont le même petit modèle, le sujet est unique, et une seule personne a étiqueté.
