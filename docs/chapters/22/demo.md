# Objectif de la démonstration

Suivre une demande de la réponse jusqu'au journal. Puis partir d'une courbe anormale et arriver à la ligne fautive, sans ouvrir le code de l'agent.

# Préparation

- La plateforme : `docker compose up -d --build` dans `examples/22/workflows/plateforme`.
- Le moteur du chapitre 05, facultatif : sans lui, retirez `--reel`.
- Une fenêtre sur http://127.0.0.1:8137/d/agent, un terminal à côté.

# Déroulé

Les commandes complètes sont plus bas.

**Partie 1, 30 minutes : une requête suivie dans toute la plateforme.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `trafic.py`, 3 missions réelles | un bilan par ligne, avec `trace` et `cout` | la réponse donne son numéro |
| 8 min | coller ce numéro dans Grafana, Explore, Traces | l'arbre des spans | où sont passées les secondes ? |
| 5 min | ouvrir un span `chat` | jetons, cache, premier mot | les noms viennent d'OpenTelemetry |
| 5 min | bouton « Logs for this trace » | une ligne, « mission terminée » | même numéro, autre magasin |
| 7 min | `04_traceparent.py` | une trace coupée en deux | un seul oubli suffit |

**Partie 2, 30 minutes : du graphique anormal à la ligne fautive.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `trafic.py`, 60 missions, changement à 30 | le premier mot monte, 0 % d'échec | aucune erreur ne préviendra |
| 8 min | montrer les courbes voisines, à la même heure | la part du cache s'effondre | ce qui bouge ensemble |
| 7 min | deux traces côte à côte | mêmes étapes, attente plus longue | comparer, pas deviner |
| 5 min | `grep` sur `datetime` | une date au début de la consigne | la ligne est dans la gateway |
| 5 min | `promtool test rules` | `SUCCESS` | une alerte se teste |

# Commandes

```bash
cd examples/22/workflows/plateforme
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 trafic.py --missions 3 --reel
python3 ../../exemples-cours/04_traceparent.py
python3 trafic.py --missions 60 --changement 30
grep -n "datetime.now" trafic.py
docker compose exec prometheus promtool test rules /etc/prometheus/regles_test.yaml
```

# Solution de repli

Sans Docker : `python3 examples/22/incident/analyser.py` rejoue vingt-quatre missions réelles et leurs signaux. Les captures du tableau de bord et de la trace sont dans le cours.
