# Chapitre 26 : MLOps

| Dossier | Contenu | Image |
|---|---|---|
| `donnees/` | le parc simulé, le modèle livré, les demandes de contrôle et les réponses de scikit-learn | |
| `exemples-cours/` | six exemples : question, fuite, versions, mesures, dérive, décalage | `mlops` |
| `mini-labs/` | versionner, comparer, détecter une fuite | |
| `workflows/pipeline/` | DVC, MLflow, registre, surveillance, réentraînement | `mlops` |
| `incident/` | excellent en validation, mauvais en production | `mlops` |
| `solution/` | le service `prevoir` en six langages | `langages` |

```bash
docker build -t cursus-ia/mlops:1 docker/mlops
python3 scripts/conteneur.py mlops python3 examples/26/exemples-cours/02_fuite.py
examples/26/workflows/pipeline/atelier.sh demarrer
python3 scripts/tester_exemples.py --chapitre 26
```

Refaire `donnees/attendus.json` : dans l'espace de l'atelier, après `dvc repro`, avec `faire_attendus.py`.
