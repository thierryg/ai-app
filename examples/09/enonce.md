# Contexte

Trois équipes appellent des modèles, chacune à sa façon. La direction veut un seul point de passage, un budget par équipe, et un service qui survive à la panne d'un fournisseur. Vous écrivez cette gateway.

# Objectifs

- Relayer des requêtes, en flux ou non, sans que le client change de format.
- Refuser avant de dépenser : clé, modèle, quota, budget.
- Rendre une panne invisible.
- Calculer un coût exact et un seuil de rentabilité.

# Prérequis

- Mini-labs du chapitre 09 terminés.
- Un langage au choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js et Python.
- Aucun modèle réel n'est nécessaire.

# Architecture de départ

- Une configuration d'exemple : `examples/09/donnees/config.json`. La clé de l'équipe support est `cle-support-exercice`.
- Des faux fournisseurs : `outils/faux-llm/faux_llm.py --port 8101`, puis `8102`.
- Votre travail : `examples/09/travail/gateway/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

`gateway config.json` écoute sur `HOTE` (127.0.0.1) et `PORT` (8100).

| Route | Effet |
|------------|-------------|
| `GET /sante` | 200, sans clé |
| `POST /v1/chat/completions` | relaie la requête |
| `GET /couts` | bilan du jour de l'équipe qui appelle |

| Situation | Code | `error.type` |
|------------|---|------|
| Clé absente ou inconnue | 401 | `cle` |
| JSON, `messages`, `n` ou `max_tokens` invalide | 400 | `requete` |
| Modèle non permis | 403 | `modele` |
| Corps de plus de 1 Mio | 413 | `taille` |
| Quota par minute dépassé, avec `Retry-After` | 429 | `quota` |
| Budget du jour insuffisant | 402 | `budget` |
| Toutes les cibles ont échoué | 502 | `fournisseurs` |
| Toutes les cibles sont au repos, avec `Retry-After` | 503 | `fournisseurs` |

Une réponse complète porte `X-Fournisseur`, `X-Tentatives` et `X-Cout`. Un flux porte seulement le premier.

**Règles.**

1. Les montants sont des entiers, en **nanodollars**.
2. Sortie : la valeur demandée, au plus `sortie_max`, qui est aussi la valeur par défaut. `max_completion_tokens` devient `max_tokens`.
3. Réservation : octets du corps × prix lu + sortie × prix écrit, pour la cible la plus chère.
4. Sans compteur exploitable, la réservation est facturée.
5. Repli sur panne, délai, 429, 401, 403, 5xx ou 200 illisible. Pas sur 400, 404, 413 ou 422.
6. Après `echecs_max` échecs de suite, la cible se repose `repos_ms`.
7. Un flux est relayé au fur et à mesure. Une fois commencé, il ne change plus de fournisseur.
8. Une ligne JSON par requête : `equipe`, `cible`, `statut`, `tentatives`, `entree`, `cache`, `sortie`, `cout`, `ms`. Jamais de clé ni de texte.

# Travail demandé

## Découverte

**45 minutes : la gateway devant deux modèles.**

1. Lancez deux faux fournisseurs. Relayez une requête vers le premier.
2. Ajoutez l'alias, puis les clés par équipe.
3. Calculez le coût d'une réponse et comparez-le à votre calcul à la main.

## Application

**45 minutes : repli, quotas et clés par équipe.**

1. Ajoutez le repli et le délai. Arrêtez un faux fournisseur pendant l'essai.
2. Ajoutez le quota et la réservation. Lancez le test en parallèle.
3. Ajoutez la mise au repos, puis le flux.

## Approfondissement

**30 minutes : routage par difficulté et rentabilité.**

1. Ajoutez l'alias `auto` et sa règle.
2. Remplacez les hypothèses de `exemples-cours/05_seuil.py` par les vôtres.
3. Quelle hypothèse, si elle change de 20 %, change votre décision ?

# Critères de réussite

- Les 22 tests communs passent.
- Dix requêtes simultanées ne dépassent jamais le budget.
- Le journal explique chaque nanodollar, sans révéler une question.
- Votre seuil de rentabilité tient en cinq lignes, hypothèses comprises.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 09 --langage python3
```

# Durée par étape

| Étape | Durée |
|--------------------|------|
| Découverte | 45 min |
| Application | 45 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="1, le test du budget en parallèle échoue une fois sur deux"}
Vérifier et réserver doivent former une seule action, sous le même verrou. Avec Node.js, ne placez aucun `await` entre les deux.
:::

::: {.indice titre="2, la dépense d'un flux reste nulle"}
Le fournisseur n'envoie les compteurs que si `stream_options.include_usage` est vrai. Ils arrivent dans un fragment dont la liste `choices` est vide.
:::

::: {.indice titre="3, la réservation ne revient jamais à zéro"}
Libérez-la à un seul endroit, exécuté dans tous les cas : `finally` en Python et JavaScript, `defer` en Go.
:::
