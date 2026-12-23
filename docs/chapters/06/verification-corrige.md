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
| 1 | B | A : les poids ne changent pas pendant l'usage. C : HTTP n'a pas de mémoire. D : il découpe le texte, rien de plus. |
| 2 | C | A est `system`, B est `user`, D est `tool`. |
| 3 | B | A décrit une réparation après coup. C ne garantit aucune forme. D : le vocabulaire est fixé à l'entraînement. |
| 4 | C | A, B et D : le masque ignore le sens. Une valeur inventée peut être conforme. |
| 5 | B | A et C enregistrent des données fausses ou partielles. D ne rallonge pas la réponse. |
| 6 | D | A toucherait toujours les mêmes lettres. B et C n'altèrent pas des octets. |
| 7 | A | Une coupure peut ressembler à une fin normale. Seul le signal final prouve que tout est arrivé. |
| 8 | C | A remplacerait un texte déjà lu par un autre. B renonce sans raison. D n'a aucun rapport. |
| 9 | A | B peut revenir trop tôt. C insiste. D fait revenir tout le monde au même instant. |
| 10 | D | A lierait les règles à un fournisseur. B et C sont encore plus loin de la source. |

# Questions ouvertes

**11.** `peut` est interdit : aucune valeur ne commence par « "peut ». `n`, `non` et `oui` restent permis (1 point). Le total vaut e² + e¹ + e⁰ = 7,39 + 2,72 + 1 = 11,11. Le modèle choisit `non`, avec 7,39 / 11,11 = 67 % (1 point). Oublier que `n` est permis donne 73 % : retirer 0,5 point.

**12.** Le modèle inventera un numéro quand le message n'en contient pas, puisque le masque l'oblige à écrire un texte (1 point). Autoriser `null`, le montrer par un exemple, et vérifier que le numéro figure dans le message (1 point).

**13.** 12 + 900 + 100 = 1 012 jetons (0,5 point). En lisant seulement `input_tokens`, le tableau afficherait 12, soit environ 84 fois moins (0,5 point).

**14.** Tant que rien n'est parti, une panne du modèle peut encore devenir un vrai code 503 (0,5 point). Après le code 200, l'erreur ne peut plus voyager que dans le flux, et certains clients la manqueront (0,5 point).

# Exercice de code

```python
def lignes(paquets):
    completes, reste = [], b""
    for paquet in paquets:
        *finies, reste = (reste + paquet).split(b"\n")
        completes += [ligne.removesuffix(b"\r").decode() for ligne in finies]
    return completes
```

| Critère | Points |
|--------------|------|
| Le reste est gardé entre deux paquets | 1,5 |
| Le décodage porte sur des lignes complètes | 1,5 |
| `\r\n` accepté | 0,5 |
| Reste final abandonné | 0,5 |

Accepter un décodeur incrémental, comme `codecs.getincrementaldecoder`. Une solution avec `errors="ignore"` ou `errors="replace"` obtient 0 au deuxième critère : elle cache la panne.

# Diagnostic

**16.** La limite de jetons, 48, coupe les réponses les plus longues (1 point). Le programme répare ou lit partiellement le JSON sans regarder la raison de fin : `fin=longueur` figure bien dans le journal, mais personne ne la traite comme une erreur (1 point). Corrections, 0,5 point chacune :

- refuser toute réponse dont la fin n'est pas « complet », et augmenter la limite ;
- imposer la forme du numéro : validation par un motif, ou ancrage dans le message.

Retraiter les 60 messages fait aussi partie d'une bonne réponse. Vérifier d'abord que les messages d'origine ont été gardés.

# Conception

**17.** Réponse attendue, 1 point par ligne :

- **Code** : une interface définie par le domaine, un adaptateur par fournisseur, qui traduit requête, flux, raisons de fin, erreurs et consommation. Adresse, clé et modèle dans la configuration.
- **Tests** : les mêmes tests de contrat pour les deux adaptateurs, avec un serveur simulé. Un essai régulier contre les vrais services. Un jeu d'évaluation pour comparer la qualité des réponses.
- **Non portable** : les prompts réglés pour un modèle, la qualité, les limites des schémas, les quotas, le cache ou le prix. Un seul élément justifié suffit.
