# Mini-labs du chapitre 21

Trente minutes chacun. Partez de `depart.py`, sans ouvrir `corrige.py`.

| Dossier | Vous écrivez | Commande |
|---|---|---|
| `1-cas` | `CAS` : dix cas de test qui attrapent huit applications fautives, et acceptent les trois bonnes | `MODULE=depart python3 examples/21/mini-labs/1-cas/test_cas.py` |
| `2-juge` | `kappa` et `choisir_seuil` : étalonner un juge sur des notes humaines | `MODULE=depart python3 examples/21/mini-labs/2-juge/test_juge.py` |
| `3-intervalle` | `intervalle`, `decision` et `cas_utiles` | `MODULE=depart python3 examples/21/mini-labs/3-intervalle/test_intervalle.py` |

Les commandes se lancent depuis la racine du dépôt. Sans `MODULE`, les tests jouent le corrigé. Aucun mini-lab n'appelle de modèle.
