# Consignes pour un agent de développement

Plateforme du fil rouge : une API d'assistant, une gateway, et des services d'exploitation. Python, un dossier par service.

## Commandes

- Les tests d'un service : `python3 -m unittest discover -s DOSSIER`, par exemple `prevision`, `remediation` ou `veille`

## Règles

- Un service par modification. Son comportement change ? Un test change dans la même modification, et la personne qui relit en est prévenue.
- Ne modifiez jamais un test pour le faire réussir. S'il vous semble faux, dites-le et arrêtez-vous.
- `remediation/superviseur.py`, `veille/veilleur.py` et `relecture/relecteur.py` sont des copies : le modèle est dans `examples/`.
- Aucun secret dans le code : des variables d'environnement, décrites dans `.env.example`.
- N'augmentez jamais les droits, le niveau d'autonomie ou le budget d'un agent. C'est la décision d'une personne.
