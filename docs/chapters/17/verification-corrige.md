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
| 1 | C | Dans un débat, les avis coexistent. Ici, un seul agent parle à la fois. |
| 2 | A | L'essaim n'a personne pour conclure. Le débat répète la même question. |
| 3 | D | Le juge appartient au débat, le chef au superviseur. |
| 4 | B | A2A sert à confier une mission que l'on suit. |
| 5 | C | L'intérieur de l'agent ne regarde pas ses clients. |
| 6 | A | Un nouveau numéro peut créer une seconde tâche. |
| 7 | D | Un état final ne change plus. |
| 8 | B | Un jeton périmé ou un agent lent ne donnerait pas COMPLETED. |
| 9 | C | Le rédacteur ne peut pas respecter ce qu'on ne lui dit pas. |
| 10 | A | Une chaîne multiplie les occasions d'erreur, sans gain de temps. |

# Questions ouvertes

**11.** 0,5 point par organisation complète. Superviseur : parts indépendantes, résumé qui perd un fait. Relais : un interlocuteur à la fois, renvois sans fin. Débat : décision difficile à vérifier, accord sur une erreur. Tableau noir : dossier complété peu à peu, écritures qui s'écrasent. Essaim : exploration, arrêt mal défini.

**12.** A2A entre le superviseur et l'agent du fournisseur (0,25). MCP, ou une méthode interne, entre cet agent et son stock (0,25). Deux différences, 0,5 chacune : résultat immédiat ou tâche suivie ; arguments précis ou but ; l'agent peut refuser et questionner ; l'intérieur reste caché.

**13.** Il annule la tâche avec `CancelTask` (0,5), rend une réponse qui dit ce qui manque (0,5). S'il part, l'agent continue à calculer et à coûter, et son résultat n'intéresse plus personne (0,5).

**14.** Les causes sont justes, mais le rapport ne transmet pas l'heure : le superviseur choisit sans la connaître (0,75). On compare, maillon par maillon, l'entrée et la sortie. Le fautif est le premier qui a reçu l'heure et ne l'a pas rendue (0,75).

# Exercice de code

**15.** Une solution :

```python
FINIS = {"COMPLETED", "FAILED", "CANCELED", "REJECTED", "INPUT_REQUIRED", "AUTH_REQUIRED"}


def suivre(appeler, message, delai, horloge, dormir):
    fin = horloge() + delai
    params = {"message": message, "configuration": {"returnImmediately": True}}
    try:
        tache = appeler("SendMessage", params)["task"]
    except ConnectionError:
        tache = appeler("SendMessage", params)["task"]
    while (etat := tache["status"]["state"].removeprefix("TASK_STATE_")) not in FINIS:
        if horloge() >= fin:
            appeler("CancelTask", {"id": tache["id"]})
            return None, "délai dépassé"
        dormir(0.2)
        tache = appeler("GetTask", {"id": tache["id"]})
    return (tache.get("artifacts", []), None) if etat == "COMPLETED" else (None, etat)
```

| Critère | Points |
|-----------------|--|
| Même message au second essai, et un seul | 1 |
| Tous les états finaux, et les deux attentes | 1 |
| Annulation après le délai | 1 |
| Artefacts et raison bien séparés | 1 |

# Diagnostic

**16.**

1. Le lecteur et le valideur se renvoient la même demande (0,5). Chacun déclare sa tâche réussie dès qu'il a transmis (0,5).
2. Chaque agent écrit un trajet **neuf**, avec son seul nom, au lieu d'ajouter son nom au trajet reçu. La liste ne contient jamais plus d'un agent : personne ne s'y reconnaît (1).
3. Deux corrections, 0,25 chacune : ajouter son nom au trajet reçu et refuser quand le suivant y figure ; donner à la tâche l'état de celle que l'on a confiée ; interdire au valideur de déléguer. Une alerte (0,5) : nombre de tâches par `contextId`, ou jetons par enquête.

# Conception

**17.** Une réponse attendue :

1. Les dix règles se vérifient indépendamment, donc en parallèle. La lecture vient avant, la rédaction après : une seule fois chacune. Beaucoup de règles sont peut-être de simples programmes, sans modèle.
2. Un superviseur, des vérificateurs, et l'organisme extérieur joint par **A2A**, avec un délai et une issue « sans réponse ». Dossier et règlement par **MCP**, en lecture seule. Une **personne** signe l'avis. Les données du demandeur ne partent chez l'organisme que si elles lui sont nécessaires.
3. Les mêmes dossiers, jugés par des agents municipaux, pour l'agent seul et pour l'équipe : taux de dossiers justes, règles oubliées, jetons, durée. Un critère écrit avant, par exemple : « au moins 85 % de dossiers justes, et pas plus de trois fois le coût ». Accepter tout critère chiffré qui réunit qualité et coût.
