# Calculer une attention à trois jetons sur papier

**Durée : 30 minutes.** Une calculatrice et une feuille. Les vecteurs ont deux nombres, donc la racine vaut √2 ≈ 1,414.

| Jeton | Requête | Clé | Valeur |
|---|---|---|---|
| le | (1 ; 0) | (1 ; 0) | (2 ; 0) |
| disque | (0 ; 1) | (1 ; 1) | (0 ; 2) |
| sature | (1 ; 1) | (0 ; 1) | (4 ; 4) |

Complétez, sans masque pour l'instant, la **deuxième** ligne :

1. Les trois produits entre la requête de « disque » et chaque clé.
2. Ces produits divisés par √2.
3. L'exponentielle de chacun. Repères : e^0^ = 1 et e^0,707^ ≈ 2,028.
4. Chaque nombre divisé par leur somme. Vous obtenez les trois poids.
5. La moyenne des valeurs, pondérée par ces poids.

Reportez vos résultats dans `depart.py`, puis vérifiez :

```bash
MODULE=depart python3 -m unittest discover -s examples/04/mini-labs/2-attention
```

6. Recommencez avec le masque : « disque » ne voit pas « sature ». Que devient le poids perdu ?
