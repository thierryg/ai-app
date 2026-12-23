# Mini-labs du chapitre 03

| Dossier | Sujet | Durée |
|---|---|---|
| `1-premier-pipeline` | Écrire un premier pipeline de tests | 30 min |
| `2-signer` | Construire et signer une image dans le pipeline | 30 min |
| `3-critique` | Critiquer trois schémas Ops publiés en ligne | 30 min |

Pour les deux premiers, modifiez le fichier du dossier `depart`, puis contrôlez-le sans rien installer :

```bash
VERSION=depart python3 -m unittest discover -s examples/03/mini-labs/1-premier-pipeline
```

Exécutez-le ensuite pour de bon, avec l'usine de `examples/03/workflows/usine` démarrée :

```bash
./usine.sh pousser "Mini-lab 1" ../../mini-labs/1-premier-pipeline/projet ../../mini-labs/1-premier-pipeline/depart
```

Le dossier `corrige` contient une solution. Ne l'ouvrez qu'après avoir essayé.
