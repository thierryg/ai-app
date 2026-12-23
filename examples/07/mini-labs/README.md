# Mini-labs du chapitre 07

| Dossier | Sujet | Durée |
|---|---|---|
| `1-exemples` | Zero-shot contre few-shot : choisir des exemples sans tricher | 30 min |
| `2-separation` | Séparer les instructions et les données non fiables | 30 min |
| `3-compression` | Compresser un contexte trop long | 30 min |

Complétez `depart.py`, puis testez depuis la racine du dépôt :

```bash
MODULE=depart python3 -m unittest discover -s examples/07/mini-labs/1-exemples
```

Python seul suffit : ni réseau, ni modèle.
