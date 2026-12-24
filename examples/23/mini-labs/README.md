# Les mini-labs du chapitre 23

```bash
SOLUTION=$PWD/examples/23/mini-labs/1-encadrer/depart python3 -m unittest discover -s examples/23/mini-labs/1-encadrer/tests
examples/23/mini-labs/2-politique/verifier.sh depart
SOLUTION=$PWD/examples/23/mini-labs/3-sortie/depart python3 -m unittest discover -s examples/23/mini-labs/3-sortie/tests
```

Remplacez `depart` par `corrige` pour voir la solution. Trente minutes chacun. Le premier se mesure aussi avec un vrai modèle : `1-encadrer/attaquer.py --voir`. Le deuxième demande Docker.
