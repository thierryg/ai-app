# Interprétation de l'énoncé

« On ne vous demande pas de l'adapter coûte que coûte. » La demande porte sur une **décision**. L'entraînement est un moyen de la prendre. Un compte rendu qui recommande une autre méthode, avec des mesures, est une réussite.

# Démarche

1. Mesurer avant d'agir : le modèle nu, une bonne consigne, une méthode sans IA.
2. Trier les données, et couper par tournure.
3. Un premier entraînement court, pour voir si quelque chose bouge.
4. Changer **une** chose à la fois, sur la validation, avec plusieurs graines.
5. Mesurer ce que l'on ne voulait pas changer.
6. Ouvrir le test une fois, pour toutes les méthodes.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Expressions régulières | exactes, instantanées, lisibles | une par tournure, à écrire pour toujours |
| Voisin le plus proche | aucun entraînement, on ajoute une ligne | cible à extraire autrement |
| Grand modèle et consigne | prêt en une heure | une carte graphique, ou un service extérieur |
| **Petit modèle adapté** | tourne partout, vite | des exemples, un entraînement, un suivi |

# Architecture retenue

Le petit modèle adapté, derrière un programme qui vérifie. Ce n'est pas la réponse universelle : c'est celle que l'atelier apprend à construire, et à remettre en cause.

Le tri des données est un programme à part, sans modèle. Il se teste seul, il tourne dans une CI, et il reste utile quand on change de modèle.

# Implémentation

Le tri annonce la première raison, et ne garde aucune trace d'une ligne refusée :

```{include="examples/27/solution/python3/trier.py" lignes="75-85"}
```

**Un choix discutable** : en cas de contradiction, le premier arrivé gagne. Si c'est lui qui se trompe, toutes les bonnes lignes suivantes sont refusées. Le compte `contradiction` monte alors d'un coup : c'est le signal pour ouvrir le fichier. Voter à la majorité serait mieux, et demanderait de lire tout le fichier avant de répondre.

# Différences entre langages

| Langage | Ce qu'il faut savoir |
|---|----------|
| Python 3 | `str.lower()` touche les accents : on ne passe en minuscules que A à Z, comme partout |
| Node.js | `readline` coupe aussi sur U+2028, selon la version. Un test l'a montré : on découpe donc soi-même. `Math.imul` pour l'empreinte |
| Go | `json.Marshal` réécrit `<`, `&` et U+2028. Le modèle apprendrait à les écrire ainsi : la réponse est écrite à la main |
| Rust | `split(b'\n')` sur des octets. Le hachage par défaut change à chaque lancement, d'où FNV-1a |
| C | une petite table de hachage, qui double avant d'être à moitié pleine. `mbstowcs` refuse un UTF-8 abîmé |
| C++23 | `ordered_json` garde l'ordre des clés. `std::ranges::fold_left` écrit l'empreinte en une ligne |

# Tests et résultats

Vingt-neuf tests communs. Le dernier passe le fichier de l'atelier, et compare tous les comptes.

Pour l'entraînement, trois résultats comptent, tous mesurés sur le test :

- le petit modèle passe de 0 % de fiches exactes à une fourchette de **52 à 80 %**, selon la graine et la quantité d'exemples ;
- sans rejeu, il perd sa culture générale : de 75 % à **10 à 20 %** ;
- un modèle de 4 milliards de poids, sans entraînement et avec six exemples bien choisis, fait **92 %**.

La recommandation à Karim est donc : commencez par le troisième. Gardez le petit modèle pour le jour où le volume l'exigera.

**Ce que les tests ne prouvent pas.** Les lignes sont fabriquées, et leurs tournures viennent d'une seule imagination. De vrais journaux seraient plus sales, et plus variés.

# Améliorations possibles

- **Retirer l'urgence** des exemples : le programme la calcule mieux.
- **Reprendre les lignes refusées** par le garde-fou, corrigées par une personne, comme exemples suivants.
- **Combiner** : le voisin le plus proche répond quand il est très sûr, le modèle prend le reste.
- **Contraindre la sortie** avec une grammaire (chapitre 07) : plus aucune fiche illisible, et une cible obligatoirement tirée de la ligne.
- **Essayer un modèle de base plus grand** avec les mêmes données. Ce sont elles qui restent.
