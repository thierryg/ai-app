# Interprétation de l'énoncé

Le banc d'essai doit être plus fiable que ce qu'il mesure. Les mots importants sont « aucun rapport » quand un cas échoue, et « indécis » quand la preuve manque.

# Démarche

1. Charger une version et construire les messages, sans réseau.
2. Interpréter une réponse : une étiquette connue, ou rien.
3. Appeler le modèle en parallèle, en gardant l'ordre.
4. Comparer deux rapports, puis décider.
5. Améliorer le prompt, une famille d'erreurs à la fois.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Un tableur rempli à la main | aucun code | non reproductible |
| Un script par prompt | rapide | chaque script mesure différemment |
| Un banc unique, prompts en dossiers | mesures comparables, versions lisibles | un format à définir |
| Un service spécialisé | interface, partage | dépendance, prompts hors du dépôt |

# Architecture retenue

Un banc unique et des dossiers. Les deux commandes ne partagent qu'un fichier : le **rapport**. On peut donc comparer deux mesures prises à des mois d'intervalle, ou vérifier la décision sans modèle.

# Implémentation

## Charger une version

```{include="examples/07/solution/python3/banc.py" lignes="42-47"}
```

La taille figure dans l'empreinte. Sans elle, déplacer une ligne de la fin d'un fichier au début du suivant pourrait donner la même valeur.

## Interpréter sans deviner

```{include="examples/07/solution/python3/banc.py" lignes="60-63"}
```

Chercher l'étiquette *dans* une phrase semble généreux. Mais « ce n'est pas un problème de reseau » contient `reseau`. Une phrase est donc hors format.

## Évaluer

```{include="examples/07/solution/python3/banc.py" lignes="95-107"}
```

## Décider

```{include="examples/07/solution/python3/banc.py" lignes="121-132"}
```

Comparer les étiquettes attendues, et non les seuls identifiants, protège d'un cas corrigé entre deux mesures.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Balise fermée par les données | `les_donnees_ne_ferment_pas_les_balises` |
| Variables remplacées dans le message | `accolades_dans_les_donnees` |
| Étiquette cherchée dans une phrase | `reponses_hors_format` |
| Cas mélangés par le parallélisme | `ordre_et_parallelisme` |
| Rapport écrit malgré un échec | `pas_de_rapport_partiel` |
| Calcul direct de 2ⁿ | `grand_nombre` |
| Rapports de jeux différents | `cas_differents` |

# Différences entre langages

**Go : écrire `null`.** Une chaîne vide n'est pas une absence. Il faut un pointeur :

```{include="examples/07/solution/golang/main.go" lignes="35-40"}
```

Un canal borné limite les demandes simultanées, et chaque goroutine écrit dans sa case.

**Java : garder l'ordre.** `invokeAll` rend les résultats dans l'ordre des tâches, quel que soit l'ordre d'arrivée. Le bloc `try` ferme le groupe de fils, même après une exception.

**Python : les fils suffisent.** Le programme attend le réseau, il ne calcule pas. Le verrou global de l'interpréteur ne gêne donc pas.

**Arrondir.** Pour six gains et aucune perte, $p$ vaut exactement 0,03125. Le calcul par logarithmes tombe un cheveu au-dessus : tous nos programmes affichent 0,0313, alors que `04_signe.py`, exact, affiche 0,0312. La décision ne change pas. Le test commun accepte les deux.

**C++23 : une exception ne change pas de fil toute seule.** Si elle s'échappe d'un fil, le programme s'arrête net. On la range dans un `std::exception_ptr`, et on la relance dans le fil principal.

**Rust : une erreur est une valeur.** Le programme a deux façons d'échouer, donc deux codes de sortie. Une énumération les nomme, et `match` oblige à traiter les deux.

**C : les noms d'en-têtes.** Certaines bibliothèques HTTP envoient `authorization` en minuscules, d'autres `Authorization`. Les deux sont corrects : la norme ignore la casse. Un serveur qui compare lettre à lettre refuse un client valable. Notre propre faux serveur avait ce défaut ; la version Rust l'a révélé.

**Node.js : `suivant++` suffit.** Un seul fil exécute le programme : rien ne peut s'intercaler au milieu de cette instruction.

# Tests et résultats

Les 19 tests communs passent dans les sept versions : C, C++23, Go, Rust, Node.js, Python et Java. Le modèle y est remplacé par un faux serveur.

Avec Qwen3.5-2B Q8_0, llama.cpp 1.2.0 et une RTX A500, le 23 décembre 2026 :

| Version | Mise au point | Test | Hors format | Ce qui a été ajouté |
|----|----|----|----|-----------|
| `v1` | 13 / 30 | 9 / 30 | 8 | départ |
| `v2` | 15 / 30 | 19 / 30 | 14 | règles de la maison |
| `v3` | 21 / 30 | 23 / 30 | 2 | cinq exemples |
| `v4` | 23 / 30 | 25 / 30 | 0 | questions ordonnées, dix exemples |

Sur le jeu de test, `v4` gagne 18 cas contre `v1` et en perd 2 : $p$ = 0,0004. Vos nombres varieront de quelques cas.

# Améliorations possibles

- Étiqueter davantage de cas, tirés de vrais messages anonymisés.
- Mesurer chaque version plusieurs fois, et garder toutes les mesures.
- Imposer les étiquettes par un schéma (chapitre 06) : plus aucune réponse hors format, mais les confusions restent.
- Noter séparément les erreurs graves, par exemple un message de sécurité mal classé.
- Refaire la mesure à chaque changement de modèle (chapitre 21).
