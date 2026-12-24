# Interprétation de l'énoncé

Trois briques sont indépendantes : le tokeniseur, l'attention et l'échantillonneur. Un même contrat JSON les relie, pour que les mêmes tests jugent tous les langages. Le mini-GPT les assemble ensuite.

Deux règles semblent des détails et décident de tout :

- « *à égalité, la plus petite paire* » : sans cette règle, deux programmes justes donneraient deux vocabulaires différents ;
- « *il reste toujours au moins un candidat* » : sans elle, un `top_p` très petit donnerait une liste vide.

# Démarche

1. Écrire `fusionner` et l'essayer sur « aaaaa », avant toute autre fonction.
2. Vérifier l'aller-retour texte, jetons, texte.
3. Faire le calcul d'attention sur papier, puis en code.
4. Assembler le mini-GPT seulement quand les tests passent.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Recompter toutes les paires à chaque fusion | simple, facile à vérifier | lente sur un grand corpus |
| Mettre à jour les comptes autour de chaque fusion | rapide | beaucoup de cas limites |
| Appeler une bibliothèque | rapide et éprouvée | on n'apprend rien ici |

# Architecture retenue

La première. Sur 41 721 octets, elle suffit largement. Des fonctions pures, sans état, plus un petit aiguillage qui lit la commande. En production, on utilise une bibliothèque comme Tokenizers.

# Implémentation

## Le tokeniseur

```{include="examples/04/solution/python3/mini.py" lignes="20-31"}
```

La clé du tri contient deux éléments : le nombre d'apparitions en négatif, puis la paire. La plus fréquente gagne, et la plus petite départage.

## L'attention

```{include="examples/04/solution/python3/mini.py" lignes="48-60"}
```

Moins l'infini dans le softmax donne exactement 0. C'est plus sûr que multiplier les poids par 0 *après* le softmax : la somme ne vaudrait plus 1.

## L'échantillonneur

```{include="examples/04/solution/python3/mini.py" lignes="63-77"}
```

`tirer` se termine par une ligne inattendue. Les arrondis peuvent laisser un total de 0,99995. Si le hasard vaut 0,99996, aucun jeton n'est atteint : on rend le dernier dont la probabilité n'est pas nulle.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Avancer d'une position après une fusion | `paires_qui_se_chevauchent` |
| Découper en lettres au lieu d'octets | `aller_retour_sur_un_texte_jamais_vu` |
| Diviser par une température nulle | `temperature_nulle` |
| Exponentielle qui déborde | `grands_scores` |
| Exclure le jeton qui fait atteindre `top_p` | `top_k_puis_top_p` |
| Masquer les lignes au lieu des colonnes | `le_futur_ne_change_pas_le_passe` |

## Le mini-GPT

```{include="examples/04/mini-gpt/gpt.py" lignes="19-30"}
```

C'est le même calcul que sur papier. Il traite seulement plusieurs textes et plusieurs têtes à la fois. La meilleure vérification consiste à modifier un jeton et à observer que rien ne bouge avant lui :

```{include="examples/04/mini-gpt/test_gpt.py" lignes="11-19"}
```

**Quand arrêter ?** La perte sur le texte jamais vu vaut 4,35 au pas 200, 4,77 au pas 400 et 5,76 au pas 600. Des trois mesures, la meilleure est la première. Le bon arrêt se trouve quelque part entre 0 et 400 : mesurez plus souvent pour le préciser.

**Retirer une pièce.** `ablation.py` entraîne trois variantes pendant 200 pas :

| Variante | Texte appris | Texte jamais vu |
|------------|------|------|
| Modèle complet | 3,60 | 4,35 |
| Sans positions | 2,99 | 4,49 |
| Sans raccourcis | 5,36 | 5,37 |

Sans raccourcis, le modèle apprend à peine : le résultat est net. Sans positions, la surprise est double. Il retient *mieux* le texte appris, et fait un peu moins bien sur le texte neuf. Deux explications possibles, non vérifiées : le masque donne déjà un indice sur l'ordre, puisque chaque jeton voit un nombre différent de voisins ; et des positions apprises demandent du temps. Un seul tirage ne permet pas de trancher. Un bon compte rendu le dit, puis propose de recommencer avec d'autres graines.

**Réponses à la découverte**, avec `o200k_base` :

- « serveur » et « Serveur » prennent deux jetons, différents. «  serveur » avec une espace n'en prend qu'un : c'est la forme la plus fréquente dans un texte.
- « quincaillerie » en demande quatre : `qu`, `inca`, `iller`, `ie`. « chrysanthème » en demande cinq.
- 1234567890 devient `123`, `456`, `789`, `0`. Les groupes partent de la gauche, alors qu'une addition se pose à partir de la droite.
- Vingt lignes du mini-GPT : 0,30 jeton par caractère. Vingt lignes de la préface des *Fables* : 0,28.

# Différences entre langages

**Rust : une table de hachage sans ordre stable.** L'ordre d'une `HashMap` change à chaque exécution. Sans règle d'égalité, le vocabulaire changerait aussi :

```{include="examples/04/solution/rust/src/main.rs" lignes="45-51"}
```

**C++ : le type `char` est souvent signé.** « é » commence par l'octet 195, qui deviendrait −61, donc un indice hors de la table :

```{include="examples/04/solution/cpp23/mini.cpp" lignes="20-23"}
```

La table se lit avec `at()`, qui vérifie l'indice, et non avec `[]`.

**Python : le plus court, mais le plus lent** pour ces boucles. Les bibliothèques de tokenisation écrivent leur cœur en Rust.

**C : pas de dictionnaire.** On trie toutes les paires. Les identiques se suivent, il reste à mesurer la plus longue série. À égalité, la première rencontrée est aussi la plus petite :

```{include="examples/04/solution/c/mini.c" lignes="143-159"}
```

La mémoire vient d'une **réserve** : tout ce qui est alloué est chaîné, puis libéré d'un coup à la sortie. Pour un programme qui traite une seule demande, c'est plus sûr que vingt `free`.

**Go : l'ordre d'une `map` change à chaque parcours**, comme en Rust. En revanche, un tableau de taille fixe, `[2]int`, peut servir de clé.

**Node.js : un tableau ne peut pas servir de clé.** Deux tableaux `[1, 2]` sont deux objets différents. La paire devient donc un seul nombre. Autre piège : un indice hors du tableau rend `undefined`, puis `NaN`, sans un mot.

| | Compter les paires | Indice invalide |
|------|-------------|-------------|
| Python | `Counter` | exception |
| Rust | `HashMap`, sans ordre stable | `Option` à traiter |
| C++23 | `std::map`, déjà triée | `at()` lève une exception |
| Go | `map`, sans ordre stable | arrêt brutal, à contrôler avant |
| Node.js | `Map`, clé numérique | `undefined`, silencieux |
| C | tri, puis séries | lecture hors limites, à contrôler avant |

# Tests et résultats

Les 13 tests communs passent dans les six langages. Le C et le C++ sont compilés avec AddressSanitizer et UBSan. Le mini-GPT, le cache et le workflow ont leurs propres tests, exécutés dans l'image `ia` avec le modèle réel.

# Améliorations possibles

- Compter les paires de façon incrémentale, et mesurer le gain.
- Remplacer les positions apprises par RoPE dans le mini-GPT.
- Lui ajouter un KV cache, et vérifier que le texte ne change pas.
- Entraîner sur un corpus dix fois plus grand : le surapprentissage recule-t-il ?
