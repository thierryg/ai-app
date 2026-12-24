# Interprétation de l'énoncé

L'énoncé parle de mémoire. Le vrai sujet est la **confiance** : après une coupure, après des mois, après une demande d'effacement, peut-on croire ce que dit le fichier ?

Trois phrases résument le contrat. Rien ne se fait deux fois. Rien ne passe d'une personne à l'autre. Rien ne reste quand on efface.

# Démarche

1. Écrire les quatre clés primaires sur papier. La personne vient toujours en premier.
2. La conversation, avec un redémarrage entre l'écriture et la lecture.
3. La mission : intention, action, résultat. Puis la tuer pour de vrai.
4. Les faits datés, avec le cas du fait en retard.
5. L'effacement, en cherchant un mot rare dans les fichiers **avant** de croire la requête.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Un fichier JSON par personne | lisible, effacement facile | pas de transaction, écritures simultanées perdues |
| Un journal d'événements rejoué | histoire complète | effacer une personne oblige à réécrire le journal |
| Une base SQL, quatre tables | transactions, clés, requêtes par date | l'effacement des octets demande un réglage |
| Un service de mémoire | extraction et recherche fournies | un tiers de plus à qui demander l'effacement |

# Architecture retenue

SQLite, quatre tables. Chaque opération est une fonction qui reçoit la base et la demande. Aucune donnée d'une personne ne vit dans une variable du programme : on peut le tuer à tout moment.

# Implémentation

## Fabriquer un contexte

```{include="examples/15/solution/python3/memoire.py" lignes="65-78"}
```

On part de la fin, et on s'arrête au premier message qui ne tient pas. Sauter ce message pour en prendre un plus ancien laisserait un trou dans la conversation.

## Reprendre sans répéter

```{include="examples/15/solution/python3/memoire.py" lignes="125-145"}
```

La clé est encodée morceau par morceau. Sans cela, `a/b` et `c` donneraient la même clé que `a` et `b/c` : un client recevrait le résultat d'un autre.

## Rappeler à une date

```{include="examples/15/solution/python3/memoire.py" lignes="105-113"}
```

La personne et la date sont dans la requête SQL. Le tri vient ensuite. Dans l'ordre inverse, il suffirait d'un oubli pour montrer le souvenir d'un autre.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle |
|-----------|---------------|
| Compter des caractères au lieu d'octets | `test_02` |
| « Accès refusé » pour le fil d'un autre : on révèle qu'il existe | `test_04` |
| Noter l'étape après l'action seulement | `test_06` |
| Nouvelle clé à chaque essai | `test_06` |
| Fait en retard placé en dernier | `test_11` |
| Page web crue contre la personne | `test_12` |
| Numéro réutilisé après l'expiration | `test_16` |
| `DELETE` sans nettoyer les octets | `test_17` |

# Différences entre langages

**Python : `sqlite3` est dans la bibliothèque standard.** Une petite classe `Transaction` suffit : elle valide en sortie normale, et annule sur exception.

**Node.js : `node:sqlite` est intégré.** Aucun paquet à installer. Deux pièges : un champ absent vaut `undefined`, que l'on refuse avant d'écrire ; et `JSON.stringify` garde l'ordre des clés, donc on les trie pour comparer deux appels.

```{include="examples/15/solution/nodejs/memoire.mjs" lignes="45-49"}
```

**C++23 : l'interface C de SQLite.** Chaque ressource est tenue par un objet qui la libère. La transaction annule d'elle-même si `valider` n'est pas appelé : un `return` au milieu ne laisse rien d'ouvert. AddressSanitizer et UBSan surveillent chaque test.

```{include="examples/15/solution/cpp23/memoire.cpp" lignes="95-110"}
```

**Go : appeler SQLite par cgo.** La bibliothèque standard n'a pas de pilote. Quelques fonctions C suffisent ici. En production, prenez `modernc.org/sqlite`, qui évite le compilateur C, ou `mattn/go-sqlite3`.

**Rust : tout le code `unsafe` dans un fichier.** Le compilateur ne peut pas vérifier un appel à une bibliothèque C. On enferme donc ces appels dans `sqlite.rs`, et `Drop` rend les ressources. Le reste du programme garde ses garanties. En production, prenez `rusqlite`.

**C : la même interface, sans filet.** Chaque sortie de fonction doit fermer ce qui a été ouvert. Comparez avec la classe `Transaction` de la version C++.

# Tests et résultats

Les 18 tests communs passent dans les six langages. Le test 06 tue le programme avec le signal `SIGKILL`, pendant que l'outil travaille. Le test 17 relit les fichiers octet par octet.

| Ce que le modèle reçoit | Présent, sur 12 | Passé, sur 10 | Inconnu, sur 8 | **Total, sur 30** | Jetons lus |
|--------|--|--|--|--|--|
| rien | 0 | 0 | 8 | 8 | 107 |
| les 12 derniers messages | 2 | 1 | 8 | 11 | 380 |
| un résumé et ces 12 messages | 9 | 0 | 8 | 17 | 493 |
| six messages retrouvés par mots | 8 | 3 | 8 | 19 | 183 |
| faits, premier essai | 5 | 5 | 6 | 16 | 478 |
| faits datés | 8 | 6 | 7 | 21 | 464 |
| faits datés, filtrés à la date | 8 | **7** | 7 | 22 | 425 |
| toute la conversation | **11** | 5 | 8 | **24** | 1 268 |

: Alice et Bruno réunis, Qwen3.5 4B. « Inconnu » : la bonne réponse est « je ne sais pas » {#tbl:memoires}

Le résultat à discuter : la conversation entière bat toutes les mémoires, sauf sur le passé. Une mémoire devient utile quand la conversation ne tient plus, ou quand il faut répondre à une date précise.

# Améliorations possibles

- Une clé d'idempotence sur `ecrire`, pour qu'un message renvoyé ne compte pas deux fois.
- Une clé de chiffrement par personne. Détruire la clé rend ses données illisibles, même dans les sauvegardes.
- PostgreSQL, avec des règles de sécurité par ligne : la base refuse elle-même la ligne d'une autre personne.
- La recherche hybride du chapitre 11, après le filtre par personne et par date.
