# Interprétation de l'énoncé

L'atelier comporte deux parties qui se répondent. Le **pipeline** empêche une mauvaise version d'arriver. Le **juge** décide si une version arrivée peut rester.

Deux phrases demandent une lecture attentive :

- « *même si toutes les requêtes manquantes réussissaient* » : on peut condamner tôt, mais jamais acquitter tôt.
- « *une valeur exactement égale à une limite est acceptée* » : toutes les comparaisons sont strictes.

# Démarche

1. Publier le pipeline de départ, et lire son journal en entier au moins une fois.
2. Ajouter une tâche à la fois, et publier après chaque ajout.
3. Provoquer l'échec de chaque contrôle. Un contrôle jamais vu en rouge n'est pas prouvé.
4. Écrire le juge à part, avec ses tests, avant de le brancher.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Tout dans le YAML | un seul fichier | impossible à essayer sur un poste |
| Scripts appelés par le pipeline | testables, indépendants de la forge | un fichier de plus |
| Outil spécialisé, comme Argo Rollouts | éprouvé, riche | exige Kubernetes, voir chapitre 25 |

# Architecture retenue

Des scripts. `deployer.py` agit sur Docker et mesure. Le juge ne fait que calculer : il ne connaît ni Docker, ni le réseau. C'est l'architecture hexagonale du chapitre 02, à petite échelle. Un calcul pur se teste en quelques millisecondes.

# Implémentation

## Le pipeline

La solution complète est `fil-rouge/livraison/.forgejo/workflows/livraison.yaml`. Deux passages concentrent les erreurs.

**Transmettre l'empreinte.** La tâche déclare une sortie, l'étape l'écrit, la tâche suivante la lit :

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="37-38"}
```

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="53-58"}
```

Si `id: publier` manque, l'empreinte est vide, sans aucun message d'erreur. L'échec apparaît une tâche plus loin.

**Transmettre un secret.** Par `env`, puis par l'entrée standard :

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="42-44"}
```

## Le juge

```{include="examples/03/solution/python3/juge.py" lignes="28-40"}
```

**La règle 1, à la main.** Limite : 10 pour mille. Minimum : 100 requêtes.

- 1 échec sur 20 : 1 × 1 000 = 1 000. Limite : 10 × max(20, 100) = 1 000. Pas de dépassement : on **attend**.
- 2 échecs sur 20 : 2 000 dépasse 1 000. Même avec 80 réussites de suite, on finirait à 2 %. On **revient** tout de suite.

Cette règle protège les utilisateurs : inutile d'en sacrifier 80 de plus pour confirmer une certitude.

**Pas de division.** `2 / 200` ne se représente pas exactement en binaire. En comparant deux produits d'entiers, la limite exacte reste exacte, dans tous les langages.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Refuser pour un seul échec sur vingt | `un_echec_sur_vingt_ne_condamne_pas` |
| Attendre alors que la limite est perdue | `retour_immediat_si_limite_perdue` |
| Juger la lenteur sur dix requêtes | `la_lenteur_ne_se_juge_pas_sur_peu` |
| Diviser par zéro sans aucune requête | `aucune_requete` |
| Accepter un champ absent comme un zéro | `entrees_invalides` |

## Brancher le juge

Sur « attendre », on envoie d'autres requêtes et l'on **cumule** les mesures. Repartir de zéro ferait attendre sans fin. Le p95 ne se cumule pas par une moyenne : il faut garder toutes les durées et le recalculer.

Après cinq attentes, la réponse prudente est de **revenir**. Une version que l'on ne parvient pas à juger n'a pas prouvé qu'elle méritait de rester.

# Différences entre langages

L'atelier existe en six langages. Le calcul est le même partout. Ce qui change, c'est la façon de refuser une mauvaise mesure.

**Go : l'absence se confond avec zéro.** Un champ JSON manquant laisse un `int64` à 0. « Aucun échec mesuré » deviendrait « zéro échec ». Les pointeurs distinguent les deux :

```{include="examples/03/solution/golang/main.go" lignes="18-21"}
```

**Python : un booléen est un entier.** `isinstance(True, int)` est vrai. La solution compare donc `type(valeur)`.

**Node.js : un seul type de nombre.** `100.5` et `100` ont le même type. `Number.isSafeInteger` refuse les décimales, et les entiers trop grands pour être exacts.

**Rust : le type refuse à votre place.** Un champ absent, nul ou décimal ne peut pas devenir un `i64`. La lecture échoue avant la première ligne de métier.

**C++23 : l'erreur est dans le type de retour.** `std::expected<Entree, std::string>` contient soit les mesures, soit la raison du refus :

```{include="examples/03/solution/cpp23/juge.cpp" lignes="32-42"}
```

**C : tout nombre JSON est un `double`.** cJSON ne distingue pas `100` de `100.0`. La solution refuse les décimales, et les entiers au-delà de 2^53, qui ne sont plus exacts.

| | Champ absent | Entier trop grand | À livrer |
|------|-------------|-------------|-------|
| Python | exception | sans limite | source et interpréteur |
| Go | valeur zéro, silencieuse | débordement silencieux | un exécutable |
| Node.js | `undefined`, silencieux | perte de précision | source et Node.js |
| Rust | erreur à la lecture | `i128`, sinon arrêt en mode débogage | un exécutable |
| C++23 | exception de `at()` | `__int128`, sinon comportement indéfini | un exécutable |
| C | pointeur nul, à tester | `__int128`, sinon comportement indéfini | un exécutable |

# Tests et résultats

Les 12 tests communs passent dans les six langages. Le C et le C++ sont compilés avec AddressSanitizer et UBSan. L'usine a traité dix-neuf exécutions pendant la préparation du chapitre, mini-labs compris. Le relevé est dans `examples/03/donnees/executions.json`, échecs compris.

# Améliorations possibles

- Comparer la candidate à la version en place par un test statistique, au lieu d'un seuil fixe.
- Mesurer de vraies demandes d'utilisateurs, et pas seulement des sondes.
- Ajouter un critère de qualité des réponses, indispensable pour un LLM : chapitres 21 et 28.
- Ajouter la recherche de vulnérabilités dans l'image, avec Grype ou Trivy.
