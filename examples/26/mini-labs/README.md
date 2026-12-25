# Les mini-labs du chapitre 26

```bash
L=examples/26/mini-labs
lab() { SOLUTION=$L/$1 python3 -m unittest discover -s $L/${1%%/*}/tests; }
lab 1-version/depart
lab 2-essais/depart
lab 3-fuite/depart
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Python suffit, sans aucune bibliothèque.

1. **Versionner un jeu de données.** Même contenu, même empreinte, sur toute machine. L'ordre des fichiers sur le disque ne doit pas compter.
2. **Comparer deux expériences.** Avant de dire « meilleur », vérifiez que les deux ont passé le même examen, sans voir les réponses. Puis demandez-vous ce que vaut le hasard.
3. **Détecter une fuite.** Trois fuites dans quinze lignes. Pour chaque variable : « est-ce que je la connais, ce jour-là ? »
