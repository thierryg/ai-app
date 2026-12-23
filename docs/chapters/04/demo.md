# Objectif de la démonstration

Ouvrir un vrai modèle : voir ses jetons, ses poids d'attention et sa distribution, puis modifier les réglages et observer le texte.

# Préparation

- Image construite : `make images`. Aucun réseau n'est ensuite nécessaire.
- Un terminal en grands caractères, à la racine du dépôt.
- Le vote sur la température, fait pendant le cours, noté au tableau.

Les commandes, à préparer dans l'historique du terminal :

```bash
ia() { python3 scripts/conteneur.py ia python3 "examples/04/$@"; }
ia mini-labs/1-langues/compter.py
ia modele-reel/1_regarder.py
ia workflows/generation/tracer.py
ia exemples-cours/05_echantillonnage.py
ia modele-reel/2_temperature.py
ia incident/generer.py --temperature 0.3
```

# Déroulé

**Partie 1, 30 minutes : regarder à l'intérieur.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 8 min | `compter.py` | 15 jetons en anglais, 19 en français | le découpage de « redémarrer » |
| 10 min | `1_regarder.py` | 5 jetons, 30 couches, 9 têtes | le premier jeton « parking », puis `the` devant `Paris` |
| 5 min | la même commande, avec une phrase de la salle | d'autres poids | faire prédire le premier mot |
| 7 min | `tracer.py` | sept nœuds numérotés | le premier jeton est plus lent que les suivants |

**Partie 2, 30 minutes : changer les réglages.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 7 min | `05_echantillonnage.py` | six distributions | le classement ne change jamais |
| 8 min | `2_temperature.py` | charabia à 1,8 | un tirage improbable en entraîne d'autres |
| 5 min | `generer.py` | 51 % de répétition | reprendre le vote de la salle |
| 10 min | la même, avec `--temperature 0.3`, puis `0.8`, puis `--penalite 1.3` | la boucle reste, puis disparaît | un seul tirage ne prouve rien |

# Solution de repli

- **Image absente** : les exemples du dossier `exemples-cours` n'ont besoin que de Python. Les sorties du modèle réel sont dans le cours.
- **Machine lente** : le programme `2_temperature.py` accepte moins de tirages, en réduisant `range(3)`.
- **Textes différents** : d'autres versions de bibliothèques peuvent changer le tirage. Commenter ce qui est affiché, pas ce qui était prévu.
