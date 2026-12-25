# Interprétation de l'énoncé

On demande un relecteur. Le vrai besoin est qu'il soit **encore branché dans trois mois**. Tout ce qui fait perdre confiance compte donc plus que le nombre de défauts trouvés : une ligne fausse, une remarque de style, un « rien à signaler » alors que le serveur était en panne.

# Démarche

1. Lire la modification, sans modèle, jusqu'à ce que chaque ligne ait le bon numéro.
2. Les règles sûres : fichiers ignorés, secrets.
3. Un seul appel, avec un schéma. Afficher la réponse brute.
4. Les contrôles, un par un, et une raison écrite pour chaque remarque écartée.
5. Les pannes du serveur, avant la mise en forme.
6. La mesure sur les vingt cas. Puis, et seulement là, retoucher la consigne.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Analyseur statique classique | rapide, exact, sans modèle | ne connaît pas la règle métier |
| Tout le dépôt dans la demande | le modèle voit les appelants | lent, cher, et il se disperse |
| **Un appel par fichier, réponse contrôlée** | simple, mesurable, un échec reste local | ne voit pas un défaut qui traverse deux fichiers |
| Un agent qui explore, puis relit | trouve des défauts plus profonds | dix fois plus d'appels, plus dur à évaluer |

Les deux premières se combinent : gardez votre analyseur, il passe **avant**.

# Architecture retenue

Un programme qui lit, demande, vérifie, trie. Il ne lit ni n'écrit aucun fichier du dépôt : il n'a besoin que de la modification.

```{include="examples/31/solution/python3/relecteur.py" lignes="117-133"}
```

Chaque sortie de cette fonction porte une raison. C'est ce qui permet, plus tard, de voir **pourquoi** un vrai défaut a disparu. Notre première mesure filtrait sur la gravité et perdait presque tous les défauts. Les raisons ont montré le coupable en une minute : le modèle trouvait la bonne ligne, et la disait « mineure ».

# Implémentation

| Point délicat | Choix |
|-----|------------|
| `--- commentaire` | les compteurs de l'en-tête disent si c'est un nom de fichier ou une ligne retirée |
| Le numéro | corrigé par la citation si elle est unique |
| Une réponse coupée | `finish_reason` différent de `stop` : le fichier n'est pas relu, même si le JSON semble complet |
| Un nouvel essai | un seul ; réessayer une erreur 400 ne sert à rien |
| Un octet qui n'est pas de l'UTF-8 | remplacé, jamais une panne |
| Deux remarques sur la même ligne | la plus grave gagne |

# Différences entre langages

| Langage | À remarquer |
|---|------------|
| Python | `bool` est un `int` : sans contrôle, le numéro de ligne `true` vaut 1 |
| Node.js | `sort` compare des unités UTF-16 ; nous comparons des octets, comme les autres |
| Go | `encoding/json` lit tout nombre en `float64` : on vérifie qu'il est entier |
| Rust | `split`, `strip_prefix` et `find` remplacent l'expression régulière ; `ureq` rend 4xx en erreur, sauf demande contraire |
| C++23 | `std::expected` porte la réponse **ou** la raison ; `std::from_chars` remplace `std::regex`, lente et source d'avertissements |
| C | `open_memstream` construit la demande sans calcul de taille ; `qsort` n'est pas stable, d'où un champ `ordre` |

# Tests et résultats

Trente tests communs passent dans les six langages. Nous avons semé 68 défauts dans la version Python : tous sont vus. Au premier passage, 9 échappaient aux tests, dont « le verdict incomplet cache un défaut bloquant ». Cinq tests ont été ajoutés ou renforcés.

La mesure avec un vrai modèle est dans le cours, « Que valent ces agents ? ». Elle dépend du modèle : refaites-la avec le vôtre.

# Améliorations possibles

- Donner au modèle la définition des fonctions appelées, trouvées par recherche.
- Garder les remarques refusées par les développeurs, et en faire un corpus.
- Relire deux fois avec deux consignes, et ne garder que l'accord (chapitre 30).
- Ne pas répéter une remarque déjà faite sur la version précédente de la même modification.
