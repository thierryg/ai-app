# Interprétation de l'énoncé

L'énoncé demande un serveur. Le vrai sujet est la **frontière** : tout ce qui entre est écrit par un autre, et ce serveur a de vrais pouvoirs. Chaque ligne du protocole répond à une question. Qui parle ? Quelle langue ? Avec quel droit ? Est-ce la première fois ?

# Démarche

1. La fonction `traiter(message, qui)`, sans aucun transport. Elle se teste seule.
2. `stdio` : dix lignes autour d'elle.
3. HTTP : statut, en-têtes, tailles, origine.
4. Les jetons, puis l'enveloppe. C'est la même signature : une seule fonction.
5. Le client officiel, puis la suite de conformité. Ils ont trouvé ce que nos tests ignoraient.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Le SDK officiel | rapide, suit les révisions | cache le protocole ; à choisir en production |
| Le protocole à la main | on comprend et on contrôle tout | à maintenir à chaque révision |
| Une API HTTP, avec un adaptateur MCP devant | une seule API pour tous | un programme de plus |

# Architecture retenue

Trois couches : métier, protocole, transport. Le protocole rend un couple, statut et réponse. `stdio` ignore le statut. Aucun état entre deux demandes : seul le fichier `actions.jsonl` se souvient, et il est partagé.

# Implémentation

## Une seule fonction pour deux transports

```{include="examples/16/solution/python3/serveur.py" lignes="212-219"}
```

## Comparer l'en-tête et le corps

```{include="examples/16/solution/python3/serveur.py" lignes="293-308"}
```

## N'agir qu'une fois

```{include="examples/16/solution/python3/serveur.py" lignes="73-80"}
```

Le numéro vient de l'enveloppe signée. Deux processus partagent le fichier. En Python, le verrou protège les fils d'exécution d'un même processus. Avec plusieurs processus réels, il faut un verrou de fichier ou une base, avec une contrainte d'unicité.

**Erreurs fréquentes.**

| Erreur | Ce qui la révèle |
|-----------|---------------|
| `"id": null` dans une erreur | le schéma officiel |
| Croire `alg` dans le jeton | jeton `none` |
| Oublier `aud` | jeton d'un autre service |
| Enveloppe sans le service | accord détourné |
| Construire un chemin avec l'adresse | ressource `../` |
| Garder les espaces de fin d'un en-tête | suite de conformité |

# Différences entre langages

**Python, Node.js et Go : la bibliothèque standard suffit**, HTTP, JSON et HMAC compris. **Java** a HTTP et HMAC, mais pas de JSON : nous utilisons Jackson.

**Go** pourrait lire le JSON dans des structures, mais un champ absent et un champ vide s'y ressemblent. Nous gardons donc un `map[string]any` : la clé est là, ou elle n'y est pas.

**Rust** distingue ces cas par construction, avec `Option`. La bibliothèque `ring` fournit HMAC et une comparaison à temps constant.

**C et C++23** écrivent HTTP à la main, au-dessus des sockets, avec cJSON ou nlohmann/json pour le JSON et OpenSSL pour HMAC. Toute taille annoncée par le client est vérifiée **avant** de réserver la mémoire. AddressSanitizer et UBSan surveillent chaque test.

**Partout, une comparaison à temps constant** pour les signatures. Une comparaison ordinaire s'arrête à la première différence, et sa durée renseigne l'attaquant.

```{include="examples/16/solution/nodejs/serveur.mjs" lignes="39-39"}
```

# Tests et résultats

- **24 tests communs** passent dans les sept langages. Chaque réponse est validée par le schéma officiel.
- **SDK officiel 2.4.1** : lecture, erreur, ressource et accord humain réussis avec les sept serveurs, en HTTP.
- **Suite de conformité 0.2.0**, sept scénarios : 53 vérifications sur 59, identiques partout.

| Scénario | Réussi | Ce qui manque |
|--------|--|----------|
| `server-stateless` | 21 / 25 | quatre outils de diagnostic propres à la suite |
| `caching` | 6 / 8 | listes de prompts et de modèles d'adresse, non offertes |
| `http-header-validation` | 14 / 14 | |
| `tools-list` | 4 / 4 | |
| `sep-2164` | 4 / 4 | |
| `resources-list` | 2 / 2 | |
| `dns-rebinding` | 2 / 2 | |

La première exécution n'était pas à ce niveau : deux défauts réels ont été corrigés dans les sept langages, puis ajoutés aux tests.

# Améliorations possibles

- Des jetons signés avec une clé privée, vérifiés avec les clés publiques de l'émetteur, et leur rotation.
- Un flux d'événements pour les travaux longs, avec la progression.
- `subscriptions/listen`, pour prévenir qu'un journal a changé.
- Une limite d'appels par personne (chapitre 09).
