# Les mini-labs du chapitre 28

```bash
L=examples/28/mini-labs
lab() { SOLUTION=$L/$1 python3 -m unittest discover -s $L/${1%%/*}/tests; }
lab 1-versionner/depart
lab 2-garde/depart
lab 3-rejouer/depart
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Python suffit, sans aucune bibliothèque.

1. **Versionner l'ensemble.** Cinq pièces, un seul nom. Et une question : quand a-t-on le droit de comparer deux notes ?
2. **Placer un garde-fou, et mesurer son coût.** Il laisse passer des dangers, et il refuse de bonnes réponses. Mesurez les deux.
3. **Rejouer une réponse passée.** Une ligne du départ rend tout rejeu impossible. Cinq verdicts, du plus grave au plus rassurant.
