# Workflows du chapitre 20

| Dossier | Contenu | Démarrer |
|---|---|---|
| `voyage` | serveur Temporal de développement, agence, deux ouvriers | `docker compose up -d --build --wait` |
| `dbos` | la même saga sans serveur, journal dans SQLite | `python3 scripts/conteneur.py durable /venv/dbos/bin/python examples/20/workflows/dbos/test_dbos.py` |
| `trois-jours` | l'attente de trois jours, testée en moins d'une seconde | `python3 scripts/conteneur.py durable /venv/temporal/bin/python examples/20/workflows/trois-jours/test_trois_jours.py` |

L'interface de Temporal est sur `http://127.0.0.1:8132`, l'agence sur `http://127.0.0.1:8131`. Tout écoute sur 127.0.0.1 : le serveur de développement n'a **aucun mot de passe**.

Avec un vrai modèle, moteur du chapitre 05 démarré : `MODELE_URL=http://cursus-llamacpp:8080/v1 MODELE=4b-q4_k_m docker compose up -d`, puis `docker network connect cursus-inference cursus-voyage-ouvrier-1`, et de même pour l'ouvrier 2.

Tout effacer, journal compris : `docker compose down -v`.
