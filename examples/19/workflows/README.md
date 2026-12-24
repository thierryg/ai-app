# Les cinq plateformes

Une à la fois : elles partagent le bureau, sur le port 8130. Créez le réseau une fois :

```bash
docker network create --subnet 10.214.4.0/28 cursus-inference
```

| Dossier | Démarrer | Entrée pour les tests | Place |
|---|---|---|---|
| `n8n` | `docker compose up -d --build` | `http://127.0.0.1:8123/webhook/documents` | 1,1 Go |
| `node-red` | `docker compose up -d --build` | `http://127.0.0.1:8124/documents` | 0,4 Go |
| `activepieces` | idem, puis `python3 installer.py` | l'adresse affichée | 1,6 Go |
| `langflow` | idem, 30 secondes d'attente | `http://127.0.0.1:8126/api/v1/run/documents?stream=false` | 1,8 Go |
| `dify` | idem, puis `python3 installer.py` | `http://127.0.0.1:8127/v1/workflows/run` | 4 Go |

Les tests, depuis la racine du dépôt :

```bash
export BUREAU=http://127.0.0.1:8130
ENTREE=http://127.0.0.1:8123/webhook/documents python3 examples/19/tests/test_documents.py

ENTREE="http://127.0.0.1:8126/api/v1/run/documents?stream=false" ENVELOPPE=langflow \
  ENTETES='{"x-api-key": "cle-de-tp"}' python3 examples/19/tests/test_documents.py

ENTREE=http://127.0.0.1:8127/v1/workflows/run ENVELOPPE=dify \
  ENTETES='{"Authorization": "Bearer app-…"}' python3 examples/19/tests/test_documents.py
```

Arrêter et tout effacer : `docker compose down -v`. Les images restent : `docker image rm` libère la place.

Les comptes créés par `installer.py` sont fictifs et locaux. Toutes les clés par défaut sont des clés d'exercice. Le modèle est celui du bureau, factice. L'éditeur de Langflow n'est pas dans l'image choisie : `LANGFLOW_IMAGE=langflowai/langflow:1.14.1` l'ajoute.

`workflows/langflow/flux/documents.json` se refabrique à partir des composants :

```bash
cd examples/19/workflows/langflow
docker run --rm -v "$PWD:/t:ro" --entrypoint python langflowai/langflow-backend:1.14.1 /t/fabriquer.py > /tmp/documents.json
mv /tmp/documents.json flux/documents.json
```
