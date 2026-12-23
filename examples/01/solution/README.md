# Interprétation de l'énoncé

L'énoncé semble demander « un appel HTTP ». La vraie difficulté est ailleurs : **que fait le programme quand l'appel échoue ?** Un script qui appelle notre client doit distinguer une clé fausse, qu'il est inutile de réessayer, d'un serveur occupé, qu'il faut rappeler plus tard. D'où les codes de sortie séparés.

Un second point est discret : la réponse va sur la sortie standard, tout le reste sur la sortie d'erreur. On peut ainsi écrire `client "question" > reponse.txt` sans polluer le fichier.

# Démarche

1. Observer une vraie réponse avec `curl`.
2. Écrire les tests communs, qui décrivent le contrat sans dépendre d'un langage.
3. Écrire la version Python, la plus courte.
4. Ajouter les erreurs dans l'ordre où elles surviennent.
5. Porter dans les autres langages, en gardant la même structure.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Kit de développement officiel du fournisseur | très court | absent dans certains langages, cache le protocole |
| Client HTTP du langage | peu de dépendances, tout est visible | plus de code |
| Appel de `curl` depuis le programme | immédiat | erreurs difficiles à distinguer, risque d'injection de commande |

# Architecture retenue

Le client HTTP du langage, avec une fonction `demander` séparée du programme principal. `demander` ignore d'où viennent les paramètres et n'affiche rien. On pourra donc la réutiliser dans une API au chapitre 02.

Quatre langages n'ont besoin d'aucune dépendance externe pour HTTP : Python, Go, Node.js et Java. Java utilise Jackson pour JSON. C et C++ s'appuient sur libcurl et une bibliothèque JSON, Rust sur `ureq` et `serde`.

# Implémentation

La version Python montre la structure commune.

```{include="examples/01/solution/python3/client.py" lignes="19-44"}
```

**Lignes 21 à 26 du fichier.** On construit la requête. `json.dumps` échappe les guillemets et les retours à la ligne.

**Le premier `except`.** `HTTPError` hérite de `OSError`. S'il était placé en second, un code 401 serait annoncé comme une panne réseau. L'ordre des clauses est donc essentiel.

**Le second `try`.** Une réponse 200 peut contenir n'importe quoi, par exemple la page d'un proxy. On vérifie le format et la présence des champs, y compris un `content` à `null`.

L'outil de diagnostic repose sur la même idée : une commande absente est un **résultat**, pas une exception.

```{include="examples/01/solution/diagnostic/diagnostic.py" lignes="30-59"}
```

La comparaison des versions se fait nombre par nombre. En comparant des textes, `"2.9"` serait supérieur à `"2.30"`, car le caractère `9` est supérieur à `3`.

# Différences entre langages

| Langage | Signaler une erreur | Libérer les ressources | Champ absent |
|------|----------|----------|----------|
| C | code de retour, étiquette `fin` | à la main, à un seul endroit | fonctions cJSON qui acceptent `NULL` |
| C++23 | `std::expected` | `unique_ptr` | exception de la bibliothèque JSON |
| Go | valeur `error` | `defer` | pointeur `nil` |
| Python | exception | `with` | `KeyError` |
| Rust | `Result` et `?` | automatique, à la fin de la portée | échec du décodage par `serde` |
| Node.js | exception | ramasse-miettes | déstructuration protégée par `try` |
| Java | exception vérifiée | `try` avec ressources | nœud « manquant » de Jackson |

**Le piège de Node.js.** `fetch` ne lève aucune exception pour un code 401 ou 500. Il faut tester `reponse.ok`.

**Le piège de C.** `realloc` peut échouer. Écrire `p = realloc(p, n)` perdrait alors l'ancienne adresse, donc la mémoire. La solution passe par une variable intermédiaire.

```{include="examples/01/solution/c/client.c" lignes="16-29"}
```

**L'apport de Rust.** Chaque famille d'erreur est une variante d'énumération. Si vous en ajoutez une sans la traiter, le programme ne compile plus.

```{include="examples/01/solution/rust/src/main.rs" lignes="6-23"}
```

# Tests et résultats

Dix tests communs s'exécutent sur les sept programmes, dans un conteneur sans accès à Internet. C et C++ sont compilés avec AddressSanitizer et UBSan, qui arrêtent le programme à la première erreur de mémoire.

```text
réussi  examples/01/solution/c
réussi  examples/01/solution/cpp23
réussi  examples/01/solution/golang
réussi  examples/01/solution/java
réussi  examples/01/solution/nodejs
réussi  examples/01/solution/python3
réussi  examples/01/solution/rust
```

Avec le vrai modèle `qwen3.5:2b` et `LLM_REASONING_EFFORT=none`, le client Python a répondu correctement : 27 jetons en entrée, 65 en sortie. Sans ce réglage, il dépasse son délai de 30 secondes et sort avec le code 3.

**Corrigé de l'incident.**

1. `docker compose ps -a` affiche `Restarting (78)`.
2. `docker compose logs service` répète `FATAL configuration : JETON_SERVICE est vide`.
3. Le code 78 est, par convention, une erreur de configuration. Docker redémarrait donc un programme qui ne pouvait pas réussir : 7 redémarrages en 9 secondes.
4. Correction : `JETON_SERVICE=x docker compose up -d service`. Preuve : `curl` obtient un code 200.
5. Sur le port 18080, Docker répond `port is already allocated` : le service `voisin` l'occupe.

Prévention : rendre la variable obligatoire avec `${JETON_SERVICE:?variable absente}`. Compose refuse alors de démarrer et nomme la variable.

# Améliorations possibles

- Réessayer automatiquement les codes 429 et 5xx, avec une attente croissante.
- Afficher la réponse au fil de sa production (chapitre 06).
- Limiter la taille de la réponse acceptée, pour résister à un serveur défaillant.
- Réutiliser la connexion quand on pose plusieurs questions.
