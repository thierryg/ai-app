# Les mini-labs du chapitre 25

```bash
L=examples/25/mini-labs
lab() { python3 scripts/conteneur.py langages env SOLUTION=$L/$1 python3 -m unittest discover -s $L/${1%%/*}/tests; }
lab 1-sondes/depart
lab 2-paquet/depart
lab 3-reseau/depart
python3 scripts/conteneur.py langages python3 $L/3-reseau/joindre.py $L/3-reseau/depart/regles.yaml
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Aucun cluster nécessaire : l'image `langages` contient Helm.

1. **Sondes et ressources.** Lisez les deux lignes de commentaire du fichier. Faites la multiplication `periodSeconds × failureThreshold` avant de lancer le test.
2. **Paquet Helm.** Créez `depart/service/` : `Chart.yaml`, `values.yaml`, `essai.yaml`, `templates/`. Le fichier `values.schema.json` permet de refuser une valeur inconnue.
3. **Réseau.** Lancez `joindre.py` d'abord. Fermez tout, regardez, puis ouvrez.
