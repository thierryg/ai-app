# Les mini-labs du chapitre 29

```bash
L=examples/29/mini-labs
lab() { SOLUTION=$L/$1 python3 -m unittest discover -s $L/${1%%/*}/tests; }
lab 1-noter/depart
lab 2-simuler/depart
lab 3-annuler/depart
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Python suffit, sans aucune bibliothèque.

1. **Noter une trajectoire.** L'agent dit « réparé ». Cinq questions, posées au monde et au chemin, pas à lui.
2. **Simuler un outil défaillant.** Perdu avant, perdu après, réponse vide. Puis un appel qui y survit, sans agir deux fois.
3. **Annuler une action déjà faite.** L'ordre, ce qui ne se défait pas, et l'annulation qui échoue au milieu.
