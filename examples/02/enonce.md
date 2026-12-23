# Contexte

L'assistant du chapitre 01 est maintenant appelé par une application entière. Le fournisseur de modèle limite le débit, ralentit aux heures de pointe et s'arrête parfois. Vous écrivez le client que toute l'équipe utilisera.

# Objectifs

- Mesurer la latence d'un service.
- Ajouter un délai, des reprises et une attente dispersée.
- Ajouter un disjoncteur et une limite de concurrence.
- Comparer deux modèles de concurrence sous charge.

# Prérequis

- Atelier du chapitre 01 terminé.
- Mini-labs du chapitre 02 terminés.
- Connaître les threads, ou `async` et `await`, dans au moins un langage.

# Architecture de départ

Partez de votre client du chapitre 01, dans `examples/02/travail/<langage>/`, avec le même `Makefile` à trois cibles. Le programme envoie désormais **plusieurs** questions, réparties entre plusieurs exécutions simultanées qui partagent **un seul** disjoncteur.

# Contrat d'entrée et de sortie

Le programme reçoit un argument : le nombre de requêtes, au moins 1. La requête numéro *i* contient la question `requête i`. Il affiche une seule ligne :

```text
reussies=3 echouees=0 refusees=0 tentatives=5
```

- **reussies** : code 200 obtenu.
- **echouees** : erreur définitive, ou essais épuisés.
- **refusees** : le disjoncteur a interdit un essai.
- **tentatives** : requêtes HTTP réellement émises.

Code de sortie : 0 si tout a réussi, 1 sinon, 2 pour un mauvais usage.

| Variable | Défaut | Rôle |
|----------|----|--------------|
| `DELAI_MS` | 10000 | durée maximale d'un essai |
| `ESSAIS` | 3 | nombre maximal d'essais par requête |
| `ATTENTE_MS` | 100 | attente pleine après le premier échec, doublée ensuite, 5 s au plus |
| `SEUIL` | 5 | échecs consécutifs qui ouvrent le disjoncteur |
| `REPOS_MS` | 1000 | durée d'ouverture avant l'essai |
| `CONCURRENCE` | 4 | requêtes traitées en même temps |
| `INTERVALLE_MS` | 0 | écart minimal entre deux départs |

`LLM_BASE_URL`, `LLM_MODEL` et `LLM_API_KEY` gardent leur rôle du chapitre 01.

**Règles.**

1. On réessaie après une absence de réponse, un code 429 ou un code 5xx. Jamais après un autre code 4xx.
2. L'attente réelle est tirée au hasard entre la moitié et la totalité de l'attente pleine. Si l'en-tête `Retry-After` demande plus, on le respecte.
3. Le disjoncteur compte les échecs *passagers* consécutifs. Un code 400 prouve que le serveur répond : il compte comme un succès.
4. Après le repos, un seul essai est permis. Il referme ou rouvre le disjoncteur.

# Travail demandé

## Découverte

**45 minutes.** Mesurer avant de construire.

1. Lancez le workflow `examples/02/workflows/api` et posez une question.
2. Envoyez-lui 50 requêtes et relevez la durée de chacune.
3. Calculez la médiane et le p95. Pourquoi diffèrent-ils ?
4. Avec la loi de Little, combien de demandes sont en cours si 20 arrivent chaque seconde ?

## Application

**45 minutes : délai, reprise, attente.**

1. Ajoutez le délai et vérifiez-le avec un serveur qui ne répond pas.
2. Classez les échecs : passagers ou définitifs.
3. Ajoutez l'attente exponentielle, puis le hasard, puis `Retry-After`.

**45 minutes : disjoncteur et concurrence.**

1. Dessinez les trois états et leurs transitions avant de coder.
2. Écrivez le disjoncteur seul, puis protégez-le des accès simultanés.
3. Ajoutez la limite de concurrence.

## Approfondissement

**45 minutes.** Choisissez deux langages aux modèles de concurrence différents, par exemple Go et Node.js.

1. Lancez `examples/02/mesures/mesurer.py` dans l'image des langages.
2. Expliquez le nombre de threads de chacun.
3. Passez à 500 requêtes simultanées. Lequel change le plus ? Proposez une explication, puis cherchez une preuve.

# Critères de réussite

- Les 17 tests communs passent.
- Les tests passent trois fois de suite : un défaut de synchronisation n'apparaît pas à chaque exécution.
- Vous savez montrer, dans le code, l'opération indivisible qui réserve l'essai.
- Vous savez justifier vos réglages pour un modèle qui répond en 2 secondes.

# Commande de test

```bash
export LLM_BASE_URL=http://127.0.0.1:9/v1
SOLUTION=$PWD/examples/02/travail/python3 \
  python3 -m unittest discover -s examples/02/tests -v
```

Les tests démarrent leurs propres serveurs. La variable `LLM_BASE_URL` ne sert ici qu'au test des arguments.

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte | 45 min |
| Application : délai et reprise | 45 min |
| Application : disjoncteur et concurrence | 45 min |
| Approfondissement | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Séparez trois morceaux : un essai, la boucle de reprise, le disjoncteur. Chacun doit pouvoir être testé seul.
:::

::: {.indice titre="deuxième niveau"}
Un essai peut renvoyer un simple nombre : le code HTTP, ou 0 s'il n'y a pas eu de réponse. La boucle décide ensuite.
:::

::: {.indice titre="troisième niveau"}
Mesurez les durées avec une horloge **monotone**, qui ne recule jamais. L'heure du système peut être corrigée pendant l'exécution.
:::
