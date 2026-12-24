# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé. Un texte cité avec un mauvais numéro d'article mais une bonne idée garde la moitié des points.

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | C | le règlement sur l'IA a ses propres délais, pour d'autres incidents ; B et D ne sont pas des lois |
| 2 | A | il parle de l'organisation, ni des erreurs du modèle, ni de la loi, ni du lieu |
| 3 | D | le même modèle peut servir à tout |
| 4 | B | l'humain est une obligation du haut risque, pas une sortie ; évaluer une personne annule l'exception |
| 5 | C | l'accord des salariés ne lève pas l'interdiction, et elle est déjà en vigueur |
| 6 | A | la taille, le métier et la longueur n'y sont pour rien |
| 7 | D | les trois autres ne disent rien de l'état d'aujourd'hui |
| 8 | B | la sauvegarde a ramené la personne ; ce n'est pas à elle d'y penser |
| 9 | C | zéro désaccord est une alarme ; un second tampon n'aide pas |
| 10 | A | la gravité se juge du côté de la personne touchée |

# Questions ouvertes

**11.** Deux raisons parmi : le RGPD s'applique déjà, dont l'article 22 sur les décisions automatisées ; les preuves et les journaux se constituent sur des mois ; un système mal conçu coûte cher à reprendre ; des personnes sont touchées dès maintenant. (0,75 chacune)

**12.** Le fournisseur développe et met en service sous son nom ; le déployeur utilise, sous sa responsabilité. (0,75) Il devient fournisseur en mettant son nom sur un système à haut risque, en le modifiant de façon substantielle, ou en changeant son but. Exemple : un assistant de documentation utilisé pour noter des salariés. (0,75)

**13.** Deux questions parmi : 95 % **pour qui**, le taux est-il le même dans chaque groupe ? Que coûte une erreur, et à qui ? Sur quelles données la mesure a-t-elle été faite, et combien ? Que ferait une règle très simple ? (0,75 chacune)

**14.** Le comportement vient de la consigne, des outils, de la politique. Si l'un change sans que le dossier change, une signature sur le seul dossier resterait valable, et serait fausse. (0,75) Avec trop de fichiers, elle tombe tous les jours : la personne signe sans lire, et devient un tampon. (0,75)

# Exercice de code

```python
import statistics
from collections import defaultdict


def examiner(decisions):
    if not decisions:
        return {"alertes": ["aucune donnée"], "petits": []}
    alertes = []
    suivi = all(d["humain"] == d["machine"] for d in decisions)
    if statistics.median(d["secondes"] for d in decisions) < 20 or (len(decisions) >= 30 and suivi):
        alertes.append("tampon")
    groupes = defaultdict(list)
    for d in decisions:
        groupes[d["groupe"]].append(d["humain"] == "refuser")
    taux = [sum(refus) / len(refus) for refus in groupes.values() if len(refus) >= 10]
    if taux and max(taux) - min(taux) > 0.2:
        alertes.append("écart")
    return {"alertes": alertes, "petits": sorted(g for g, refus in groupes.items() if len(refus) < 10)}
```

- Liste vide signalée : 0,5 point.
- La médiane, et non la moyenne, qu'un seul dossier très long fausserait : 0,5 point.
- Le « ou », avec le seuil de 30 : 1 point. Avec cinq décisions, toujours suivre ne prouve rien.
- L'écart calculé sur la décision **finale**, celle de l'humain : 1 point. C'est elle que la personne subit.
- Petits groupes écartés du calcul **et** signalés : 1 point. Les taire serait la faute du chapitre.

# Diagnostic

1. (0,5 point par écart, quatre attendus)
   - **Classe** : noter la solvabilité d'un particulier est à l'annexe III, point 5(b). C'est aussi un profilage : l'exception de l'article 6(3) est impossible. Le conseiller n'y change rien.
   - **Rôle** : vendu sous son nom, la banque est **fournisseur**.
   - **Conservation** illimitée : contraire à la limitation de la conservation, RGPD, article 5. Améliorer le modèle est de plus une autre finalité.
   - **Responsable** : un comité n'est personne.
   - **Mesure** globale : aucun résultat par groupe.
   - **Revue** dépassée depuis neuf mois.
2. (1 point) Le classement est l'erreur la plus grave, car tout le reste en découle. Mais le geste de la semaine regarde les **personnes** : mesurer les refus par groupe, et vérifier que le conseiller contrôle vraiment, avec les durées et les désaccords. Accepter toute réponse qui protège d'abord les clients, et qui donne un geste précis.

« Réécrire le registre » comme premier geste ne rapporte rien : le papier serait propre, et les clients toujours mal traités.

# Conception

Un exemple. Toute organisation cohérente et **légère** convient.

| Élément | Proposition |
|----|----------|
| Système 1 | répondre aux questions pratiques : transparence, article 50 |
| Système 2, proposé par l'élu | évaluer le droit à une aide : annexe III, point 5(a), haut risque. **Refusé** |
| Rôles | une cheffe de service responsable ; une personne chargée de la protection des données ; un agent d'accueil qui relit vingt réponses par semaine |
| Risque 1 | une réponse fausse fait perdre un droit. Contrôle : citer la page officielle, renvoyer à l'accueil. Preuve : quarante questions rejouées à chaque changement |
| Risque 2 | une personne raconte sa situation familiale. Contrôle : oubli à 30 jours, avertissement avant la première question. Preuve : test de l'oubli |
| Revues | chaque trimestre, et à tout changement de modèle ou de consigne |

**À l'élu** : « L'assistant peut expliquer les conditions, et donner le formulaire. Dire à une personne qu'elle n'y a pas droit, c'est la décourager de demander. Une erreur priverait une famille de son aide. Un agent le fera. »

- Deux systèmes distingués, avec leur classe : 1 point.
- Rôles et revues réalistes pour une petite mairie : 0,75 point. Un comité de douze personnes n'est pas proportionné.
- Deux risques avec une preuve qui se vérifie : 0,75 point.
- Une réponse à l'élu qui propose autre chose, au lieu de seulement refuser : 0,5 point.
