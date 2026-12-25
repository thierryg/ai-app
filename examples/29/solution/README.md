# Interprétation de l'énoncé

On demande un superviseur. Le vrai besoin est une **preuve** : pouvoir dire, le lendemain, ce que l'agent a fait, pourquoi on l'a laissé faire, et comment revenir. Le superviseur est donc d'abord un journal, qui sait aussi dire non.

# Démarche

1. Écrire la liste des faits : mission, action, accord, résultat, fin, incident, niveau, arrêt. **Avant** les règles.
2. Une seule fonction change l'état, à partir d'un fait. L'ordre en direct et la relecture l'utilisent toutes les deux.
3. Les règles, dans une fonction sans effet : elle rend un verdict et une raison.
4. L'annulation, qui ne fait que relire l'état.
5. Seulement ensuite, le simulateur et les outils autour.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Règles dans le prompt | rien à construire | tenues la plupart du temps |
| Contrôle dans chaque outil | au plus près du geste | personne ne voit la mission entière : ni budget, ni boucle |
| **Superviseur séparé, avec journal** | une porte, une trace, un arrêt | il faut garantir que c'est la seule porte |
| Moteur durable (chapitre 20) | accords longs, reprises | un serveur de plus |

# Architecture retenue

Un fait est écrit, puis appliqué. L'inverse perdrait la mémoire d'un geste si la machine s'arrête entre les deux :

```{include="examples/29/solution/python3/superviseur.py" lignes="82-85"}
```

L'arrêt d'urgence n'a donc rien de spécial. C'est un fait comme un autre, et la relecture le remet en place.

# Implémentation

Le point délicat est la boucle. Un geste réussi change le monde, et rend les lectures utiles à nouveau :

```{include="examples/29/solution/python3/superviseur.py" lignes="58-64"}
```

Notre première version effaçait **tout** le compteur. Un agent qui redémarre, relit, redémarre, relit n'était alors jamais arrêté : chaque redémarrage réussi remettait tout à zéro. Un test commun garde la trace de cette erreur.

**Un choix discutable** : un geste refusé compte dans le budget et dans la boucle. Un agent qui demande trois fois la même chose interdite est arrêté. C'est sévère, et c'est voulu.

**Une limite** : le journal n'est pas forcé sur le disque (`fsync`). Une coupure de courant peut perdre la dernière ligne. Une ligne coupée en deux se voit au démarrage, qui s'arrête : une personne tranche.

# Différences entre langages

| Langage | Ce qu'il faut savoir |
|---|----------|
| Python 3 | `isinstance(True, int)` est vrai : un booléen passerait pour un numéro d'action |
| Node.js | l'ordre des clés d'un objet change si elles ressemblent à des nombres : les missions sont dans une `Map` |
| Go | un `switch` sans valeur aligne les règles comme un tableau, une par ligne |
| Rust | `Result<Value, String>` : un ordre refusé remonte avec `?`, et le compilateur interdit d'oublier un cas |
| C++23 | `at()` lève une exception si un champ manque : la relecture du journal n'a qu'un seul `catch` |
| C | une chaîne appartient à un seul propriétaire, écrit en tête de fichier. AddressSanitizer le vérifie |

# Tests et résultats

Vingt et un tests communs, passés par les six versions, C et C++ sous AddressSanitizer et UBSan. Chaque test lance un nouveau programme : ce qui n'est pas dans le journal n'existe pas.

Nous avons ensuite semé 54 défauts dans la version Python. Cinq passaient à travers la première série de tests, dont un périmètre `web-*` qui acceptait `intraweb-1`. Les tests ont été renforcés, et les 54 sont vus.

**Ce que les tests ne prouvent pas.** Le superviseur fait confiance à l'exécuteur : si celui-ci raconte faux, le journal est faux. Et l'heure vient de l'appelant : une horloge qui recule donne du temps en plus.

# Améliorations possibles

- **Un budget d'effet**, et non d'effort : dix clients touchés par mission, cinq services par heure.
- **Un journal en ajout seul, sur une autre machine**, chaque ligne liée à la précédente (chapitre 24).
- **Un niveau par classe de cible** : 4 sur les serveurs web, 1 sur la base.
- **Refuser d'arrêter une cible utilisée** : le superviseur demanderait au parc qui en dépend. Il cesserait alors d'être un simple calcul sur un journal, et c'est un vrai prix.
