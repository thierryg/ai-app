# Les mini-labs du chapitre 27

```bash
L=examples/27/mini-labs
lab() { SOLUTION=$L/$1 python3 -m unittest discover -s $L/${1%%/*}/tests; }
lab 1-conversations/depart
lab 2-memoire/depart
lab 3-surapprentissage/depart
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Python suffit, sans carte graphique ni modèle.

1. **Formater un jeu de conversations.** Des tickets réels vers des messages. Qui parle, qui se tait, et de qui le modèle apprend-il ?
2. **Calculer le gain de mémoire de LoRA.** Avant de louer une carte, une minute de calcul.
3. **Repérer un surapprentissage.** Deux courbes, quatre maladies, et une validation trop belle pour être vraie.
