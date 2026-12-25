# Interprétation de l'énoncé

Le projet n'a pas de corrigé : chaque équipe a son sujet. Ce qui se corrige, c'est **le juge**, le programme de l'étape 5. Il répond à une question : ce que vous affirmez est-il prouvé, sur la version que vous livrez ?

# Démarche

1. **Refuser avant de juger.** Un champ absent, une référence vers rien, deux fois le même nom : le dossier est rendu, sans note.
2. **Regarder la preuve avant la mesure.** Un excellent résultat obtenu sur une autre version ne dit rien.
3. **Laisser les menaces et les décisions suivre les exigences.** Elles n'ont pas d'état propre : une parade vaut ce que vaut son test.
4. **Tout dire, puis conclure.** Le verdict vient en dernier, avec la liste de ce qui manque.

# Architectures possibles

| Architecture | Avantage | Inconvénient |
|---|---|---|
| Des assertions dans le pipeline | rien à écrire | personne ne sait quelle exigence est tombée |
| Un tableur rempli à la main | tout le monde sait le lire | on y écrit ce que l'on espère |
| **Un dossier de données, et un programme qui juge** | le même fichier sert au pipeline, au jury et au client | il faut écrire les preuves au bon format |

# Architecture retenue

La troisième. La recette mesure et écrit ; le juge lit et décide. Ils ne partagent aucun code : on peut remplacer l'un sans toucher à l'autre, et le juge se teste sans Docker.

# Implémentation

Le cœur tient en une fonction. L'ordre des questions est la règle elle-même :

```{include="examples/33/solution/python3/recette.py" lignes="84-100"}
```

Trois pièges :

- **Le 95e centile de cinq mesures** est simplement la plus lente. En dessous de vingt, il n'y a pas de preuve.
- **Une date dans le futur** n'est pas « récente ». Une horloge mal réglée donnerait une preuve éternelle.
- **Une menace de risque 15 ou plus ne s'accepte pas** par une signature. Sans parade testée, le projet est refusé.

# Différences entre langages

| Langage | Remarque |
|---|---|
| Python | `isinstance(True, int)` est vrai : le type exact est contrôlé |
| JavaScript | sans comparateur, `sort` range 10 avant 9 ; et `1.0` devient `1` avant que l'on puisse le refuser |
| Go | le JSON est lu dans des dictionnaires, pour nommer le champ fautif ; l'ordre de la sortie vient de structures |
| Rust | chaque règle de champ est un cas d'une énumération : en oublier un ne compile pas |
| C++23 | `year_month_day::ok()` connaît les années bissextiles : le 30 février est refusé sans une ligne de calcul |
| C | cJSON lit le dossier et garde les textes jusqu'à la fin ; les dates se calculent à la main |

# Tests et résultats

29 tests communs, passés dans les six langages. Soixante-six défauts ont été semés dans la version Python, un par un. Les tests en ont vu soixante-quatre au premier essai. Les deux autres ont donné deux tests de plus : des mesures répétées dans une somme, et une décision dont une seule exigence sur deux est tenue.

# Améliorations possibles

- Signer les preuves : aujourd'hui, rien n'empêche d'écrire le fichier à la main.
- Garder l'historique des verdicts, pour voir une exigence se dégrader.
- Accepter une preuve jugée par une personne, avec son nom et la date.
