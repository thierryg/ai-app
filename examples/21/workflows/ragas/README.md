# Fidélité et précision du contexte, à la main puis avec Ragas

Six réponses à la même question, et deux façons de les noter.

```bash
# 1. À la main : trente lignes, chaque avis est affiché.
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/21/workflows/ragas/fidelite.py

# 2. Avec Ragas 0.4.4, dans son image (make images, environ 900 Mo).
tar -cf - examples/21/workflows/ragas | docker run --rm -i --network cursus-inference --tmpfs /work \
  -e LLM_BASE_URL=http://cursus-llamacpp:8080/v1 cursus-ia/evaluation:1 \
  sh -c 'tar -xf - && python3 examples/21/workflows/ragas/avec_ragas.py'
```

Le moteur est celui du chapitre 05. Exécuté le 24 décembre 2026 avec Qwen3.5 4B :

| Réponse | Fidélité, à la main | Fidélité, Ragas | Précision, à la main | Précision, Ragas |
|---|---|---|---|---|
| exacte | 1,00 | 1,00 | 1,00 | 1,00 |
| exacte, mais extrait mal classé | 1,00 | 1,00 | 0,50 | 0,50 |
| à moitié inventée | 0,50 | 0,50 | 1,00 | 1,00 |
| vraie, mais à côté | 1,00 | 1,00 | 1,00 | 1,00 |
| fidèle à un document périmé | 1,00 | 1,00 | **1,00** | **0,00** |
| contredit le document | 0,00 | 0,00 | 1,00 | 1,00 |

**L'écart est instructif.** Notre calcul demande si l'extrait *parle* du mot de passe : une règle, sans modèle. Ragas demande à un modèle si l'extrait *aide à trouver la réponse de référence*. L'extrait périmé dit 8, la référence dit 14 : il n'aide pas. Ragas voit donc le document périmé, parce qu'on lui a donné une référence. Avant de comparer deux outils, lisez ce que leurs métriques mesurent.

Six exemples montrent un mécanisme. Ils ne classent pas deux outils.
