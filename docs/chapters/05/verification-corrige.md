# Barème

| Partie | Points |
|------------|------|
| QCM | 6 |
| Questions ouvertes | 4 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | B | ONNX vise d'autres moteurs. Un fichier pickle peut exécuter du code. |
| 2 | A | B allonge l'écriture, pas l'attente. C et D changeraient aussi le débit. |
| 3 | B | 100 / 5 = 20 relectures complètes des poids par seconde. |
| 4 | C | 32 768 / 8. A oublie le partage. D est un maximum de modèle, sans rapport. |
| 5 | D | Q2_K se construit sans erreur et répond 0 sur 30. C est faux aussi : l'outil peut remplacer des formats. |
| 6 | C | Les demandes attendent leur tour. Le débit total stagne, il ne s'effondre pas. |

# Questions ouvertes

**7.** Poids : 8 000 000 000 × 5 / 8 = 5 milliards d'octets, soit **4 768 Mio** (0,5 point). Cache par jeton : 2 × 32 × 8 × 128 × 2 = 131 072 octets, soit 128 Kio (0,5 point). Jetons : 4 × 8 192 = 32 768, d'où **4 096 Mio** (0,5 point). Total : environ **8 864 Mio**, plus les tampons (0,5 point). Le cache pèse presque autant que les poids.

**8.** La médiane résiste aux valeurs extrêmes, la dispersion dit si l'on peut s'y fier (1 point). Exemple recevable : une demande sur dix attend 20 secondes, parce que le modèle est rechargé. La médiane reste à 60 ms, et 10 % des utilisateurs sont mécontents (1 point).

# Exercice de code

```python
def mesures(evenements, debut, jetons):
    visibles = [instant for instant, texte in evenements if texte]
    if not visibles:
        return None, None
    ecriture = visibles[-1] - visibles[0]
    debit = (jetons - 1) / ecriture if jetons > 1 and ecriture > 0 else None
    return (visibles[0] - debut) * 1000, debit
```

| Critère | Points |
|--------------|------|
| Le bloc vide n'est pas le premier jeton | 1 |
| Le débit exclut l'attente initiale | 1 |
| Le calcul utilise `jetons - 1` intervalles, et non le nombre de blocs | 1 |
| Aucun texte, ou un seul instant : pas de division par zéro | 1 |

# Diagnostic

**10.** Hypothèse : le cache, seize fois plus grand, a chassé des couches vers la mémoire vive. Le gigaoctet libre est la marge que le moteur se réserve (1 point). Vérifications : nombre de couches placées sur la carte, dans le journal ou avec `ollama ps` ; même mesure avec l'ancien contexte (1 point). Correction : revenir au contexte réellement utile, ou quantifier le cache, et démarrer avec `-fit off` pour qu'un manque de mémoire devienne un refus visible (1 point).

# Conception

**11.** Réponse attendue, 1 point par ligne :

- par le débit : 1 demande par seconde × 150 jetons = 150 jetons par seconde, soit 38 % d'une carte ;
- par la loi de Little : durée 0,25 + 150 / 40 = 4 s, donc 4 demandes présentes, et 6 places à 70 %. **Une carte suffit**, avec 10 places ;
- un risque non couvert : rafales, prompts longs qui allongent le TTFT, ou panne de l'unique carte. Une seconde carte se justifie par la disponibilité, pas par le débit.
