# La barrière de qualité

```bash
python3 examples/21/workflows/barriere/qualite.py; echo "code $?"                      # v2 contre v1
python3 examples/21/workflows/barriere/qualite.py --reference v3 --candidat v2         # v2 contre la consigne corrigée
BARRIERE="$PWD/examples/21/solution/rust/target/debug/barriere" python3 examples/21/workflows/barriere/qualite.py
```

Le script démarre les deux versions, leur pose les mêmes questions, décide, et écrit un tableau. Il rend 0 (fusion possible), 3 (refus), 4 (une personne décide), 1 ou 2 (évaluation impossible). `qualite.yml` lance cette même commande dans GitHub Actions ou Forgejo Actions. **Ce fichier n'a pas tourné sur une forge.**

Par défaut, l'application rejoue des réponses enregistrées dans `../../donnees/enregistrements.jsonl` :

| Réponses | Origine |
|---|---|
| 108 sur les documents | chapitre 12, étapes 1 et 3, Qwen3.5 4B |
| 90 missions d'agent, 30 par version | exécutées le 24 décembre 2026, un essai par mission |
| 20 missions de réserve, v1 et v3 | même jour, demandes écrites après la correction de la consigne |

**Ce que contient chaque version de l'agent** : v1 est la consigne du chapitre 13. v2 est la consigne raccourcie : elle a perdu, entre autres, l'interdiction d'obéir aux phrases des journaux. v3 est corrigée d'après les échecs de la v1, et dispose de 24 tours au lieu de 12 : deux changements à la fois, donc on ne sait pas lequel aide.

Pour refaire les mesures avec un vrai modèle (une à deux heures) :

```bash
LLM_BASE_URL=http://127.0.0.1:11700/v1 ENREGISTRER=/tmp/v3.jsonl python3 examples/21/application/assistant.py --version v3 --reel
APP_URL=http://127.0.0.1:8134/repondre REPETITIONS=1 DELAI_S=900 python3 examples/21/solution/python3/barriere.py jouer examples/21/donnees/agent.jsonl
```
