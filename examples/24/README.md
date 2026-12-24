# Chapitre 24 : gouvernance, conformité et gestion des risques

Peu de programmes ici, et beaucoup de documents à instruire. **Ce chapitre n'est pas un avis juridique** : il vous apprend à préparer le travail avec un juriste.

| Dossier | Contenu |
|---|---|
| `exemples-cours/` | classer, dater, ordonner des risques, mesurer par groupe, suivre une donnée, juger un contrôle humain |
| `mini-labs/` | classer six systèmes, écrire une fiche de modèle, effacer une personne |
| `outil/` | le contrôleur de dossier |
| `workflows/conformite/` | la porte : elle joue les preuves, et sait quand une signature ne vaut plus rien |
| `depart/dossier/` | le dossier vide de l'atelier |
| `solution/dossier/` | le dossier complet de la plateforme fil rouge |
| `incident/` | un dossier fictif, cinq écarts |

```bash
python3 examples/24/outil/controler.py examples/24/solution/dossier
python3 -m unittest discover -s examples/24/outil
python3 -m unittest discover -s examples/24/workflows/conformite
```

**La signature de la solution peut être tombée.** Les chapitres suivants modifient la plateforme. La porte le dira : c'est son métier. Relisez, puis signez de nouveau.
