# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé. Un mot confondu avec un autre, mais une idée claire : la moitié des points.

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | C | le fichier ne dit pas d'où il vient ; un carnet ne dit pas dans quel ordre il a tourné |
| 2 | A | il n'entraîne pas, et ne remplace ni Git, ni le magasin de données |
| 3 | B | A change les questions, C et D sont des erreurs de construction |
| 4 | D | 20 × 0,05 = 1 par jour |
| 5 | C | B confond justesse et rappel |
| 6 | B | sans trou, l'entraînement connaît le début de la période de test |
| 7 | A | B use le test, C suppose deux erreurs de même prix |
| 8 | D | personne ne prévoit l'avenir à la perfection |
| 9 | C | A fige l'erreur dans le modèle, B la cache |
| 10 | B | elle est souvent moins bonne ; elle ne surveille rien |

# Questions ouvertes

**11.** Le modèle a appris un monde : des habitudes, des prix, des concurrents. Le fichier n'a pas changé, le monde oui. Exemple : un modèle prévoit les ventes de parapluies ; un concurrent ouvre en face. Même météo, même mois, ventes divisées par deux. (0,75 pour l'idée, 0,75 pour un exemple où c'est bien la **réponse** qui change.)

**12.** Trois questions parmi : le seuil ou les réglages ont-ils été choisis en voyant ce test ? Combien de graines, et quel écart entre elles ? Le résultat tient-il pour chaque groupe ? Le test est-il encore récent ? Combien vaut cet écart de sept, en argent ou en heures ? (0,5 chacune)

**13.** Les clients appelés sont restés : ils sont notés « n'est pas parti ». Le prochain modèle apprend que ces profils ne partent pas, et cesse de les signaler. (0,75) Remèdes : noter l'appel comme une donnée à part ; garder un petit groupe tiré au sort, signalé mais non appelé, si c'est acceptable ; juger sur ce groupe. (0,75)

**14.** Quand seule la production a le droit de lire les vraies données : santé, banque, ou données qui n'ont pas le droit de quitter un pays. (0,75) Il faut un entraînement et des contrôles entièrement automatiques en production, car le modèle servi n'a été vu nulle part ailleurs. Il faut aussi un retour arrière. (0,75)

# Exercice de code

```python
def decouper(lignes, plis, horizon):
    jours = sorted({l["jour"] for l in lignes})
    taille = len(jours) // (plis + 1)
    if plis < 1 or taille < 1:
        raise ValueError("trop peu de jours")
    resultat = []
    for k in range(plis):
        fin = len(jours) - taille * (plis - 1 - k)
        juges = set(jours[fin - taille:fin])
        premier = min(juges)
        entrainement = [l for l in lignes if l["jour"] + horizon < premier]
        if not entrainement:
            raise ValueError("un pli n'a rien pour apprendre")
        resultat.append((entrainement, [l for l in lignes if l["jour"] in juges]))
    return resultat
```

```python
L = [{"jour": j, "d": d} for d in "ab" for j in range(10, 0, -1)]
J = lambda x: sorted({l["jour"] for l in x})
r = decouper(L, 2, 1)
assert [(J(a), J(b)) for a, b in r] == [([1, 2, 3], [5, 6, 7]), ([1, 2, 3, 4, 5, 6], [8, 9, 10])]
assert all(len(b) == 6 for _, b in r)
assert [J(a) for a, _ in decouper(L, 2, 0)] == [[1, 2, 3, 4], [1, 2, 3, 4, 5, 6, 7]]
for args in ((L, 2, 4), (L, 10, 0), ([], 1, 0)):
    try:
        decouper(*args)
    except ValueError:
        pass
    else:
        raise AssertionError(args)
troues = [{"jour": j} for j in (1, 2, 3, 20, 21, 22)]          # Des jours manquent : on compte en dates.
assert [(J(a), J(b)) for a, b in decouper(troues, 1, 18)] == [([1], [20, 21, 22])]
```

- Blocs sur les **jours**, et non sur les lignes : 1 point. Deux disques du même jour restent du même côté.
- Le trou, exact : 1,5 point. « Connue avant le premier jour jugé » : jour + horizon strictement inférieur. Un décalage d'un jour coûte 0,5.
- Le reste dans le premier bloc : 0,5 point.
- Les deux erreurs : 1 point.

Un trou compté en **nombre de jours présents**, et non en dates, est faux dès qu'il manque un jour.

# Diagnostic

1. (1 point) Autre chose : un **décalage entre entraînement et service**. La ligne décisive est `heure_depart 7.00 / 9.00`. La même demande donne deux valeurs. Le monde n'y est pour rien.
2. (1 point) Le fuseau horaire. Deux heures d'écart, un nouveau conteneur, une image « plus petite » : elle n'a sans doute plus les données de fuseaux, ou plus la variable `TZ`, et calcule en temps universel. Contrôle : lancer `date` dans l'ancien conteneur et dans le nouveau. L'écart de deux heures correspond à l'heure d'été en France ; l'hiver, ce serait une heure.
3. (1 point) Les résultats portent sur des livraisons d'il y a 3 à 10 jours, **avant** samedi pour la plupart. Ils parlent de l'ancien service. Il ne faut surtout pas réentraîner : on apprendrait des heures fausses. On corrige, puis on recalcule les prévisions depuis samedi. Et on ajoute au contrat un cas connu, avec une heure.

« Dérive des données, on réentraîne » : au plus 0,5 point sur l'ensemble.

# Conception

Un exemple. Toute politique cohérente avec des étiquettes **rares et lentes** convient.

| Sujet | Proposition |
|----|----------|
| Question | quels sont les vingt tronçons à inspecter ce mois-ci ? Trois équipes : le nombre d'inspections est fixe, on juge donc les **vingt premiers**, pas un seuil |
| Coût | une fuite manquée : eau perdue, trois mois de plus. Une inspection inutile : une demi-journée |
| Repère | les tronçons les plus vieux, puis ceux qui ont déjà fui |
| Découpage | dans le temps, par année. Un trou d'au moins **trois mois**, car la fuite est découverte tard. Et pas le même tronçon des deux côtés sans y réfléchir |
| Surveillance | contrat et entrées chaque jour ; résultats chaque trimestre ; par matériau et par quartier |
| Déclencheurs | au calendrier, une fois par an, et sur événement : nouveau capteur, travaux |
| Contrôles | battre le repère sur les deux dernières années ; aucun quartier oublié |
| Décision | la responsable du réseau, avec les chefs d'équipe |
| Repli | la liste des plus vieux tronçons |

**Ce qu'elle ne verra pas à temps** : tout changement de concept de moins d'un trimestre. Et un défaut plus profond : on ne trouve des fuites **que là où l'on cherche**. Si les équipes suivent le modèle, les quartiers jamais inspectés n'auront jamais de fuite connue. Réserver deux inspections sur vingt au tirage au sort.

- Question et coût adaptés à trois équipes : 0,75 point.
- Découpage et trou qui tiennent compte des trois mois : 0,75 point.
- Politique complète, avec repli et personne nommée : 0,75 point.
- L'aveu de ce que l'on ne verra pas : 0,75 point. Bonus moral, sans point, pour le tirage au sort.
