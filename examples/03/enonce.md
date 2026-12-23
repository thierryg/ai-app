# Contexte

L'API du chapitre 02 est prête. Jusqu'ici, vous la livriez à la main. Vous construisez maintenant la chaîne qui la contrôle, la publie et la déploie, puis le programme qui décide si une nouvelle version mérite de rester.

# Objectifs

- Lire et compléter un pipeline CI/CD.
- Bloquer une livraison défectueuse.
- Déployer une image signée, par paliers.
- Écrire une décision de déploiement qui sait dire « je ne sais pas encore ».

# Prérequis

- Atelier du chapitre 02 terminé.
- Mini-labs 1 et 2 du chapitre 03 terminés.
- Docker sur votre poste, et l'avertissement de `examples/03/workflows/usine/README.md` lu et accepté.

# Architecture de départ

```bash
cd examples/03/workflows/usine
./usine.sh demarrer
```

Votre travail se place dans `examples/03/travail/`. Copiez-y `workflows/livraison/depart`, puis publiez avec la commande `pousser`, en donnant dans l'ordre l'API, votre dossier et le faux modèle.

# Contrat d'entrée et de sortie

L'approfondissement demande un programme, le **juge**. Il lit des mesures en JSON sur son entrée standard :

```{include="examples/03/donnees/mesures-exemple.json" lignes="1-5"}
```

Il affiche une ligne, et son code de sortie dit la même chose :

| Décision | Raison possible | Code |
|------|---------|---|
| `promouvoir` | `sain` | 0 |
| `revenir` | `erreurs`, `lenteur` | 1 |
| `attendre` | `echantillon`, `reference` | 3 |
| *aucune, message sur l'erreur standard* | mesures invalides | 2 |

```text
{"decision": "promouvoir", "raison": "sain"}
```

**Règles, dans cet ordre.**

1. Les échecs dépassent déjà la limite, *même si toutes les requêtes manquantes réussissaient* : revenir, `erreurs`.
2. La candidate a reçu moins de `requetes_min` requêtes : attendre, `echantillon`.
3. La version en place en a reçu moins de `requetes_min` : attendre, `reference`.
4. Le p95 de la candidate dépasse `lenteur_max_pour_cent` du p95 en place : revenir, `lenteur`.
5. Sinon : promouvoir, `sain`.

Une valeur exactement égale à une limite est acceptée. Tous les nombres sont des entiers positifs ou nuls. `requetes_min` vaut au moins 1 et `lenteur_max_pour_cent` au moins 100.

# Travail demandé

## Découverte

**45 minutes : lire avant d'écrire.**

1. Publiez le pipeline de départ. Ouvrez la forge et lisez le journal de la tâche.
2. Publiez ensuite `fil-rouge/livraison`. Dessinez le graphe des cinq tâches et notez leurs durées.
3. Quel est le chemin critique ? Quelle tâche pourrait partir plus tôt sans danger ?
4. Publiez les trois changements de `workflows/livraison/changements`. Prédisez le résultat *avant* de regarder.

## Application

**45 minutes : contrôler.** Repartez de votre pipeline de départ.

1. Ajoutez la recherche de secrets et l'analyse statique, avant les tests.
2. Ajoutez une tâche qui construit l'image et transmet son empreinte.
3. Ajoutez une tâche qui teste cette image avec `deployer.py essayer`.
4. Publiez `2-test-rouge.patch`. Prouvez qu'aucune image n'a été construite.

**45 minutes : livrer.**

1. Signez l'image, après les tests d'intégration.
2. Déployez avec `deployer.py deployer`, après avoir vérifié la signature.
3. Ajoutez la règle qui interdit deux livraisons simultanées.
4. Publiez `3-delai-court.patch`. Montrez que la version en place répond pendant toute la livraison.

## Approfondissement

**45 minutes : le juge.**

1. Écrivez le juge dans le langage de votre choix.
2. Sur papier : un échec sur 20 requêtes, limite de 10 pour mille, 100 requêtes au moins. Que répond la règle 1 ? Et avec deux échecs ?
3. Remplacez la fonction `verdict` de `deployer.py` par un appel à votre juge. Sur « attendre », envoyez d'autres requêtes et cumulez les mesures.
4. Fixez une limite au nombre d'attentes. Que décidez-vous quand elle est atteinte ?

# Critères de réussite

- Une erreur injectée bloque la livraison, à la tâche prévue.
- La production répond avant, pendant et après un déploiement raté.
- Une image non signée est refusée.
- Les 12 tests du juge passent.
- L'usine est arrêtée à la fin.

# Commande de test

```bash
SOLUTION=$PWD/examples/03/travail/juge \
  python3 -m unittest discover -s examples/03/tests -v
```

Votre dossier contient un `Makefile` avec les cibles `construire`, `commande` et `executer`, comme aux chapitres précédents.

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte | 45 min |
| Application : contrôler | 45 min |
| Application : livrer | 45 min |
| Approfondissement : le juge | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Une tâche ne voit pas les fichiers d'une autre. Chacune récupère le code. Seule l'empreinte passe de l'une à l'autre, par `outputs`.
:::

::: {.indice titre="deuxième niveau"}
Pour la règle 1, demandez-vous : au mieux, sur combien de requêtes ces échecs seront-ils répartis ? Prenez le plus grand des deux nombres.
:::

::: {.indice titre="troisième niveau"}
Évitez les divisions. Comparer `echecs * 1000` à `limite * requetes` donne le même résultat, sans arrondi.
:::
