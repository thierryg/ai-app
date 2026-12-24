# Contexte

L'agent d'exploitation oublie tout dès qu'on ferme la fenêtre. S'il tombe pendant une réparation, il recommence du début. Votre équipe vous confie sa mémoire : un seul programme, un seul fichier, et une preuve quand on demande d'effacer.

# Objectifs

- Enregistrer une conversation et en fabriquer un contexte de taille limitée.
- Reprendre une mission après un arrêt brutal, sans répéter une action.
- Dater les faits, les rappeler à la bonne date.
- Effacer une personne, et le prouver dans les octets.
- Mesurer ce que votre mémoire retient vraiment.

# Prérequis

- Bases de SQL : `INSERT`, `SELECT`, `UPDATE`, transaction.
- Clé d'idempotence (chapitre 02).
- Mini-labs du chapitre 15 terminés.
- Pour les mesures : le moteur du chapitre 5. Les tests n'ont besoin d'aucun modèle.

# Architecture de départ

- `examples/15/tests/test_memoire.py` : 18 comportements, identiques pour tous les langages.
- `examples/15/exemples-cours/03_tue.py` : un paiement tué à quatre endroits.
- `examples/15/donnees/alice.json` et `bruno.json` : deux conversations, trente questions.
- `examples/15/mesures/comparer.py` : huit mémoires comparées avec un vrai modèle.
- Votre travail : `examples/15/travail/<langage>/`, avec un `Makefile` et les cibles `construire`, `commande` et `executer`.

Python et Node.js ont SQLite intégré. L'image `langages` fournit la bibliothèque pour C, C++, Go et Rust.

# Contrat d'entrée et de sortie

Le programme reçoit le chemin du fichier SQLite en argument. Il lit une opération JSON par ligne et répond une ligne JSON. Une demande abîmée rend `{"erreur": "demande invalide"}`, sans arrêter le programme.

| Opération | Entrée, en plus de `utilisateur` | Sortie |
|------|-----------|-----------|
| `ecrire` | `fil`, `role`, `texte`, `jour` | `numero`, à partir de 1 |
| `resumer` | `fil`, `jusqua`, `texte` | `resume: true` |
| `contexte` | `fil`, `octets` | `resume`, `messages`, `laisses` |
| `retenir` | `sujet`, `valeur`, `source`, `jour` | `effet` |
| `rappeler` | `question`, `jour`, `limite` | `souvenirs` |
| `mission` | `mission`, `etapes` | `resultats`, `executees`, `reprises` |
| `expirer` | `jour`, `duree` | `oublies` |
| `effacer` | rien | `effaces` par table, `complet` |

**Règles à respecter.**

- `contexte` compte des **octets**, résumé compris. Il garde des messages entiers, les plus récents.
- Le fil d'une autre personne répond exactement comme un fil inconnu.
- Une étape s'exécute par `POST $OUTILS_URL/outils/<outil>`, avec l'en-tête `Idempotency-Key`. La clé reste la même à la reprise, et ne se confond jamais avec celle d'une autre personne.
- `rappeler` rend les faits vrais ce jour-là qui partagent un mot de quatre octets ou plus avec la question. Ordre : nombre de mots communs, puis le plus récent, puis le sujet.
- Un fait dont la source n'est pas `utilisateur` ne remplace pas un fait dit par la personne : `refuse`.

# Travail demandé

## Découverte

**45 minutes : persister une conversation.**

1. Dessinez la table `messages`. Quelle est sa clé ? Par quelle colonne commence-t-elle ?
2. Codez `ecrire`, `contexte` et `resumer`. Arrêtez le programme, relancez-le : la conversation est là.
3. Tests 01 à 04.

## Application

**45 minutes : reprise exacte après un arrêt brutal.**

1. Avant de coder, listez les quatre endroits où le programme peut mourir. Que doit-il se passer à chacun ?
2. Codez `mission`. L'intention avant, le résultat après.
3. Tests 05 à 09. Le test 06 tue vraiment votre programme.
4. Appelez votre voisin `a/b`, et sa mission `c`. Avez-vous la même clé que la mission `b/c` de `a` ?

## Approfondissement

**30 minutes : rappel sélectif et oubli mesurés.**

1. Codez `retenir`, `rappeler`, `expirer` et `effacer`. Tests 10 à 18.
2. Lancez `comparer.py` sur Alice. Quelle mémoire répond le mieux sur le présent ? Sur le passé ?
3. Changez **une** chose : la consigne d'extraction, la taille de la fenêtre, le nombre de messages retrouvés. Mesurez sur Alice.
4. Votre changement tient-il sur Bruno ? Une seule mesure, sans retouche ensuite.

# Critères de réussite

- Les 18 tests communs passent.
- Un programme tué ne répète aucun effet et n'en oublie aucun.
- Après `effacer`, aucun octet de la personne ne reste dans aucun fichier.
- Vous savez dire, chiffres en main, ce que votre mémoire oublie.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 15 --langage python3
```

Un seul test, pendant la mise au point :

```bash
SOLUTION=$PWD/examples/15/travail/python3 python3 examples/15/tests/test_memoire.py Memoire.test_06_tue_en_plein_travail_puis_repris
```

# Durée par étape

Deux heures en tout. Si le temps manque, gardez la découverte et l'application : ce sont elles qui protègent d'une panne.

| Étape | Durée |
|--------------|-----|
| Découverte | 45 min |
| Application | 45 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="1, la conversation disparaît au redémarrage"}
La transaction a-t-elle été validée ? En Python, `isolation_level=None` valide chaque instruction aussitôt.
:::

::: {.indice titre="2, un numéro de message sert deux fois"}
Après l'expiration, la table peut être vide. Le résumé, lui, se souvient du dernier numéro couvert.
:::

::: {.indice titre="3, le test des octets échoue après l'effacement"}
Deux fichiers, pas un. Posez `secure_delete` à l'ouverture, et videz le journal WAL après la transaction.
:::

::: {.indice titre="4, un fait en retard écrase le présent"}
Cherchez le fait commencé **avant** ce jour, et la date du **suivant**. Le nouveau se glisse entre les deux.
:::
