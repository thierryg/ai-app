# Barème

| Partie | Points |
|------------|------|
| QCM | 6 |
| Questions ouvertes | 4 |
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

# Questions ouvertes

**7.** La demande a pu se perdre à l'aller, ou la réponse au retour (1 point). Le client joint une clé d'idempotence et réessaie avec la même ; le serveur renvoie la première réponse sans recommencer (1 point).

**8.** Fermé vers ouvert après un nombre d'échecs ; ouvert vers à l'essai après le repos ; à l'essai vers fermé en cas de succès, vers ouvert en cas d'échec. Trois états : 1 point. Quatre transitions : 1 point.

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

**10.** Les clients réessaient ensemble, avec une attente exponentielle sans hasard : les écarts valent 1, 2, 4, puis 8 secondes (1 point). Il faut disperser l'attente et limiter le nombre d'essais ; un disjoncteur est aussi recevable (1 point). La courbe doit montrer un pic, puis une décroissance étalée, sans pics réguliers (1 point).

# Conception

**11.** Réponse attendue, 1 point par ligne :

- `POST` renvoie 202 avec `Location: /v1/resumes/{id}`, puis `GET` donne l'état et le résultat ;
- un en-tête `Idempotency-Key` évite un second calcul quand la page est rechargée ;
- passer de 200 à 202 change le comportement attendu par les clients : c'est **incompatible**. Il faut `/v2`, ou un nouveau chemin, ou une option que le client demande explicitement.
