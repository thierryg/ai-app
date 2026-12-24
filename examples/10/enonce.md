# Contexte

Le support veut interroger ses procédures. On vous remet un dossier : dix documents propres et dix qui ne le sont pas. Vous écrivez l'ingestion, et vous devez pouvoir la relancer sans crainte.

# Objectifs

- Transformer des fichiers en fragments reliés à leur source.
- Réparer ce qui peut l'être, refuser le reste avec un motif.
- Obtenir deux fois le même résultat, à l'octet près.
- Suivre des dépôts au fil de l'eau, même rejoués ou en désordre.

# Prérequis

- Mini-labs du chapitre 10 terminés.
- Un langage au choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js, Python et Java.
- Aucun modèle, aucun courtier : les messages arrivent sur l'entrée standard.

# Architecture de départ

- Les documents : `examples/10/donnees/propres` et `examples/10/donnees/imparfaits`.
- Votre travail : `examples/10/travail/<langage>/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

| Commande | Effet |
|---------------|---------------|
| `ingerer dossier SORTIE ENTRÉE…` | ingère un ou plusieurs dossiers |
| `ingerer messages SORTIE` | un message JSON par ligne |

La sortie contient quatre éléments, triés par source :

| Fichier | Une ligne par | Champs |
|----------|------|-------------------|
| `documents.jsonl` | document gardé | `source`, `empreinte`, `chaine`, `corrections`, `titre`, `date`, `equipe`, `mots`, `fragments` |
| `fragments.jsonl` | fragment | `id`, `source`, `empreinte`, `chaine`, `titre`, `debut`, `fin`, `mots`, `date`, `equipe`, `texte` |
| `quarantaine.jsonl` | document refusé | `source`, `empreinte`, `motif`, `detail` |
| `textes/` | | le texte nettoyé de chaque document gardé |

**Règles.**

1. `empreinte` : SHA-256 des octets d'origine.
2. Décodage : UTF-8 strict, sinon Windows-1252. Le double encodage est réparé.
3. Nettoyage : NFC, fins de ligne simples, espaces ordinaires, aucun caractère invisible.
4. Les métadonnées sont entre deux lignes `---`, ou dans les balises `meta` d'une page HTML.
5. Motifs, dans cet ordre : `vide`, `format`, `illisible`, `trop_court` (moins de 20 mots), `secret`.
6. Doublons : suites de cinq mots, seuil 0,8. Le plus récent gagne, puis le nom le plus court.
7. Découpage : jamais à travers un titre, blocs entiers, `MOTS_MAX` mots (120 par défaut).
8. `titre` : chemin des titres, séparés par ` > `.
9. `id` : 16 premiers caractères du SHA-256 de `source`, `titre`, `rang` et `texte`, séparés par un retour à la ligne.

**Messages.** Champs : `id`, `source`, `version` (entier), `action` (`depot` ou `suppression`), `contenu` en base64. Chaque message reçoit une réponse : `ingere`, `quarantaine`, `supprime`, `ancien`, `deja_vu` ou `invalide`.

# Travail demandé

## Découverte

**45 minutes : ingérer dix documents propres.**

1. Lisez un fichier, séparez métadonnées et texte, calculez l'empreinte.
2. Découpez aux titres, puis par blocs.
3. Vérifiez à la main : les lignes `debut` à `fin` redonnent-elles le fragment ?

## Application

**45 minutes : traiter le corpus imparfait.**

1. Ajoutez le décodage, puis la normalisation.
2. Extrayez la page HTML sans ses menus.
3. Notez chaque correction appliquée.

**45 minutes : contrôles de qualité et quarantaine.**

1. Ajoutez les cinq motifs, dans l'ordre.
2. Écartez les doublons. Lequel gardez-vous, et pourquoi ?
3. Cherchez le secret dans *tous* vos fichiers de sortie.

## Approfondissement

**45 minutes : ingestion au fil de l'eau par messages.**

1. Gardez la dernière version de chaque source.
2. Rejouez, mélangez, supprimez. Comparez avec une ingestion par lot.
3. Arrêtez le programme au milieu, relancez. Que manque-t-il ?

# Critères de réussite

- Les 27 tests communs passent.
- Deux exécutions donnent des fichiers identiques.
- Aucun document ne disparaît sans motif.
- Un fragment pris au hasard se retrouve dans son fichier d'origine.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 10 --langage python3
```

# Durée par étape

| Étape | Durée |
|--------|------|
| Découverte | 45 min |
| Application, corpus imparfait | 45 min |
| Application, qualité | 45 min |
| Approfondissement | 45 min |

# Indices

::: {.indice titre="1, un texte correct est abîmé par ma réparation"}
Le chemin inverse doit être strict aux deux étapes : encoder en Windows-1252, puis décoder en UTF-8. Si l'une échoue, gardez le texte.
:::

::: {.indice titre="2, l'ordre des messages change le résultat"}
Ne modifiez pas la sortie message par message. Gardez l'état des sources, puis recalculez tout avec la fonction de l'ingestion par lot.
:::

::: {.indice titre="3, un commentaire devient un titre"}
Repérez les blocs entre deux lignes de trois accents graves *avant* de chercher les titres.
:::
