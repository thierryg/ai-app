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
| 1 | B | L'horaire passe voir, il n'est pas prévenu. |
| 2 | C | Une transformation change la donnée, pas le chemin. |
| 3 | A | Deux passages : à l'automne. Le comportement réel dépend de l'outil. |
| 4 | D | Le nœud travaille une fois par élément de la liste. |
| 5 | C | `catch` ne voit que les erreurs signalées par le nœud. Un 503 est une réponse. |
| 6 | B | L'échec est dans le corps. |
| 7 | A | L'élément garde son entrée et reçoit un champ `error`, que personne ne lit. |
| 8 | D | Les autres changent d'un envoi à l'autre. |
| 9 | B | Les autres donneront la même réponse au prochain essai. |
| 10 | C | Aucun export ne s'ouvre dans une autre plateforme. |

# Questions ouvertes

**11.** Déclencheur horaire, transformation, boucle, attente, erreur ou corbeille (0,3 chacun).

**12.** n8n : le nœud reçoit la liste ; par défaut, l'erreur du troisième élément arrête l'exécution, et aucune des quatre autres ne poursuit (0,75). Node-RED : cinq messages indépendants, quatre arrivent au bout, le troisième s'arrête et peut déclencher `catch` (0,75).

**13.** Trois étages réessaient chacun trois fois : 3 × 3 × 3 (0,75). Un seul étage garde ses essais, avec une pause qui grandit. Les autres transmettent l'échec (0,75).

**14.** Trois parmi : export dans git, tests vus de l'extérieur, contrat écrit, règles du métier en code hors de la plateforme, liste des flux et des propriétaires, secrets rangés ailleurs (0,4 chacun). Le premier jour : fermer l'éditeur au réseau et sauvegarder la base avec sa clé, ou geler toute création de nouveau flux (0,3).

# Exercice de code

**15.** Une solution :

```python
def livrer(document, appeler, jeter, dormir):
    raison = ""
    for essai in range(3):
        try:
            code = appeler(document, document["id"])
        except TimeoutError:
            raison = "délai dépassé"
        else:
            if code in (200, 201):
                return "classé"
            raison = f"code {code}"
            if code != 429 and code < 500:
                break
        if essai < 2:
            dormir(2 ** essai)
    jeter(document, raison)
    return "en erreur"
```

| Critère | Points |
|-----------------|--|
| Trois essais au plus, pauses de 1 puis 2 secondes, aucune après le dernier | 1 |
| Seules les pannes passagères sont réessayées, délai compris | 1 |
| Clé tirée du document, identique à chaque essai | 1 |
| `jeter` avec la raison ; son exception n'est **pas** attrapée | 1 |

Un `try` qui entoure toute la fonction, avec un `except Exception`, perd le dernier point : il cache la panne de la corbeille.

# Diagnostic

**16.**

1. **Nulle part** : ni dossier, ni corbeille (0,5). La corbeille a échoué trois fois, mais son nœud « continue » : pour la plateforme, tout s'est bien passé (0,5).
2. « Vérifier » ne regarde pas le champ `error` : un délai dépassé est pris pour un document incompris (0,5). L'échec de la corbeille n'arrête rien et l'expéditeur reçoit 200 (0,5).
3. Le document complet est dans l'historique, à l'entrée d'« Extraire » : on renvoie `f-23` par le webhook, ou l'on relance cette exécution depuis ce nœud (0,5). Sans danger, car la création du dossier porte la clé `f-23` : s'il existait déjà, il ne serait pas créé deux fois (0,5).

# Conception

**17.** Exemple de réponse complète.

1. **Hybride** (0,25). Facilité : les secrétaires modifient elles-mêmes les catégories ; preuve : leur faire changer une règle, chronomètre en main. Erreurs : aucun courriel ne doit disparaître ; preuve : le test de la corbeille en panne. Maintenance : un jour de développeur par semaine ; preuve : le temps d'une mise à jour, mesuré. (0,25 par critère justifié avec sa preuve, soit 0,75.)
2. Non compris : dans une file lue par une personne, avec le courriel d'origine (0,5). Urgence : ne jamais dépendre du seul modèle. Des mots-clés simples s'ajoutent, tout doute va à une personne, et l'on mesure les urgences manquées sur un jeu de vrais courriels anonymisés (0,5).
3. Deux parmi : éditeur inaccessible depuis Internet, avec connexion ; hébergement et modèle autorisés pour des données de santé ; historique des exécutions effacé après un délai court ; secrets hors de l'export ; mises à jour suivies (0,5 chacune).

Une réponse « tout en No-Code » est acceptée si elle traite l'erreur, la corbeille et les tests.
