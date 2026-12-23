# Contexte

Cet énoncé minimal vérifie la chaîne. Écrivez un programme qui pose une question à un modèle et affiche sa réponse.

# Contrat d'entrée et de sortie

- Entrée : la question, dans la variable `QUESTION`.
- Adresse du serveur : `LLM_BASE_URL`.
- Sortie : la réponse seule, suivie d'un retour à la ligne.
- Échec : code de retour non nul, rien sur la sortie standard.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 00
```
