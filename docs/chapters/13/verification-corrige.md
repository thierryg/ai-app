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
| 1 | C | Si le modèle choisit l'ordre (A), c'est un agent. |
| 2 | B | ReAct décide à chaque pas. Le routeur choisit une branche, pas une liste. |
| 3 | C | B est le raisonnement. Une erreur d'outil est une observation utile. |
| 4 | B | Le modèle n'a pas de mémoire : on lui renvoie tout, à chaque tour. |
| 5 | D | Partout ailleurs, le modèle peut l'ignorer. |
| 6 | A | C redonne la parole à celui qui se trompe. D recommence des actions déjà faites. |
| 7 | C | Une boucle, c'est le même appel **et** le même résultat. |
| 8 | B | A ne voit rien : les arguments diffèrent. D n'arrive jamais, faute de fin. |
| 9 | D | Un agent ajouterait du coût et de l'incertitude, sans rien apporter. |
| 10 | A | Sans fait extérieur, le modèle refait souvent la même erreur, ou abîme une bonne réponse. |

# Questions ouvertes

**11.** 0,5 point par couple, quatre parmi : tours (mission interminable) ; jetons ou argent (contexte qui grossit) ; durée (outil lent) ; répétition (entêtement) ; erreurs de suite (outil en panne, arguments mal compris) ; refus répétés de la fin (succès annoncé sans preuve).

**12.** 0,95 puissance 10, soit environ 60 % (0,75 point). Une vérification détecte l'échec là où il se produit, et permet un second essai avant de continuer (0,5 point). Avec un second essai, chaque étape passe à 99,75 %, et les dix à environ 98 % (0,25 point).

**13.** « Commande de démarrage envoyée » : le service peut s'arrêter une seconde plus tard (0,5 point). Règle : après toute action, une lecture de l'état, faite après elle, doit confirmer l'effet (0,5 point).

**14.** Le modèle, ou le monde, varie : une réussite isolée peut être de la chance (0,75 point). Un agent qui réussit 8 fois sur 10 ne réussit huit fois de suite que dans 17 % des cas : c'est cette régularité que ressent l'utilisateur (0,75 point).

# Exercice de code

**15.** Une solution :

```python
import json

def surveiller(appels, tours_max, repetitions):
    vus, tour = {}, 0
    for outil, arguments, resultat in appels:
        if tour == tours_max:
            return "budget", tours_max
        tour += 1
        cle = json.dumps([outil, arguments, resultat], sort_keys=True)
        vus[cle] = vus.get(cle, 0) + 1
        if vus[cle] == repetitions:
            return "boucle", tour
    return "fini", tour
```

| Critère | Points |
|--------------|---|
| Clé qui contient l'outil, les arguments et le résultat | 1,25 |
| Dictionnaire rendu comparable, ordre des clés neutralisé | 0,75 |
| Budget contrôlé avant le tour, pas après | 1 |
| Boucle signalée au bon tour | 0,5 |
| Cas « fini », y compris une suite vide | 0,5 |

# Diagnostic

**16.** 1 point par défaut, preuve et correction comprises, 1 point pour l'appel attendu.

- **Il tourne en rond.** Les tours 3 et 5 donnent la même erreur que le tour 1 : trois appels identiques, trois résultats identiques. Le programme doit arrêter la mission au tour 5, avec la raison « boucle ».
- **Il annonce un succès sans preuve.** Au tour 6, la dernière tentative sur la boutique a échoué, et aucun `lire_etat` n'a eu lieu. Le programme doit refuser cette fin.
- **Appel attendu au tour 3** : `lire_etat(api)`, puisque « commande envoyée » n'est pas une preuve. Il aurait montré que l'api est toujours en panne. Venait ensuite `lire_journal(api)`. On accepte `lire_journal(api)` directement.

# Conception

**17.** 0,6 point par élément.

- **Workflow** : réception, tri, accusé de réception, demande d'acte. Les étapes sont connues.
- **Modèle** : un routeur, avec une sortie limitée à quelques catégories et « autre ». Il extrait aussi l'adresse et le sujet, et peut proposer un brouillon.
- **Humain** : les plaintes, tout ce que le routeur classe avec un doute, et tout envoi qui engage la ville.
- **Limites dans le code** : aucun envoi automatique hors accusé de réception, droits d'écriture minimaux, budget par courriel, journal complet, courriel traité comme une donnée et jamais comme un ordre.
- **Mesure** : la part de demandes que le workflow ne sait pas traiter, leur coût pour les agents publics, et le taux de réussite d'un prototype sur ces seules demandes. Sans ce chiffre, pas d'agent.

Une réponse qui propose un agent unique, avec une bonne liste de limites, reçoit 1,5 point au plus : le besoin n'est pas démontré.
