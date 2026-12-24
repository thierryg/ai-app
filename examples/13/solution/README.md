# Interprétation de l'énoncé

Le piège de cet atelier est de réussir la première heure. Une boucle de quinze lignes répare déjà le cache. Tout le reste de l'énoncé parle de ce qui se passe quand le modèle se trompe : c'est là qu'est le travail.

Une phrase résume le contrat : **le modèle propose, le programme dispose.**

# Démarche

1. Réparer à la main, avec `curl`. On découvre que « commande de démarrage envoyée » n'est pas une preuve.
2. La boucle, avec un outil, puis tous.
3. Le budget de tours, **avant** le premier essai avec un vrai modèle.
4. Le journal, puis le contrôle de fin, qui le relit.
5. Les autres freins, un test à la fois.
6. Les modes `plan` et `critique`, qui n'ajoutent qu'un appel chacun.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Une boucle et des variables locales | courte | la reprise et les tests deviennent difficiles |
| Une machine à états dans un objet | un état, un nom, un test | un peu plus de code |
| Un framework | reprise et traces fournies | règles de fin et budgets à vérifier |

# Architecture retenue

Un objet `Mission` porte tout ce qui change : historique, journal, compteurs, services à vérifier. Une seule exception, `Arret`, sort de n'importe quel endroit avec l'état final. Le programme n'a donc qu'une seule sortie, et chaque arrêt a une raison écrite.

# Implémentation

## Contrôler avant de dépenser

```{include="examples/13/solution/python3/agent.py" lignes="50-57"}
```

Les trois limites sont lues ensemble, juste avant l'appel. La planification et la critique passent par la même porte : elles ne peuvent pas échapper au budget.

## Agir, et se méfier

```{include="examples/13/solution/python3/agent.py" lignes="89-100"}
```

Un service réparé entre dans `a_verifier`. Seule une lecture ultérieure l'en retire. Une réparation **ratée** y entre aussi : le modèle ne pourra pas annoncer un succès après un échec.

## Refuser une fin

```{include="examples/13/solution/python3/agent.py" lignes="103-110"}
```

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|-----------|---------------|
| Fin crue sur parole | `succes_sans_verification_refuse` |
| Ancienne lecture prise pour une preuve | `lecture_avant_reparation_ne_prouve_rien` |
| Échec d'outil oublié | `succes_annonce_apres_un_echec` |
| Texte pris pour une fin | `du_texte_n_est_pas_une_fin` |
| Budget contrôlé trop tard | `budget_de_jetons` |
| Attente prise pour une boucle | `relire_apres_un_changement_n_est_pas_une_boucle` |
| Progrès pris pour une boucle | `relire_apres_une_reparation_ailleurs` |
| Champ `effet` envoyé au modèle | `ce_que_lit_le_modele` |

# Différences entre langages

**Python : une exception pour sortir.** `Arret` traverse toutes les fonctions. Attention à l'ordre des `except` : une panne réseau est une `OSError`, pas un arrêt voulu.

**Go : pas d'exception.** L'arrêt est une valeur `error`, rendue par chaque fonction. Le type `arret` porte l'état. C'est plus long, et chaque sortie se voit.

**Rust : l'opérateur `?`.** Un `Resultat` rend soit la valeur, soit `Arret`. Le compilateur refuse un arrêt ignoré.

```{include="examples/13/solution/rust/src/main.rs" lignes="149-153"}
```

**Java : des clés de table typées.** Un `record` à quatre champs sert de clé pour compter les répétitions. L'égalité est fournie, sans erreur possible.

**C++23 : le même besoin, avec `std::tuple`.** `std::map` sait comparer deux n-uplets. Aucune fonction de hachage à écrire.

**Node.js : pas de clé composée.** Une `Map` compare les tableaux par identité. On passe donc par `JSON.stringify`.

**C : un état dans la structure.** Sans exception, `m->etat` reste nul tant que la mission continue. Chaque fonction le regarde avant de poursuivre, et une seule sortie libère toute la mémoire. AddressSanitizer le vérifie à chaque test.

# Tests et résultats

Les 21 tests communs passent dans les sept langages. Le modèle y récite un scénario ; le monde simulé, lui, est le vrai.

| Langage | Lignes | Bibliothèques ajoutées |
|----|---|-----|
| Node.js | 159 | aucune |
| Python | 179 | aucune |
| C++23 | 251 | libcurl, nlohmann/json |
| Rust | 274 | voir `Cargo.toml` |
| Java | 313 | voir le `Makefile` |
| Go | 426 | aucune |
| C | 489 | libcurl, cJSON |

Pour le comportement avec un vrai modèle, voyez le tableau des architectures dans le cours : dix missions, 7 réussies avec Qwen3.5 4B, 2 avec le 2B, 24 tours au plus.

# Améliorations possibles

- Un outil `diagnostiquer` qui rend état, journal et dépendances en une fois : moins de tours.
- Essayer le script fixe d'abord, et n'appeler l'agent que s'il échoue.
- Demander une validation humaine avant toute réparation d'un service sensible.
- Écrire le journal sur disque à chaque ligne, pour reprendre après une coupure (chapitre 20).
- Mesurer cinq passages par mission, pour connaître la régularité.
