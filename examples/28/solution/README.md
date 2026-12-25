# Interprétation de l'énoncé

La demande semble porter sur les prompts. Le vrai besoin est ailleurs : pouvoir **revenir**, et pouvoir **expliquer**. Le relais est donc bâti autour de deux objets : une version qui ne change jamais, et un journal que l'on ne réécrit jamais.

# Démarche

1. Écrire l'empreinte d'une version, et refuser au démarrage tout fichier modifié.
2. Construire la demande dans **une seule** fonction, utilisée pour répondre et pour rejouer.
3. Ajouter les gardes, dans l'ordre du moins cher au plus cher.
4. Répartir, compter, comparer, revenir.
5. Seulement ensuite, les outils autour.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Prompts dans le code | rien à construire | un déploiement pour une virgule, l'index oublié |
| Registre de prompts | l'équipe métier est autonome | le prompt voyage sans son index |
| **Version scellée et relais** | tout se rejoue | un fichier par version, avec l'index dedans |
| Plateforme complète | tableaux, juges, comptes | un service de plus, et ses propres versions |

# Architecture retenue

La version contient l'index **en entier**. Pour 108 passages, c'est 40 Ko. Pour un million, ce serait absurde : on y mettrait l'empreinte de l'index, et l'index resterait dans une base qui sait garder ses anciennes versions. Le principe ne change pas.

# Implémentation

Une seule fonction construit la demande. C'est elle qui rend le rejeu possible :

```{include="examples/28/solution/python3/relais.py" lignes="110-115"}
```

L'état s'écrit à côté, puis prend la place de l'ancien d'un seul geste. Une coupure de courant laisse l'ancien ou le nouveau, jamais une moitié :

```{include="examples/28/solution/python3/relais.py" lignes="80-82"}
```

**Un choix discutable** : les avis restent en mémoire. Un redémarrage les oublie, et une trace pourrait être notée deux fois. En production, ils auraient leur propre journal.

# Différences entre langages

| Langage | Ce qu'il faut savoir |
|---|----------|
| Python 3 | `str.lower()` toucherait les accents : minuscules à la main |
| Node.js | un caractère peut occuper deux unités : `[...question]` compte les vrais caractères |
| Go | `json.Marshal` écrit `<` sous forme échappée. Sans effet pour qui relit du JSON, gênant pour qui compare des textes |
| Rust | un ordre refusé et une panne de disque sont deux erreurs différentes : le compilateur oblige à choisir |
| C | recherche et découpage sans rien allouer : on avance dans le texte. Le plus long des six, et de loin |
| C++23 | `nlohmann::json` se compare à un texte dans un sens, pas toujours dans l'autre. `std::ranges::fold_left` écrit l'empreinte |

# Tests et résultats

Vingt-sept tests communs, passés par les six versions, C et C++ sous AddressSanitizer et UBSan.

Cinquante-six défauts ont été glissés exprès dans la version Python : une comparaison inversée, un compteur oublié, une garde trop large. Les tests en voyaient d'abord quarante-quatre. Trois tests et quelques cas de plus ont été écrits. Ils en voient maintenant cinquante-cinq, et le dernier ne change aucun résultat.

**Ce que les tests ne prouvent pas.** Le fournisseur est simulé, et répond toujours. Le relais traite une question à la fois : plusieurs copies du programme compteraient chacune de leur côté, et l'état devrait vivre dans une base.

# Améliorations possibles

- **Un seuil pour les défauts graves** : arrêt au premier cas, sans attendre cent questions.
- **Signer les versions** (chapitre 23) : l'empreinte dit « non modifié », pas « approuvé ».
- **Un canari de l'ombre** : la nouvelle version répond aussi, mais personne ne voit sa réponse. On compare sans risque, au double du prix.
- **Des compteurs par type de question** : une moyenne cache un groupe oublié, comme au chapitre 26.
