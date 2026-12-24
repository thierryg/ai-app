# Interprétation de l'énoncé

Le moteur doit être **exact** avant d'être rapide. La recherche exacte est la règle graduée : sans elle, on ne peut rien dire d'un index approché. Les égalités et l'ordre des erreurs font partie du contrat, car sept programmes doivent répondre pareil.

# Démarche

1. Lire les vecteurs, et vérifier un seul score à la main.
2. La recherche exacte, avec filtre et égalités.
3. Le découpage en mots, testé avec « Œuvre » et « clé » écrit de deux façons.
4. BM25, puis la fusion, qui réutilise les deux.
5. Qdrant en dernier : les résultats attendus sont déjà connus.

# Architectures possibles

La question à trancher : où faire la fusion ?

| Approche | Avantage | Inconvénient |
|---------|---------|---------|
| Tout en mémoire | simple, exact, aucun service | tout relire au démarrage |
| Tout dans la base | un seul aller-retour, filtre commun | dépend des réglages de la base |
| Deux moteurs, fusion dans l'application | chacun fait ce qu'il sait faire | deux index à garder d'accord |

# Architecture retenue

En mémoire pour l'atelier, afin de comprendre. Qdrant reçoit les mêmes vecteurs, et sa réponse est comparée à la nôtre. Le workflow du cours choisit la deuxième approche.

# Implémentation

## Normaliser au chargement

```{include="examples/11/solution/python3/recherche.py" lignes="32-36"}
```

Une longueur nulle ou infinie est refusée. Sans ce test, un vecteur de zéros donnerait des scores « NaN », qui se trient n'importe comment.

## Ne lire que les bons fragments

```{include="examples/11/solution/python3/recherche.py" lignes="68-76"}
```

On ne parcourt que les fragments qui contiennent un mot de la question. C'est tout l'intérêt de l'index inversé.

## Fusionner

```{include="examples/11/solution/python3/recherche.py" lignes="78-83"}
```

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|---------------|
| Rendre le produit scalaire | `cosinus_et_non_produit` |
| Filtrer après avoir gardé `k` | `filtre_avant_classement` |
| Oublier l'accent écrit à part | `accents_casse_et_ligature` |
| Compter deux fois un mot répété | `mot_repete_compte_une_fois` |
| Compter les rangs à partir de 0 | `fusion_des_rangs` |
| Rendre `null` au lieu d'une liste vide | `rien_ne_correspond` |
| S'arrêter à la première ligne invalide | `erreurs_sans_arret` |
| Numéroter les points au hasard | `indexer_puis_chercher` |

# Différences entre langages

**Python : lent, mais assez rapide ici.** `math.sumprod` calcule un produit scalaire en C. Pour des millions de vecteurs, passez à NumPy ou à FAISS.

**Node.js : attention à l'ordre des octets.** `Float32Array` prend celui de la machine. `readFloatLE` le fixe.

**Go : la table qui change d'ordre.** Parcourir une `map` donne volontairement un ordre différent à chaque fois. Sans second critère de tri, le test échoue de temps en temps. Et une liste vide déclarée par `var` devient `null` en JSON.

**Rust : les flottants ne se trient pas.** `sort` les refuse, à cause de « NaN ». `total_cmp` définit un ordre complet.

**Java : gros-boutiste par défaut.** Il faut le dire à `ByteBuffer` :

```{include="examples/11/solution/java/Recherche.java" lignes="71-72"}
```

**C : un tableau trié sert d'index.** Pas de table de hachage dans la bibliothèque standard. On trie les couples (mot, fragment), puis on cherche par dichotomie :

```{include="examples/11/solution/c/recherche.c" lignes="307-317"}
```

**C++ : un objet déjà détruit.** Notre première version écrivait `for (… : requete.value("filtre", json::object()).items())`. L'objet rendu par `value` disparaît avant le premier tour. Le programme semblait fonctionner ; AddressSanitizer l'a arrêté. Donner un nom à l'objet suffit :

```{include="examples/11/solution/cpp23/recherche.cpp" lignes="201-202"}
```

La norme C++23 corrige ce piège, mais le compilateur de notre image ne le fait pas encore.

# Tests et résultats

Les 16 tests communs passent dans les sept langages. `mesures/croiser.py` a ensuite posé les 60 questions, dans les quatre modes, aux sept programmes : les 240 réponses sont identiques. Avec un vrai Qdrant 1.21.0, les cinq premiers sont ceux de la recherche exacte, 60 fois sur 60.

Ce dernier résultat est normal : à 108 fragments, Qdrant compare tout. Il ne dit rien du rappel sur un grand index.

# Améliorations possibles

- Garder les vecteurs dans un seul tableau contigu, et utiliser les instructions SIMD.
- Retirer les terminaisons, pour que « serveurs » trouve « serveur ».
- Envoyer aussi les vecteurs creux à Qdrant, comme dans le workflow.
- Rendre un indice de confiance, pour savoir dire « rien trouvé ».
