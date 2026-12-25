# Les mini-labs du chapitre 30

```bash
L=examples/30/mini-labs
lab() { SOLUTION=$L/$1 python3 -m unittest discover -s $L/${1%%/*}/tests; }
lab 1-seuil/depart
lab 2-saison/depart
lab 3-runbook/depart
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Python suffit, sans aucune bibliothèque.

1. **Poser un seuil, et compter.** Quatre cases, deux questions. Et parfois une réponse gênante : aucun seuil ne convient.
2. **Détecter une anomalie saisonnière.** Cinq cents un dimanche à 3 h, c'est la sauvegarde. Cinq cents un lundi à 11 h, c'est une panne.
3. **Rendre une procédure exécutable.** Une phrase du wiki devient un programme. La phrase tenait en une ligne. Pourquoi le programme en fait-il vingt ?
