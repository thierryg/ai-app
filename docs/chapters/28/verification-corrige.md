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
| 1 | B | A ouvre le cycle, C le referme |
| 2 | C | le journal décrit l'usage ; une clé est un secret, jamais dans une version |
| 3 | B | D est faux : il en faut davantage |
| 4 | C | le calcul groupé suffit à changer un arrondi |
| 5 | D | A fait voir les deux versions à presque tout le monde |
| 6 | A | l'empreinte ne change pas, seul le seuil monte |
| 7 | B | la demande est identique : rien n'a bougé chez nous |
| 8 | C | les jetons lus viennent de nous, pas du modèle |
| 9 | A | deux examens différents ne se comparent pas |
| 10 | B | sans la date, la demande refaite est une autre demande |

# Questions ouvertes

**11.** Trois parmi : le modèle est loué, donc il peut changer ou être retiré, d'où une sentinelle et un agenda ; un changement est un texte, donc n'importe qui peut livrer, d'où une barrière sur les prompts ; il y a mille bonnes réponses, d'où des règles, un juge et une évaluation cas par cas ; la vérité n'arrive pas seule, d'où la lecture d'un échantillon ; chaque réponse se paie, d'où un plafond de jetons. (0,5 chacune, conséquence comprise.)

**12.** Une réponse dépend aussi du modèle, des réglages, de l'index et des gardes. (0,5) Avec le prompt seul, on ne peut ni refaire une réponse, ni dire quelle pièce a causé une baisse. (0,5) Il faut un nom pour l'ensemble, et le noter à chaque réponse. (0,5)

**13.** Non. Avec 27 % d'échecs, on attend 5 ou 6 échecs sur 20 ; en voir 8 arrive souvent par hasard. (0,75) On attend une centaine de questions, sauf défaut grave, où l'on arrête au premier cas. (0,75)

**14.** Environ 600 personnes gênées chaque jour, pour 12 attaques arrêtées, et 3 qui passent quand même. (0,75) La garde seule ne protège donc pas, et elle gêne beaucoup : on la rend plus précise, on limite ce que l'assistant a le droit de faire, et on propose une issue aux personnes refusées. (0,75)

# Exercice de code

```python
def isoler(bonne, mauvaise, noter):
    pieces = [p for p in bonne if bonne[p] != mauvaise[p]]
    if not pieces:
        return "identiques", []
    reference, basse = noter(bonne), noter(mauvaise)
    if basse >= reference:
        return "ailleurs", []
    if len(pieces) == 1:                      # Cette version est la mauvaise : elle est déjà notée.
        return "coupables", pieces
    pertes = {p: reference - noter({**bonne, p: mauvaise[p]}) for p in pieces}
    coupables = sorted((p for p in pieces if pertes[p] > 0), key=lambda p: -pertes[p])
    return ("coupables", coupables) if coupables else ("ensemble", pieces)
```

| Point vérifié | Points |
|---|---|
| Pièces différentes, et cas « identiques » sans aucun appel | 0,75 |
| Échange d'**une** pièce à la fois, à partir de la bonne | 1,25 |
| Tri, égalités dans l'ordre | 0,75 |
| « ailleurs » et « ensemble » | 0,75 |
| Aucun appel en double, y compris avec une seule pièce | 0,5 |

Modifier `bonne` sur place, au lieu d'en faire une copie, contamine les essais suivants : 1 point sur 1,25 au plus pour l'échange.

# Diagnostic

**16.**

1. Le **modèle** du fournisseur. (0,25) Preuves : le nom exact a changé, de 0611 à 1203, et vingt demandes identiques donnent vingt réponses différentes. (0,5) Les jetons lus sont stables : nous envoyons toujours la même chose, donc ni le prompt ni l'index ne sont en cause. (0,5)
2. Peu de gens donnent leur avis. Une réponse plus longue et plus aimable plaît, même sans source. (0,5)
3. Dans l'heure : demander le nom exact d'avant, `aria-pro-0611`, s'il est encore servi ; sinon, repli ou message prudent ; et prévenir. (0,5) Dans la semaine : évaluer la nouvelle version du modèle sur le jeu complet, adapter le prompt, repasser par la barrière et le canari ; demander toujours un nom exact ; mettre une alerte sur le nom renvoyé ; noter la date de retrait de l'ancien. (0,75)

# Conception

**17.** Trois points, un par question. Attendus :

1. Version : prompt, modèle exact, réglages, **fiches de la semaine**, gardes, jeu. Journal : question, date, passages, version, nom du modèle, réponse. Un an au moins pour les deux, puisque l'on peut contester pendant un an. Les questions contiennent des données personnelles : accès limité, puis effacement. Une version ne s'efface qu'après la dernière trace qui la cite.
2. Par exemple : relecture par l'agent responsable ; nouvel index, comparé au précédent (aucun document disparu) ; version scellée ; évaluation, avec les démarches sensibles en cas critiques ; canari court ; promotion. Accepter un raccourci documenté pour une erreur grave, à condition qu'il reste une évaluation des cas critiques.
3. Par exemple : réponses sans source, au double de l'habitude, l'équipe technique ; nom de modèle inattendu, au premier cas, l'équipe technique ; « je n'ai pas trouvé » sur une démarche, au double de l'habitude, l'agent responsable de la fiche. Les trois doivent être **mesurables**, et mener à quelqu'un.
