# Interprétation de l'énoncé

Le mot important est **« mesurez »**. Écrire les cinq étapes d'un coup donne un programme qui marche, et aucune idée de ce qui le fait marcher. Le champ `etape` sert à cela : une seule base de code, six comportements, et un tableau qui compare.

Le second mot important est **« vérifie »**. Le contrôle des citations est du code ordinaire. Il ne demande rien au modèle.

# Démarche

1. L'étape 0, avec un seul appel à la recherche et un seul au modèle.
2. `verifier`, écrite et testée sans réseau.
3. Les étapes 1 à 3 : trois réglages du service, rien d'autre.
4. La fusion à tour de rôle, sur des listes inventées.
5. La réécriture, puis la correction.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Une chaîne fixe, avec des étapes activables | mesurable, durée bornée | nombre de recherches limité |
| Un agent qui appelle la recherche | s'adapte à la question | coût et durée variables, tests difficiles |
| Un framework | peu de code | contrôle caché, dépendance |

# Architecture retenue

La chaîne fixe. Elle fait au plus quatre appels au modèle et quatre recherches. On sait ce qu'elle coûte dans le pire cas.

# Implémentation

## Fusionner à tour de rôle

```{include="examples/12/solution/python3/rag.py" lignes="78-83"}
```

La limite grandit avec le nombre de recherches : deux passages de plus par question supplémentaire. Sans elle, trois recherches donneraient quinze passages, et un message trois fois plus long.

## Garder la question d'origine

```{include="examples/12/solution/python3/rag.py" lignes="115-119"}
```

`dict.fromkeys` retire les doublons en gardant l'ordre. Le petit modèle propose souvent deux fois la même recherche.

## Corriger une fois

```{include="examples/12/solution/python3/rag.py" lignes="136-144"}
```

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|-----------|---------------|
| Consigne et passages dans le même message | `ce_que_lit_le_modele` |
| Clé du modèle envoyée à la recherche | `chacun_son_secret` |
| Numéro 0 accepté, donc dernier passage | `citations_fausses_retirees` |
| Extrait vide accepté | `citations_fausses_retirees` |
| Listes mises bout à bout | `une_recherche_par_information` |
| Question d'origine perdue | `la_question_d_origine_reste` |
| Corrections sans fin | `une_seule_correction` |
| Arrêt à la première panne | `pannes` |

# Différences entre langages

**Python : l'indice négatif.** `passages[-1]` existe : c'est le dernier. Un numéro 0 annoncé par le modèle passerait pour valable. On cherche donc dans la liste des numéros possibles.

**Node.js : hors limites sans erreur.** `textes[8]` rend `undefined`, sans prévenir. L'opérateur `?.` transforme ce cas en « non ». Autre surprise : `fetch` ne considère pas un code 500 comme un échec. Il faut lire `ok`.

```{include="examples/12/solution/nodejs/rag.mjs" lignes="39-40"}
```

**Go : absent n'est pas vide.** Une question absente et une question vide donnent toutes deux `""`. Un pointeur les distingue :

```{include="examples/12/solution/golang/main.go" lignes="45-49"}
```

Autre détail : une tranche `nil` devient `null` en JSON, là où le contrat attend `[]`. Et la bibliothèque standard de Go ne fait pas la normalisation Unicode NFKC : les deux autres versions l'appliquent, pas celle-ci. Sur notre corpus, rien ne change. Sur des textes extraits de PDF, ajoutez `golang.org/x/text`.

**C, C++23 et Rust : même limite que Go** pour la normalisation NFKC. Pour les minuscules, `to_lowercase` de Rust connaît toutes les langues. En C et en C++, `tolower` ne voit que des octets, et « É » en occupe deux : une fonction traite les lettres du français.

**C : assembler un texte sans compter.** `open_memstream` ouvre un fichier qui vit en mémoire et grandit tout seul. On y écrit avec `fprintf`. Aucune taille à calculer, donc aucune à se tromper.

# Tests et résultats

Les 21 tests communs passent dans les six langages. Le faux modèle récite un scénario, et le faux service de recherche note chaque demande.

Mesures du 24 décembre 2026, modèle Qwen3.5 4B en 4 bits, solution Python :

| Étape | Justes, 54 questions | Justes, 20 en réserve | Durée médiane |
|----|---|---|---|
| 0 | 36 | 17 | 9,2 s |
| 1 | 43 | 18 | 7,9 s |
| 2 | 42 | 19 | 7,7 s |
| 3 | 47 | 19 | 15,6 s |
| 4 | 48 | 20 | 27,1 s |
| 5 | 48 | 20 | 30,7 s |

Notre choix pour ce corpus : **l'étape 3 par défaut**, et l'étape 4 dès que la question contient deux demandes ou suit une conversation. Une autre réponse est acceptable, si elle s'appuie sur votre tableau.

# Améliorations possibles

- Ne réécrire que si la question est longue, double, ou suit une conversation.
- Lancer les recherches en parallèle : c'est le reranking sur processeur qui fait attendre.
- Garder les réponses « partielles » dans une file, relue chaque semaine : ce sont les manques de votre documentation.
- Remplacer la correction unique par un agent, avec un budget (chapitre 13).
