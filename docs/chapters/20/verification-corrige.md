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
| 1 | A | Rien à défaire, rien à faire valider : seulement des dépendances. |
| 2 | C | Les trois autres se lisent en code ou en tables. |
| 3 | B | Un DAG ne revient pas en arrière, et son nombre d'étapes est connu d'avance. |
| 4 | D | Refaire une étape notée agirait deux fois sur le monde. |
| 5 | A | Le journal ignore l'action. D'où la clé d'idempotence. |
| 6 | C | Les autres changent d'une exécution à l'autre. |
| 7 | B | Les autres pannes ne créent pas d'écart entre l'histoire et le code. |
| 8 | D | Après, une réponse perdue laisse une action que personne n'annule. |
| 9 | C | Les autres changent à chaque essai. |
| 10 | A | Rien à protéger : un moteur serait un coût sans gain. |

# Questions ouvertes

**11.** Colis : machine à états, peu d'états connus et des passages interdits (0,5). Pipeline : DAG, des dépendances et du parallélisme (0,5). Agent : code durable, nombre d'étapes inconnu et attente longue (0,5).

**12.** Il rejoue depuis le début. A : résultat relu, aucune action. B : relancé. C : exécuté pour la première fois (0,75). Avec une clé, chaque action a lieu une fois. Sans clé, B a lieu deux fois (0,75).

**13.** Nous n'avons reçu aucune référence de paiement : la clé est la seule chose que nous connaissons (0,75). Nous ne savons pas si l'action a eu lieu. L'annulation part donc toujours, et ne doit pas échouer quand il n'y a rien à annuler, sinon elle serait réessayée sans fin (0,75).

**14.** Hôtel : réessayer longtemps se défend, un essai ne coûte rien, mais avec un délai global, car une réservation n'a plus de sens après le départ (0,75). Modèle : non, chaque essai se paie. Trois ou quatre essais, erreurs définitives exclues, et une réponse illisible traitée comme un résultat, pas comme une panne (0,75).

# Exercice de code

**15.** Une solution :

```python
def saga(ident, etapes, faire, annuler):
    a_defaire = []
    try:
        for etape in etapes:
            a_defaire.append(etape)
            for essai in range(3):
                try:
                    faire(etape, f"{ident}-{etape}")
                    break
                except Passagere:
                    if essai == 2:
                        raise
    except (Passagere, Definitive):
        for etape in reversed(a_defaire):
            while True:
                try:
                    annuler(etape, f"{ident}-{etape}")
                    break
                except Passagere:
                    pass
        return "annulé"
    return "réservé"
```

| Critère | Points |
|-----------------|--|
| Compensation notée avant l'action, étape fautive comprise | 1,5 |
| Trois essais au plus sur `Passagere`, un seul sur `Definitive` | 1 |
| Ordre inverse, annulation réessayée sans limite | 1 |
| Même clé pour chaque essai et pour l'annulation | 0,5 |

Une version qui note l'annulation après l'action perd 1,5 point : elle laisse un paiement quand la réponse se perd. En production, on ajouterait une attente entre deux essais, et une alerte si l'annulation dure.

# Diagnostic

**16.**

1. Un nouveau voyage est écrit et relu par le même code : aucun écart. Les anciens ont noté la minuterie juste après le modèle, alors que le code demande maintenant une activité à cet endroit (0,5). Tant que `v-812` attendait, rien ne le rejouait sur un ouvrier neuf : le message de samedi a réveillé le workflow, donc le rejeu (0,5).
2. Non. L'histoire est intacte et le message `decider` y est noté (0,5). Ce matin : remettre l'ancienne version en service, ou livrer la rustine. Les 14 voyages repartent seuls. Il ne faut surtout pas les relancer sous un autre identifiant (0,5).
3. Correction (0,5) :

```python
if workflow.patched("verifier-budget"):
    await workflow.execute_activity(verifier_budget, total, **COURT)
```

Un test qui rejoue quelques histoires réelles, enregistrées avant la modification, aurait échoué avant la livraison (0,5).

# Conception

**17.** Exemple de réponse complète.

1. **Une bibliothèque durable adossée à PostgreSQL**, comme DBOS (0,5). Écartés : un serveur Temporal, que personne n'exploitera ; un ordonnanceur de DAG, prévu pour des traitements de données à heure fixe, pas pour 400 dossiers qui attendent chacun quatorze jours (0,25 chacun). Une table d'états avec une tâche quotidienne est une réponse acceptée, si l'idempotence de chaque étape est expliquée.
2. Lire la lettre, faire vérifier les cas douteux, attendre quatorze jours, clore, rembourser, écrire (0,5). Compensations : clôture, rouvrir le contrat ; remboursement, demander un reversement, ce qui est lent et incertain ; lettre, aucune. Le plus réversible d'abord, l'irréversible en dernier (0,5).
3. Un message arrive pendant l'attente. Le workflow se termine à l'état « abandonné », rien n'a été fait, rien n'est à défaire (0,5). Si le message arrive après la clôture, c'est une nouvelle demande, traitée par le métier : la fenêtre doit être écrite noir sur blanc (0,5).
