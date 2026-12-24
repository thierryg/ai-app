# Contexte

Vous utilisez des modèles de langage tous les jours. Dans cet atelier, vous en construisez un. Il sera minuscule, et chaque pièce sera la vôtre.

# Objectifs

- Explorer un tokeniseur existant et en repérer les pièges.
- Écrire un tokeniseur BPE et l'entraîner.
- Écrire une tête d'attention masquée et un échantillonneur.
- Assembler un mini-GPT, l'entraîner et le faire écrire.

# Prérequis

- Les trois mini-labs du chapitre 04.
- L'image `ia`, construite par `make images`. Un langage au choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js et Python. Le mini-GPT, lui, s'écrit en Python.

# Architecture de départ

Votre travail se place dans `examples/04/travail/`. Le corpus est `examples/04/donnees/fables.txt` : les premières fables de La Fontaine, dans le domaine public.

# Contrat d'entrée et de sortie

Votre programme lit **une** demande en JSON sur l'entrée standard et affiche **une** réponse en JSON.

| `commande` | Champs reçus | Champ rendu |
|------|------------|--------|
| `entrainer` | `texte`, `nombre` | `fusions` : liste de paires |
| `encoder` | `texte`, `fusions` | `jetons` |
| `decoder` | `jetons`, `fusions` | `octets` |
| `attention` | `q`, `k`, `v`, `masque` | `poids` et `sortie` |
| `distribution` | `scores`, `temperature`, `top_k`, `top_p` | `probabilites` |
| `tirer` | `probabilites`, `hasard` | `jeton` |

**Règles du tokeniseur.**

1. On part des octets UTF-8, numérotés de 0 à 255. La première fusion crée le numéro 256, la suivante 257, etc.
2. On fusionne la paire la plus fréquente. À égalité, la plus petite, en comparant le premier numéro puis le second.
3. On compte toutes les paires voisines, même celles qui se chevauchent. On fusionne ensuite de gauche à droite.
4. On s'arrête quand aucune paire n'apparaît deux fois.

**Règles de l'échantillonneur.**

1. `temperature` à 0 : tout au meilleur score, le plus petit indice en cas d'égalité.
2. Dans l'ordre : température, puis `top_k` (0 veut dire désactivé), puis `top_p` sur la distribution restante.
3. Il reste toujours au moins un candidat, et la somme vaut 1.
4. `tirer` rend le premier jeton dont le total cumulé dépasse `hasard`, un nombre de 0 inclus à 1 exclu.

Une demande invalide termine le programme avec le code 1 et un message sur l'erreur standard, sans rien écrire sur la sortie.

# Travail demandé

## Découverte

**45 minutes : explorer un tokeniseur existant.**

1. Avec `tiktoken`, comparez « serveur », « Serveur » et «  serveur » précédé d'une espace. Combien de numéros différents ?
2. Trouvez un mot français courant d'au moins quatre jetons.
3. Écrivez un nombre de dix chiffres. Comment est-il découpé ? Que cela suggère-t-il pour le calcul mental du modèle ?
4. Comparez 20 lignes de code et 20 lignes de prose, en jetons par caractère.

## Application

**45 minutes : BPE.**

1. Écrivez `fusionner`, puis `entrainer`, `encoder` et `decoder`.
2. Entraînez 256 fusions sur les fables. Affichez les vingt premières sous forme de texte. Lesquelles sont des mots ?
3. Encodez un texte contenant un emoji et du japonais. L'aller-retour est-il exact ?

**45 minutes : attention et échantillonnage.**

1. Écrivez `softmax`. Essayez-le avec les scores 1000 et 1000.
2. Écrivez `attention`. Retrouvez les nombres du cours.
3. Écrivez `distribution`, puis `tirer`.

## Approfondissement

**45 minutes : le mini-GPT.** Partez de votre propre `mini.py`, puis complétez un modèle en PyTorch.

1. Écrivez la classe `Attention`, à plusieurs têtes. Vérifiez qu'un changement du jeton 7 ne modifie aucune sortie avant lui.
2. Assemblez deux ou trois blocs. Vérifiez la perte de départ : ln(512) ≈ 6,24.
3. Entraînez 600 pas. Tracez la perte sur le texte appris et sur le texte jamais vu. Quand faut-il arrêter ?
4. Faites écrire votre modèle à trois températures.
5. Retirez les positions, puis les raccourcis. Que devient la perte ? Prédisez avant de lancer.

# Critères de réussite

- Les 13 tests communs passent.
- Un jeton futur ne change jamais une sortie passée.
- La perte de départ est proche de ln(vocabulaire), et vous savez expliquer pourquoi.
- Vous désignez le pas où commence le surapprentissage.

# Commande de test

```bash
SOLUTION=$PWD/examples/04/travail/mini \
  python3 -m unittest discover -s examples/04/tests -v
```

Votre dossier contient un `Makefile` avec les cibles `construire`, `commande` et `executer`, comme aux chapitres précédents.

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte : un tokeniseur existant | 45 min |
| Application : BPE | 45 min |
| Application : attention et échantillonnage | 45 min |
| Approfondissement : le mini-GPT | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Dans `fusionner`, avancez de deux positions après une fusion. Vérifiez à la main le cas « aaaaa ».
:::

::: {.indice titre="deuxième niveau"}
Le softmax de deux scores de 1000 déborde. Soustraire le plus grand score à tous ne change pas le résultat : essayez sur papier.
:::

::: {.indice titre="troisième niveau"}
Pour encoder un texte nouveau, ne recomptez pas les paires. Rejouez les fusions apprises, dans leur ordre.
:::
