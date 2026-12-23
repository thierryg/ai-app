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
| 1 | A | B sert à choisir des champs. C n'est pas utilisable directement depuis un navigateur. D multiplie les requêtes. |
| 2 | C | Le besoin est exprimé par le domaine. Les autres éléments s'y conforment. |
| 3 | C | Une clé refusée le sera encore. Les trois autres situations sont passagères. |
| 4 | D | L'attente augmente un peu la latence, et n'a aucun lien avec le chiffrement ou les jetons. |
| 5 | B | 40 × 0,5 = 20, loi de Little. |
| 6 | C | A et D cassent les clients qui lisent le champ. B casse ceux qui ne l'envoient pas. |
| 7 | C | Elle est encodée, pas chiffrée. Seule la signature protège, et contre la modification seulement. |
| 8 | A | C termine le flux entier, pas un événement. B et D n'existent pas dans ce format. |
| 9 | B | A donnerait des refus, pas une lenteur. C et D n'expliquent pas le lien entre les deux services. |
| 10 | D | Les reprises se multiplient : 3 × 3 × 3. L'addition est l'erreur courante. |

# Questions ouvertes

**11.** La demande a pu se perdre à l'aller, ou la réponse au retour (1 point). Le client joint une clé d'idempotence et réessaie avec la même ; le serveur renvoie la première réponse sans recommencer (1 point).

**12.** Fermé vers ouvert après un nombre d'échecs ; ouvert vers à l'essai après le repos ; à l'essai vers fermé en cas de succès, vers ouvert en cas d'échec. Trois états : 1 point. Quatre transitions : 1 point.

**13.** Les délais s'ajoutent : le total peut atteindre 30 secondes, alors que l'appelant est parti (0,5 point). On transmet un budget commun, et chaque appel reçoit le temps restant (0,5 point).

**14.** 0,5 point par avantage : tests en quelques millisecondes sans réseau, changement de base ou de fournisseur sans toucher aux règles, même règle derrière plusieurs entrées.

# Exercice de code

```python
import random

def attente(essai, base, maximum, minimum=0):
    plein = min(base * 2 ** (essai - 1), maximum)
    return max(minimum, plein * random.uniform(0.5, 1))
```

| Critère | Points |
|--------------|------|
| Doublement correct dès le premier essai | 1 |
| Plafond appliqué | 1 |
| Tirage entre la moitié et la totalité | 1 |
| Choix entre `minimum` et `maximum`, justifié | 1 |

Ici, `minimum` l'emporte : le serveur sait mieux que nous quand il sera prêt. Accepter aussi l'abandon immédiat si `minimum` dépasse le budget de temps, à condition de le justifier.

# Diagnostic

**16.** Les clients réessaient ensemble, avec une attente exponentielle sans hasard : les écarts valent 1, 2, 4, puis 8 secondes (1 point). Il faut disperser l'attente et limiter le nombre d'essais ; un disjoncteur est aussi recevable (1 point). La courbe doit montrer un pic, puis une décroissance étalée, sans pics réguliers (1 point).

# Conception

**17.** Réponse attendue, 1 point par ligne :

- `POST` renvoie 202 avec `Location: /v1/resumes/{id}`, puis `GET` donne l'état et le résultat ;
- un en-tête `Idempotency-Key` évite un second calcul quand la page est rechargée ;
- passer de 200 à 202 change le comportement attendu par les clients : c'est **incompatible**. Il faut `/v2`, ou un nouveau chemin, ou une option que le client demande explicitement.
