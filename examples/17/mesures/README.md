# Un agent ou une équipe : la mesure

Quatre nuits de garde, six services chacune, une vérité connue. Machine : Qwen3.5 4B (Q4_K_M), llama.cpp, carte de 4 Go, température 0, un passage, le 24 décembre 2026.

| Organisation | Causes justes | Première panne | Appels | Jetons par nuit | Durée |
|---|---|---|---|---|---|
| `un_appel` | 15 / 24 | 2 / 4 | 1,0 | 7 996 | 30,8 s |
| `agent` | 20 / 24 | 3 / 4 | 3,0 | 20 240 | 69,1 s |
| `equipe` | 22 / 24 | 3 / 4 | 7,0 | 9 355 | 28,5 s |
| `equipe_muette` | 22 / 24 | 0 / 4 | 7,0 | 9 303 | 27,0 s |
| `debat` | 20 / 24 | 3 / 4 | 16,5 | 24 260 | 57,3 s |

```bash
examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 6 --kv-unified --reasoning-budget 0
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/17/mesures/comparer.py
```

**Ce qu'il faut savoir pour lire ce tableau.**

- Les consignes ont été réglées sur les nuits 0 à 3 (`REGLAGE=1`), et la mesure porte sur les nuits 4 à 7.
- Un premier tirage des nuits 4 à 7, avec d'autres consignes, donnait 20/24 à `un_appel`, 19/24 à `agent` et 12/24 à `equipe`. Le changement de consignes a donc plus compté que l'organisation. Les nuits ont ensuite été tirées de nouveau.
- Vingt-quatre services, c'est peu : deux de plus ou de moins ne prouvent rien.
- Les durées varient avec la charge de la machine, jusqu'au double.
- Les tests automatiques n'utilisent pas ce script : ils ont un faux modèle.
