# Interprétation de l'énoncé

On demande un détecteur. Le vrai besoin est une **phrase** : « c'est la base, parce que… ». Inès doit pouvoir la croire, ou la contredire, à 3 h du matin, en dix secondes. Tout ce qui ne sert pas cette phrase est du bruit, y compris un score sans raison.

# Démarche

1. Détecter sur **une** série, jusqu'à ce qu'une semaine calme soit parfaitement silencieuse.
2. La carte : pour chaque service, tout ce dont il dépend, calculé une fois au démarrage.
3. Regrouper, avec la fusion de deux incidents.
4. Les causes : d'abord les phrases, ensuite les points.
5. Le geste en dernier, avec sa raison quand il n'y en a pas.
6. Et tout de suite, une évaluation sur des nuits jamais vues.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Seuils fixes et regroupement d'Alertmanager | en service demain matin | manque les pannes de nuit, pas de cause |
| Modèle appris (forêts d'isolement, réseaux) | capte des formes complexes | difficile à expliquer, à réentraîner |
| **Médiane par heure, carte, points** | chaque décision se relit | il faut tenir la carte à jour |
| Un modèle de langage lit tout | souple | lent, cher, et il répond même quand il ne sait pas |

# Architecture retenue

Un seul programme, qui lit des événements dans l'ordre. Il ne regarde jamais l'horloge : l'heure est dans l'événement. On peut donc rejouer cinq semaines en trois secondes, et obtenir toujours le même résultat.

```{include="examples/30/solution/python3/veilleur.py" lignes="46-65"}
```

Le repère n'est calculé qu'une fois par heure et par série. Sans cela, chaque relevé trierait à nouveau quarante-huit valeurs.

# Implémentation

La fusion est l'endroit où l'on se trompe. Quand l'alerte qui fait le pont arrive, le plus ancien incident absorbe les autres, et chaque alerte garde l'heure de sa **première** apparition :

```{include="examples/30/solution/python3/veilleur.py" lignes="97-103"}
```

**Un choix discutable** : « liés » accepte une dépendance directe commune, et non une dépendance lointaine. Sinon, tout ce qui repose de loin sur le stockage ne ferait qu'un seul incident, en permanence.

**Une limite** : les points (30, 40, 20) sont choisis à la main. Avec une centaine d'incidents réels et leur vraie cause, on pourrait les apprendre. Avec dix, on ne ferait que recopier le hasard.

# Différences entre langages

| Langage | Ce qu'il faut savoir |
|---|----------|
| Python 3 | `round(0.25, 1)` rend 0.2, et d'autres langages 0.3 : l'arrondi est écrit à la main |
| Node.js | `-1 % 7` vaut -1 ; la sortie se découpe sur l'octet « fin de ligne », jamais au milieu d'un caractère |
| Go | l'ordre d'un `map` change à chaque parcours, exprès : il faut trier avant d'afficher |
| Rust | `rem_euclid` donne le bon reste, même négatif ; un tri stable sur un `BTreeSet` garde l'ordre alphabétique |
| C++23 | effacer dans un vecteur pendant qu'on le parcourt : seuls les itérateurs placés avant restent valables |
| C | un service est un numéro, la carte un tableau de booléens, et la fermeture de Warshall tient en trois boucles |

# Tests et résultats

Vingt-huit tests communs, passés par les six versions, C et C++ sous AddressSanitizer et UBSan.

Nous avons semé 65 défauts dans la version Python. Dix-sept passaient à travers la première série de tests : une heure de la **journée** au lieu de la semaine, un seul relevé oublié par la médiane, un changement trop ancien. Les tests ont été renforcés. Deux défauts restent invisibles, et c'est normal : ils ne changent aucun résultat possible.

Sur 96 semaines simulées, la bonne cause est en tête 84 fois sur cent. Et les deux pannes de l'entrepôt sont celles que l'on ne pouvait pas trouver par les symptômes : il ne publie **aucune** mesure.

**Ce que ces nombres ne prouvent pas.** Le parc a été écrit par la même main que le veilleur. Ses pannes suivent sa carte, sans dépendance oubliée, et une seule à la fois.

# Améliorations possibles

- **Un calendrier** : jours fériés, promotions, livraisons annoncées.
- **Le sens de l'écart** : une latence trop basse ne mérite pas un réveil, un trafic trop bas si.
- **La carte tirée des traces** (chapitre 22), comparée chaque semaine à la carte écrite.
- **La mémoire des incidents** : « la dernière fois que ces six services ont souffert ensemble, c'était… »
