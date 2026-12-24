# Mini-labs du chapitre 19

Trente minutes chacun. Partez de `depart.py`, sans ouvrir `corrige.py`.

| Dossier | Vous écrivez | Commande |
|---|---|---|
| `1-declencheurs` | `Portes` : webhook signé, fichier déposé, contrôle horaire, un seul traitement | `MODULE=depart python3 examples/19/mini-labs/1-declencheurs/test_declencheurs.py` |
| `2-rejouer` | `passer` et `rejouer` : isoler le document fautif, le corriger, ne refaire que lui | `MODULE=depart python3 examples/19/mini-labs/2-rejouer/test_rejouer.py` |
| `3-validation` | `Attentes` : suspendre une exécution, la reprendre par un lien | `MODULE=depart python3 examples/19/mini-labs/3-validation/test_validation.py` |

Les commandes se lancent depuis la racine du dépôt. Sans `MODULE`, les tests jouent le corrigé.

Chaque mini-lab existe déjà, tout fait, dans une plateforme : le nœud *Webhook*, le bouton *Retry*, le nœud *Wait* de n8n. Vous écrivez ici ce que ces boîtes font pour vous. Vous saurez alors ce qu'elles ne font pas.
