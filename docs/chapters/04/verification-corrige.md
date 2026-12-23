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
| 1 | B | A convient, mais coûte plus cher. C écrit du texte. D donne un seul vecteur par mot, sans la phrase. |
| 2 | C | Le favori peut être faux. Le choix glouton favorise les boucles. La longueur n'est pas concernée. |
| 3 | B | `a` + `b` apparaît 3 fois, `b` + `a` 2 fois. C suppose que `ab` existe déjà. |
| 4 | C | Tous les experts doivent être en mémoire. A confond vitesse et mémoire. |
| 5 | A | Le masque dit qui voit qui, mais ne donne pas la distance. Les jetons ne changent pas. |
| 6 | B | C'est l'effet du masque causal. Les autres propositions n'ont aucun lien. |
| 7 | C | La marge est d'environ 8 points pour 100 questions. Rien ne prouve que le test soit faux. |
| 8 | A | B, C et D n'expliquent pas une erreur qui persiste sur un mot isolé, à température nulle. |
| 9 | B | A se décide avant l'entraînement. C relève de la quantification. D : aucune étape ne le garantit. |
| 10 | B | 2 × 24 × 4 × 64 × 2 = 24 576 octets. A oublie que clés *et* valeurs sont gardées. |

# Questions ouvertes

**11.** Word2Vec : un vecteur par mot. Transformer : l'attention seule, tronc commun. BERT : encodeur. T5 : encodeur-décodeur. GPT-3 : décodeur, échelle. InstructGPT : consigne et préférences. LLaMA : décodeur à poids ouverts. Mixtral : décodeur à experts. DeepSeek-R1 : raisonnement. Kimi K3 : experts, attention hybride et images. Barème : 0,2 point par modèle.

**12.** Produits : 1, 0, 1. Divisés par √2 : 0,707 ; 0 ; 0,707. Exponentielles : 2,028 ; 1 ; 2,028. Somme : 5,056. Poids sans masque : **0,40 ; 0,20 ; 0,40** (1 point). Avec masque, le deuxième jeton ne voit pas le troisième. Somme : 3,028. Poids : **0,67 ; 0,33 ; 0** (1 point).

**13.** Le modèle produit une suite probable, et rien dans le calcul ne vérifie qu'elle est vraie (0,5 point). Parade : interroger l'adresse ou l'identifiant cité, et refuser s'il n'existe pas (0,5 point).

**14.** La température 0 prend toujours le jeton le plus probable (0,5 point). Avec `top_p`, on tire au hasard dans le plus petit groupe dont le total atteint 90 % (0,5 point).

# Exercice de code

```python
def top_p(probabilites, p):
    ordre = sorted(range(len(probabilites)), key=lambda i: (-probabilites[i], i))
    total, resultat = 0.0, [0.0] * len(probabilites)
    for i in ordre:
        resultat[i] = probabilites[i]
        total += probabilites[i]
        if total >= p:
            break
    return [x / total for x in resultat]
```

| Critère | Points |
|--------------|------|
| Ordre décroissant, avec égalité départagée | 1 |
| Le jeton qui fait atteindre `p` est gardé | 1 |
| La somme du résultat vaut 1 | 1 |
| Il reste au moins un jeton, même avec un `p` très petit | 1 |

# Diagnostic

**16.** Première coupure : la réponse utile dépasse 400 jetons, elle est tronquée. Répétition : le choix glouton entretient une boucle jusqu'à la limite (1 point). Dans les deux cas, la raison d'arrêt est la longueur : elle ne suffit donc pas. La **part de groupes de jetons répétés** les distingue (1 point). Corrections : demander une réponse plus courte ou augmenter la limite pour l'une ; relever la température ou pénaliser légèrement, et couper dès qu'une boucle est détectée, pour l'autre (1 point).

# Conception

**17.** Réponse attendue, 1 point par ligne :

- l'écart ne prouve rien : sur 200 questions, la marge autour de 80 % est d'environ ± 5,5 points ;
- les conditions diffèrent : éditeur contre laboratoire indépendant, effort maximal contre réglage par défaut. Le test est public, donc une contamination est possible ;
- essayer les deux sur 30 à 50 questions privées, en français, tirées du travail des techniciens, avec les réglages, le délai et le coût réels.
