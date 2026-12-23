# Barème

| Partie | Points |
|------------|------|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | C | A produit du texte en plus. B agit sur le ton. D ajoute du hasard. |
| 2 | B | A, C et D laissent le calcul au modèle, sans garantie. |
| 3 | A | B est un entraînement. C dépend du fournisseur. D ne change pas le choix des informations. |
| 4 | D | A, B et C n'ont eu aucun effet notable sur le modèle mesuré. |
| 5 | B | A : l'effet apparaît bien avant la limite. C et D n'ont aucun rapport. |
| 6 | D | A : la réponse est recopiée, pas trouvée. B dit l'inverse. C est sans rapport. |
| 7 | A | B oublie la chance. C et D sont l'inverse du phénomène. |
| 8 | C | $p$ = 0,125. A exigerait six gains. B : aucun cas n'est perdu. D : rien ne l'indique. |
| 9 | D | A ajoute une inconnue. B change tout. C remplace la mesure par une opinion. |
| 10 | B | A et C n'ont pas de borne. D vient en dernier, ou avec un minimum mesuré. |

# Questions ouvertes

**11.** Huit cas changent de camp : 2⁸ = 256 suites. Zéro ou une perte : 1 + 8 = 9 suites. Autant dans l'autre sens : $p$ = 18 / 256 = 0,070 (1,5 point). Au-dessus de 0,05, on ne conclut pas (0,5 point). Oublier de doubler donne 0,035 : retirer 0,75 point.

**12.** Les anciens états ressemblent en tout point au bon : même forme, même ticket. Ils se partagent l'attention du modèle (1 point). Correction : du code garde le dernier état de chaque champ, et n'envoie que lui ; l'historique reste stocké, accessible à la demande (1 point). « Dire au modèle de prendre le dernier » n'obtient que 0,5 point : la confusion reste possible.

**13.** Utile pour le ton, le point de vue ou le public visé (0,5 point). Il ne rend pas le modèle plus exact sur des faits (0,5 point).

**14.** Refaire l'évaluation complète avec le nouveau modèle, et comparer aux mêmes cas (0,5 point). Relire aussi les instructions écrites pour l'ancien, peut-être inutiles (0,5 point).

# Exercice de code

**15.** Une solution :

```python
import re

def remplir(gabarit, valeurs):
    return re.sub(r"\{\{(\w+)\}\}", lambda trouve: valeurs[trouve[1]], gabarit)
```

| Critère | Points |
|--------------|------|
| Toutes les variables remplacées, même répétées | 1 |
| Une seule passe : la valeur insérée n'est pas relue | 2 |
| Variable absente : `KeyError` | 1 |

Une boucle de `replace` obtient 0 au deuxième critère. Passer la valeur directement comme texte de remplacement de `re.sub` fait interpréter les barres obliques inverses : retirer 0,5 point.

# Diagnostic

**16.** Responsable : `court` (1 point). Avec ou sans `ton`, retirer les exemples coûte 11 cas : 51 → 40 et 50 → 39. Les réponses hors format passent de 1 ou 2 à 12 ou 13.

L'écart de `ton` vaut un seul cas (1 point). Des changements sans importance font bouger le score davantage. Il faudrait la liste des cas gagnés et perdus, et beaucoup plus de cas.

Règle, 1 point : comparer automatiquement au rapport de production et bloquer toute version qui perd plus de cas qu'elle n'en gagne ; ou bien une seule modification par livraison.

# Conception

**17.** Il reste 16 000 − 2 000 − 1 500 − 500 = **12 000 jetons** (1 point pour un total cohérent et une réponse réservée).

Exemple de répartition : documents 6 000, historique 4 000, exemples 1 000, marge 1 000. Toute répartition justifiée convient (1 point). Arguments attendus : les documents portent les faits, les exemples fixent le format et méritent un minimum, une marge absorbe les erreurs de comptage.

Débordement de l'historique (1 point) : garder l'état actuel et les derniers tours, résumer ou écarter le reste, conserver l'original en dehors du contexte, et *signaler* ce qui a été écarté. Couper au milieu d'un message obtient 0 à cette partie.
