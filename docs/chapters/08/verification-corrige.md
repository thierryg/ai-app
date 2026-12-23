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
| 1 | B | A, C et D ne sont jamais envoyés, sauf si votre programme les écrit dans le contexte. |
| 2 | D | A : rien n'est vérifié. B et C ne correspondent à aucun format vu. |
| 3 | A | Le modèle n'a produit que du texte. B, C et D supposent une exécution. |
| 4 | C | A et B : une valeur coupée peut rester valable. D répare au hasard. |
| 5 | B | A : tout modèle peut l'écrire. C : le JSON est correct. D : une lecture peut révéler un secret. |
| 6 | D | A cherche des appels identiques. B : les arguments sont conformes. C : chaque appel est rapide. |
| 7 | A | B retire un outil utile. C ajoute du hasard. D augmente la confusion. |
| 8 | C | A est long, inutile et révèle le code. B et D n'apprennent rien. |
| 9 | B | A et D donnent tous les droits de l'interpréteur ou de la base. C reste ouvert. |
| 10 | D | A est faux, l'écriture coûte. B et C n'ont pas de rapport. |

# Questions ouvertes

**11.** Éléments, 1 point : nom, description avec usage et limite, paramètres typés et bornés, champs obligatoires, refus des champs inconnus. Contrat, 1 point : nom avec un verbe, `chemin` de type `string` avec un exemple comme `/var`, `required`, `additionalProperties: false`, et une phrase « Ne dit pas quels fichiers prennent la place ». Retirer 0,5 point sans limite d'usage.

**12.** La première création a réussi, mais la réponse s'est perdue. Le programme a recommencé (1 point). Correction : une clé d'idempotence, enregistrée avec le ticket ; une clé déjà vue rend le ticket existant (0,5 point). Le *programme* la fabrique, à partir de la conversation et de l'appel : le modèle en écrirait une nouvelle à chaque essai (0,5 point).

**13.** Une consigne influence le modèle, elle ne l'empêche de rien. Un texte lu par l'agent peut la contredire. Il faut retirer l'outil ou le droit. 1 point pour l'idée de barrière *hors* du modèle.

**14.** Une boucle, car la situation n'a pas changé. Une conclusion inventée, par exemple « il n'y en a pas ». 0,5 point chacune.

# Exercice de code

**15.** Une solution :

```python
import json

def lire_arguments(texte):
    recus = json.loads(texte)          # JSONDecodeError est une ValueError.
    if not isinstance(recus, dict) or set(recus) != {"fichier", "lignes"}:
        raise ValueError("fichier et lignes attendus, et eux seuls")
    if not isinstance(recus["fichier"], str) or recus["fichier"] not in JOURNAUX:
        raise ValueError("journal inconnu")
    if type(recus["lignes"]) is not int or not 1 <= recus["lignes"] <= 200:
        raise ValueError("lignes : entier de 1 à 200")
    return recus
```

| Critère | Points |
|--------------|------|
| JSON illisible, ou qui n'est pas un objet | 1 |
| Champs manquants et inconnus refusés | 1 |
| Appartenance à la liste fermée | 1 |
| Entier strict et borné, `true` refusé | 1 |

Sans la vérification du type de `fichier`, une liste provoque une `TypeError` : retirer 0,25 point.

# Diagnostic

**16.** Un point par défaut, avec sa correction :

- **Mauvais outil** : les descriptions « Cherche. » et « Paiement. » ne disent pas quand les utiliser. Récrire les trois, avec leurs limites, puis mesurer.
- **Erreur sans conseil** : « invalide » ne dit pas ce qui est attendu. Le modèle a insisté. Donner le format et l'outil adapté.
- **Conclusion inventée** : une liste vide est devenue « a échoué ». Rendre « aucune commande 881, l'état du paiement reste inconnu », et exiger l'affichage des faits.

# Conception

**17.** Exemple de réponse, 2 points pour la matrice :

| Outil | Droit | Annulable | Risque | Contrôle |
|----------|---------|------|---------|-----------|
| `lire_facture` | lecture, factures de la personne | oui | donnée privée | journal |
| `preparer_virement` | écriture d'un brouillon | oui | faible | clé d'idempotence |
| `valider_virement` | écriture bancaire | non | élevé | accord d'une personne, plafond |
| `envoyer_relance` | un courriel, destinataire connu | non | image, erreur | accord, modèle de texte fixé |

Outil refusé, 1 point : par exemple `requete_sql(texte)`, `modifier_rib`, ou un virement direct sans brouillon. La justification compte : dégât étendu ou impossible à annuler.
