# Mini-labs du chapitre 04

| Dossier | Sujet | Durée | Image |
|---|---|---|---|
| `1-langues` | Tokeniser le même texte dans plusieurs langues | 30 min | `ia` |
| `2-attention` | Calculer une attention sur papier, puis vérifier | 30 min | aucune |
| `3-cache` | Mesurer l'effet du cache de clés et de valeurs | 30 min | `ia` |

Les programmes marqués `ia` ont besoin de PyTorch et du petit modèle fourni :

```bash
python3 scripts/conteneur.py ia python3 examples/04/mini-labs/1-langues/compter.py
python3 scripts/conteneur.py ia env MODULE=depart python3 examples/04/mini-labs/3-cache/mesurer.py
```

**Mini-lab 1.** Remplacez les messages par une phrase de votre métier, dans trois langues que vous lisez. Prédisez l'ordre des coûts, puis mesurez. Expliquez l'écart entre le plus ancien tokeniseur et le plus récent.
