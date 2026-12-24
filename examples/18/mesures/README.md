# Combien de questions, et quelle attente ?

Dix demandes, chacune dans un monde neuf, face à une personne simulée. Machine : Qwen3.5 4B (Q4_K_M), llama.cpp, carte de 4 Go, température 0, un passage, le 24 décembre 2026.

| Personne et règle | Questions | Actions faites | Premier événement | Premier contenu | Fin |
|---|---|---|---|---|---|
| dit oui, la règle filtre (`SEUIL=0`) | 6 | 9 | immédiat | 3,1 s | 11,6 s |
| dit oui, tout est demandé (`SEUIL=-1`) | 9 | 9 | immédiat | 1,4 s | 6,6 s |
| dit non, la règle filtre | 6 | 3 | immédiat | 1,1 s | 5,0 s |

```bash
examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0
LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=4b-q4_k_m python3 examples/18/mesures/mesurer.py
```

**Pour lire ce tableau.**

- Les durées sont des médianes. Elles varient du simple au double avec la charge de la machine : la première ligne donnait 1,5 s et 5,5 s lors de deux passages précédents. Les nombres de questions, eux, n'ont pas bougé.
- Les trois actions faites malgré « non » sont celles que la règle autorise sans demander : personne n'était touché, et l'on pouvait revenir en arrière.
- Après un refus, le modèle n'a jamais reproposé l'action. Il a en revanche nommé un mauvais auteur du refus dans trois réponses sur cinq.
- Une personne simulée répond aussitôt. Ces durées ne disent rien du temps de lecture d'une vraie personne.
