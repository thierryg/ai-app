# Corrigé de l'incident

| Test | Où est le défaut ? | Cause | Correction |
|---|---|---|---|
| `test_jour` | dans le **code** | le fuseau vient de la machine | le fuseau est écrit dans le programme |
| `test_total` | dans le **test** | il lit un fichier jamais ajouté à Git | les données sont dans le test |
| `test_entete` | dans l'**environnement** | la variable `EQUIPE` n'existe que sur le poste | valeur par défaut, et paramètre explicite pour le test |

**Symptôme** : trois tests échouent sur le serveur, aucun sur le poste.
**Cause** : le programme dépendait de trois éléments que personne n'avait écrits dans le dépôt.
**Correction** : chaque dépendance est déclarée dans le code ou supprimée.
**Preuve** : `reproduire.py --version corrige` affiche trois réussites des deux côtés.
**Prévention** : lancer les tests dans l'image du pipeline, sur une copie propre du dépôt, avant de publier.

## Pourquoi ne pas ajouter `TZ=Europe/Paris` au pipeline ?

Le test deviendrait vert, et la production, réglée en temps universel, continuerait de ranger les appels du soir dans le mauvais jour. On aurait fait taire le seul témoin du défaut.
