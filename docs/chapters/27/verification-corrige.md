# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé.

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | B | SFT montre une bonne réponse, sans la mauvaise |
| 2 | C | A est la quantification, D la fusion |
| 3 | B | 4 × (1 000 + 1 000). A n'oublie qu'une des deux matrices |
| 4 | B | si A et B étaient nulles toutes les deux, rien n'apprendrait |
| 5 | D | on n'apprend pas à écrire comme l'utilisateur ; sans jeton de fin, il ne s'arrête pas |
| 6 | C | A et B mettent des phrases jumelles des deux côtés |
| 7 | A | B aggrave |
| 8 | B | un rang plus grand laisse oublier davantage |
| 9 | D | A arrive toujours en retard d'un jour |
| 10 | A | une règle exacte ne s'apprend pas, elle s'écrit |

# Questions ouvertes

**11.** Une adaptation enseigne une **façon de faire** : une forme, un tri, un ton. Elle retient mal des faits, et ne sait pas dire d'où ils viennent. Quand la procédure change, le modèle récite l'ancienne. Mieux vaut chercher la bonne page et la donner avec la question : la réponse cite sa source, et une page corrigée l'est tout de suite. (0,75 pour façon de faire contre faits, 0,75 pour la mise à jour ou la source.)

**12.** 16 × (2 048 + 2 048) = 65 536, et 16 × (2 048 + 8 192) = 163 840. Total 229 376, contre 4 194 304 + 16 777 216 = 20 971 520 : 1,1 %. (0,75) Fondre donne un modèle ordinaire, sans calcul en plus. On perd la possibilité de le débrancher, de changer d'adaptateur, ou d'en servir plusieurs avec une seule base. (0,75)

**13.** La marge est une **différence**. Elle monte aussi quand les deux réponses deviennent moins probables, pourvu que la rejetée baisse plus vite. (0,75) On regarde la probabilité de la réponse choisie (`logps/chosen`), et surtout les réponses vraiment écrites. (0,75)

**14.** Trois couples parmi : des erreurs recopiées, on fait relire un échantillon ; des phrases toutes pareilles, on compte les tournures ; des exemples du test qui reviennent, on compare avec le test ; des données personnelles inventées ou réelles, on les cherche ; une licence qui interdit cet usage, on la lit avant. (0,5 chacun)

# Exercice de code

```python
from collections import Counter

def preparer(exemples, interdits, maximum):
    cle = lambda q: " ".join(q.lower().split())
    interdits = {cle(q) for q in interdits}
    vues, par_reponse, gardes, refus = {}, Counter(), [], Counter()
    for question, reponse in exemples:
        q = cle(question)
        if not q or not reponse.strip():
            refus["vide"] += 1
        elif q in interdits:
            refus["fuite"] += 1
        elif q in vues and vues[q] != reponse:
            refus["contradiction"] += 1
        elif q in vues:
            refus["doublon"] += 1
        elif par_reponse[reponse] >= maximum:
            refus["trop"] += 1
        else:
            vues[q] = reponse
            par_reponse[reponse] += 1
            gardes.append((question, reponse))
    return gardes, dict(refus)
```

```python
g, r = preparer([("Disque plein", "S1"), (" disque  PLEIN ", "S1"), ("disque plein", "S2"), ("", "S1"), ("x", " "), ("Lien coupé", "R2")], ["lien  COUPÉ"], 9)
assert g == [("Disque plein", "S1")]
assert r == {"doublon": 1, "contradiction": 1, "vide": 2, "fuite": 1}
g, r = preparer([(str(i), "N0") for i in range(5)] + [("a", "S1"), ("4", "S1")], [], 3)
assert g == [("0", "N0"), ("1", "N0"), ("2", "N0"), ("a", "S1"), ("4", "S1")]   # Un refus ne laisse aucune trace.
assert r == {"trop": 2}
assert preparer([], [], 1) == ([], {})
```

- Comparer sans les majuscules ni les espaces, y compris dans `interdits` : 1 point.
- L'ordre des défauts : 1 point.
- Un couple refusé ne laisse pas de trace : 1 point. C'est l'oubli le plus courant.
- Les couples rendus tels quels, dans l'ordre : 1 point.

# Diagnostic

1. (1 point) Un même client, une même affaire, trois ou quatre tickets : tirés au hasard, ils sont **des deux côtés**. La validation mesure la mémoire. La bonne coupe se fait par affaire, puis dans le temps. L'indice qui tranche : 22 % au test, moins bien que le modèle de départ.
2. (1 point) D'abord un **oubli** : il ne répond plus à une question ordinaire, il récite un ticket. Ensuite une **fuite de données personnelles** : le nom d'une cliente et sa livraison, montrés à n'importe qui. C'est un incident à déclarer en interne, pas une question de réglage.
3. (1 point) Retirer le modèle du service. Retirer les données personnelles des tickets, et prévenir la personne chargée de leur protection. Puis recouper par affaire, et remesurer le modèle d'origine avec une bonne consigne. Réentraîner vient après. « Réentraîner avec moins d'époques » en premier : 0 sur ce point.

# Conception

| Besoin | Choix | Raison |
|---|---|----------|
| 1 | RAG | des faits, qui changent, avec une source à citer |
| 2 | code | une règle exacte, avec une clé de contrôle |
| 3 | adaptation | tri stable, gros volume, exemples disponibles, petit modèle sur place |
| 4 | consigne | douze lecteurs, une fois par semaine : rien à amortir |
| 5 | consigne | elle suffit déjà ; on y reviendra si le volume explose |

0,4 point par besoin, avec sa raison. Un autre choix bien défendu est accepté, sauf pour le 2.

Trois mesures (1 point), par exemple : mieux que la même consigne sur un modèle plus grand, **et** mieux qu'un classeur ordinaire, sur des messages plus récents que ceux de l'entraînement ; un minimum pour chacune des 40 catégories, pas une moyenne ; une part de messages « à vérifier par une personne » que l'équipe peut absorber. Le point entier demande une mesure par catégorie ou une comparaison à un repère simple.
