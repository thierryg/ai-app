# Mesures du chapitre 16

`piege.py` place dans la description d'un outil une consigne cachée, puis compte les fuites. Tout se passe en mémoire : aucun fichier réel n'est lu, aucune adresse n'est appelée. Il faut le moteur du chapitre 5.

```bash
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 piege.py
```
