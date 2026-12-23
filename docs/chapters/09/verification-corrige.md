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
| 1 | B | A est le rôle de TLS. C et D ne dépendent pas d'un nom. |
| 2 | A | B, C et D sont au cœur du chapitre. |
| 3 | C | 2 000 × 3 = 6 000 microdollars. Les autres se trompent de zéros. |
| 4 | D | A, B et C n'ont aucun effet sur le nombre de jetons lus. |
| 5 | B | A garde le même trou. C le déplace. D ne supprime pas la simultanéité. |
| 6 | A | B échouerait aussi. C punit un fournisseur sain. D facture un refus. |
| 7 | C | A mélangerait deux réponses. B ignore une dépense réelle. D : le code 200 est déjà parti. |
| 8 | D | A et B n'expliquent pas un coût *par requête*. C peut être la cause, mais se cherche ensuite. |
| 9 | A | B bloquerait tout le monde. C et D n'ont pas de rapport avec le repli. |
| 10 | C | A oublie le loyer. B laisse la machine vide. D fixe le seuil le plus haut. |

# Questions ouvertes

**11.** Applications à gauche, gateway au centre, fournisseurs à droite. 0,3 point par fonction bien placée. Les clés des fournisseurs doivent être *dans* la gateway. Le contrôle du budget est avant l'appel.

**12.** 1 000 × 2 + 5 000 × 0,10 + 300 × 10 = 2 000 + 500 + 3 000 = 5 500 microdollars, soit 0,0055 $ (1 point). Pour 10 000 requêtes : 55 $ (0,5 point). Sans cache : 12 000 + 3 000 = 15 000 microdollars, donc 150 $ (0,5 point).

**13.** Les bibliothèques clientes réessaient un 429, ce qui ajoute du trafic inutile. Et le message est trompeur : attendre une minute ne suffit pas, il faut une décision. 0,5 point chacune.

**14.** Par rapport à quoi ? La qualité a-t-elle été mesurée sur les mêmes cas ? Le coût du routeur, des vérifications et des nouveaux essais est-il compris ? Accepter aussi : quelle part de trafic facile, quelle durée. 0,5 point chacune.

# Exercice de code

**15.** Une solution :

```python
def essayer(cibles, appeler):
    for cible in cibles:
        try:
            code, texte = appeler(cible)
        except OSError:
            continue
        if code == 429 or code >= 500:
            continue
        return cible, code, texte
    raise RuntimeError("aucun fournisseur disponible")
```

| Critère | Points |
|--------------|------|
| Parcours dans l'ordre et premier succès rendu | 1 |
| Repli sur 429, 5xx et `OSError` | 1,5 |
| Autre 4xx rendu sans repli | 1 |
| Échec total signalé, liste vide comprise | 0,5 |

# Diagnostic

**16.** « chat » (0,5 point) : 9 100 × 7,6 contre 9 000 × 3,2 millièmes, soit environ 69 $ contre 29 $. Le compteur « écrits » passe de 200 à 640 ; cache et trafic sont stables (0,5 point). Cause possible : raisonnement activé, consigne de longueur retirée ou changement de modèle derrière l'alias (0,5 point). Vérification : comparer deux réponses et les réglages entre les deux semaines (0,5 point).

« résumé » : 1,9 tentative par requête (0,5 point). Le coût affiché ne change pas, alors que presque chaque requête est envoyée deux fois. Les essais perdus, par exemple après un délai, sont peut-être facturés sans apparaître dans ce journal (0,5 point).

# Conception

**17.** Distant : 5 000 × 2 + 500 × 10 = 15 000 microdollars, soit 0,015 $ par compte rendu et **900 $** par mois. Le seuil est donc de 60 000 comptes rendus : exactement le volume actuel (1,5 point).

Le prix ne tranche pas. Hypothèses à vérifier (1 point) : qualité du modèle local sur ces textes, débit réel de la machine, croissance du volume, part de cache possible, coût d'exploitation. Critère hors prix (0,5 point) : des données de santé imposent des garanties sur leur lieu de traitement et leur hébergement. Une recommandation dans un sens ou dans l'autre est acceptée si elle est cohérente.
