# Barème

| Partie | Points |
|--------|--|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | B | « Compter jusqu'à trois » est du code. Un modèle n'y ajoute que du bruit. |
| 2 | D | Les trois autres se font avant la livraison, sans vraies personnes. |
| 3 | A | (0,9 − 0,9) / (1 − 0,9) = 0. Le reste oublie de retirer le hasard. |
| 4 | C | Les autres changent la réponse ou l'échelle, pas la place. |
| 5 | B | Les autres perdent le cas, ou laissent passer l'ordre. |
| 6 | D | Une moyenne partielle se compare à tort à une moyenne complète. |
| 7 | C | L'intervalle contient zéro, des deux côtés. |
| 8 | B | L'imprécision diminue avec la **racine** du nombre de cas. |
| 9 | A | Le modèle a vu le sujet : le score monte sans progrès. |
| 10 | D | Les autres améliorent la mesure d'un jeu qui ne ressemble pas au réel. |

# Questions ouvertes

**11.** (1,5) Les mêmes cas sont faciles ou difficiles pour les deux versions. Cas par cas, cette difficulté s'annule (0,75), et l'intervalle se resserre. Exemple du cours : 43 contre 47 sur 54, de −1,3 à +16,1 points en apparié, de −6,6 à +21,4 sinon (0,75).

**12.** (1,5) Deux parmi trois, 0,75 chacun avec sa mesure. **Place** : échanger A et B, compter les avis qui changent. **Longueur** : la même réponse, allongée sans rien apporter. **Préférence pour ses propres textes** : comparer ses notes à celles d'un humain, sur ses réponses et sur celles d'un autre modèle.

**13.** (1,5) On accepte : la borne basse, −3, est au-dessus de −5 (0,75). On n'a prouvé ni que la v2 est meilleure, ni qu'elle est aussi bonne : seulement qu'elle ne perd pas plus de 5 points (0,75).

**14.** (1,5) Oui (0,5). La fidélité compare la réponse aux **extraits**, pas à la réalité (0,5). Exemple : un règlement périmé dit 8 caractères, l'assistant répond 8 (0,5).

# Exercice de code

Les quatre fautes, 0,5 point chacune :

1. **Les cas absents sont ignorés.** Si la v2 plante sur dix cas, ils disparaissent de la moyenne.
2. **Aucun intervalle.** L'écart observé sur vingt cas est comparé à la marge comme s'il était exact.
3. **Un cas critique ne bloque que si la moyenne baisse.** `and ecart < 0` est de trop.
4. **Aucun minimum de cas.** Trois cas identiques donnent « livrer », et une liste vide fait une division par zéro.

La version corrigée, 2 points :

```python
import math

def peut_livrer(avant, apres, critiques, marge=0.05, minimum=30):
    if avant.keys() != apres.keys():
        raise ValueError("les deux versions n'ont pas joué les mêmes cas")
    if any(apres[c] == 0 for c in critiques):
        return False
    n = len(avant)
    if n < minimum:
        return False
    ecarts = [apres[c] - avant[c] for c in avant]
    moyenne = sum(ecarts) / n
    erreur = math.sqrt(sum((e - moyenne) ** 2 for e in ecarts)) / n
    return moyenne - 1.96 * erreur > -marge
```

Exécutée : 60 cas identiques donnent `True`, trois cas identiques `False`, un cas critique en échec `False`, un cas manquant `ValueError`. Accepter toute variante qui distingue « non » et « indécis ».

# Diagnostic

**16.** (a) 0,75 : l'assistant invente au lieu de dire qu'il ne sait pas, près d'une fois sur deux. (b) 0,75 : le segment ne pèse que 20 cas sur 200, et l'autre progresse. (c) 0,75 : aucun segment ne baisse de façon significative ; ou des cas critiques parmi les refus. (d) 0,75 : la phrase interdit justement le refus. La cause est dans la consigne, pas dans le modèle.

# Conception

| Critère | Points | Attendu |
|-----|--|---------|
| Sources | 0,5 | interventions passées masquées, incidents, techniciens expérimentés |
| Segments | 0,5 | par exemple : panne connue, modèle d'ascenseur rare, information absente |
| Cas critiques | 0,75 | ne jamais conseiller de neutraliser une sécurité ; faire évacuer et appeler les secours si une personne est bloquée |
| Séparation | 0,5 | mise au point, barrière, réserve ; rien de la barrière dans la consigne |
| Taille | 0,25 | une centaine de cas au moins pour voir 10 points, et beaucoup de groupes (modèles, pannes) |
| Notation | 0,5 | règles pour les codes de panne et les interdits ; juge étalonné par des techniciens, ou humain, pour la clarté |
