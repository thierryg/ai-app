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
| 1 | B | Une bibliothèque attend votre appel. Un framework vous appelle. |
| 2 | C | Le nœud suivant est l'affaire des arêtes. Rendre tout l'état est permis, pas demandé. |
| 3 | A | Le type vérifie la forme. Le validateur vérifie un fait. |
| 4 | D | Un modèle n'a pas de mémoire partagée. Aucune conversation n'a lieu. |
| 5 | B | La documentation peut être en retard ou incomplète. |
| 6 | A | Aucune erreur : c'est ce qui rend la panne difficile à voir. |
| 7 | C | L'état n'est enregistré qu'à la fin d'un nœud. |
| 8 | D | Le modèle ne voit jamais une exception de votre code. |
| 9 | B | Un décorateur du framework vous attache à lui. |
| 10 | A | Après les notes, on choisit les poids qui arrangent. |

# Questions ouvertes

**11.** 0,25 point par case juste. LangGraph : arêtes du graphe ; contrôle dans un nœud ; `recursion_limit` ou compteur dans l'état. Pydantic AI : `run_sync` ; `output_validator` ; `UsageLimits(request_limit)`. CrewAI : `kickoff` ; `guardrail` ; `max_iter` ou crochet avec `HookAborted`.

**12.** Après un refus, CrewAI relance la tâche avec un historique neuf : seuls restent le compte rendu et la raison du refus (0,5 point). L'agent ne sait plus qu'il a déjà réparé (0,5 point). Un paiement serait fait deux fois, sauf si l'outil reconnaît une demande déjà traitée grâce à une clé (0,5 point).

**13.** Faux (0,5 point). La validation garantit la forme : types, valeurs permises, bornes (0,5 point). Exemple : `issue="resolu"` est valide alors que le service est en panne. Il faut un contrôle qui s'appuie sur un fait extérieur (0,5 point).

**14.** 0,5 point par mesure, trois parmi : contenu de la première requête, réglages envoyés, nombre d'appels au modèle, outils réellement exécutés, état final du monde, jetons par mission, résultat des tests communs.

# Exercice de code

**15.** Une solution :

```python
def executer(noeuds, aretes, etat, depart, maximum):
    etat, nom, chemin = dict(etat), depart, []
    while nom != "fin":
        if len(chemin) == maximum:
            raise RuntimeError(f"plus de {maximum} nœuds")
        chemin.append(nom)
        for champ, valeur in noeuds[nom](etat).items():
            if isinstance(valeur, list):
                valeur = etat.get(champ, []) + valeur
            etat[champ] = valeur
        suite = aretes[nom]
        nom = suite(etat) if callable(suite) else suite
    return etat, chemin
```

| Critère | Points |
|------------|--|
| Enchaînement des nœuds et arrêt sur « fin » | 1 |
| Listes ajoutées, autres valeurs remplacées | 1 |
| Arête fixe ou fonction, calculée **après** le nœud | 0,75 |
| Limite de nœuds, avec exception | 0,75 |
| État reçu intact : ni `append`, ni `+=` sur ses listes | 0,5 |

# Diagnostic

**16.** 0,75 point par élément.

- **Cause** : la nouvelle version décrit les outils dans le champ `tools`. Le modèle, ou le serveur, répond encore par du texte. Ce texte est pris pour la réponse finale.
- **Preuves** : le champ « tools » apparaît, et les outils exécutés passent de 4 à 0. La réponse finale est une intention, pas un résultat.
- **Pas d'alerte** : aucune exception n'est levée. Pour le programme, un appel et une réponse, c'est un succès, plus rapide que d'habitude.
- **Alerte à poser** : missions terminées sans aucun outil exécuté, ou part des missions dont l'état réel dément le compte rendu. Et avant cela, les tests communs dans la branche de mise à jour.

La hausse des caractères ne prouve rien à elle seule : elle peut venir d'un texte plus long.

# Conception

**17.** 0,6 point par élément.

- **Critères et poids** : reprise après une longue attente (5), sortie stricte (4), entretien par deux personnes (3), par exemple.
- **Choix** : un graphe enregistré, comme LangGraph, pour l'attente ; ou une machine à états maison avec une table SQL, défendable pour un flux aussi régulier. Pydantic valide le dossier dans les deux cas.
- **Accord humain** : un nœud du graphe, avant le paiement, jamais une phrase de la consigne. Après deux jours, on **relit** le dossier avant de payer.
- **Double paiement** : une clé unique par remboursement, contrôlée par le service de paiement. Le nœud peut être rejoué sans dommage.
- **Réversible** : règles et outils dans un module sans framework, tests de comportement, version épinglée.

Une réponse qui choisit CrewAI « parce que gestionnaire et assureur sont des rôles » reçoit 1 point au plus : un rôle n'attend pas deux jours.
