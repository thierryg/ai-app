# Interprétation de l'énoncé

La phrase décisive est « sans conclure à tort ». Un outil de veille qui se trompe est pire que l'absence d'outil : on lui fait confiance. L'énoncé distingue donc trois réponses, *oui*, *non* et *je ne sais pas*. Le code 3 existe pour la dernière.

Deux points demandaient une décision :

- **Un changement et une incertitude dans le même relevé ?** Le changement l'emporte, code 1. La liste `non_verifies` conserve l'incertitude.
- **Un projet déplacé a-t-il changé d'état ?** Non. Il vit ailleurs : on le signale à part.

# Démarche

1. Écrire `choisir` sans réseau : c'est du calcul pur, facile à tester.
2. Vérifier un arrondi à la main avant d'écrire le tri.
3. Interroger un seul dépôt réel pour observer la réponse.
4. Écrire l'interprétation, puis la tester avec la fausse forge.
5. Traiter le quota en dernier, quand le reste est sûr.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Script shell avec `curl` et `jq` | très court | erreurs et dates difficiles à traiter |
| Outil en ligne de commande | testable, planifiable, un seul fichier | pas d'interface |
| Service web avec base de données | plusieurs utilisateurs | à héberger et à surveiller lui aussi |
| Agent IA qui lit les pages | traite les annonces en texte libre | résultat variable, coût, vérification |

# Architecture retenue

Un outil en ligne de commande, deux fichiers JSON en entrée, un objet JSON en sortie. Git conserve l'historique du catalogue. Le jour où dix personnes le modifient, il faudra une base.

# Implémentation

L'élimination renvoie une raison, ou rien :

```{include="examples/34/solution/python3/observatoire.py" lignes="17-26"}
```

**La note en nombres entiers.** Les fonctions d'arrondi diffèrent d'un langage à l'autre. Python arrondit 2,5 à 2, et d'autres langages à 3. En ajoutant la moitié du diviseur avant une division entière, tous donnent le même résultat.

La veille traite le quota *avant* l'appel :

```{include="examples/34/solution/python3/observatoire.py" lignes="75-79"}
```

Relisez la condition `code not in (200, 404)`. Seules deux réponses permettent de conclure. Toutes les autres, même imprévues, rejoignent les non vérifiés. L'inverse, une liste des erreurs connues, laisserait passer l'erreur à laquelle on n'a pas pensé.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Compter zéro pour une note absente | `note_absente_signalee_et_non_inventee` |
| Conclure à la mort après un code 403 | `quota_epuise_ne_condamne_personne` |
| Arrêter tout après une panne isolée | `panne_de_la_forge` |
| Se tromper d'un jour sur le seuil | `inactivite_a_la_limite` |
| Écrire `null` au lieu d'une liste vide | `rien_de_nouveau` |

# Différences entre langages

L'atelier existe en six langages. Le sujet reste la prudence du raisonnement : chaque langage la rend plus ou moins facile à oublier.

**Go : `nil` n'est pas une liste vide.** Une tranche non initialisée s'écrit `null` en JSON, et le programme suivant échoue. De plus, une `map` se parcourt dans un ordre aléatoire. Sans tri, la raison affichée changerait d'une exécution à l'autre.

```{include="examples/34/solution/golang/main.go" lignes="104-105"}
```

**Rust : le doute fait partie du type.** `Reponse` possède quatre cas. Le `match` doit tous les traiter : oublier `Inconnu` empêche la compilation. C'est la traduction exacte de l'énoncé.

```{include="examples/34/solution/rust/src/main.rs" lignes="46-47"}
```

La bibliothèque standard de Rust ne lit pas les dates. Plutôt qu'une dépendance, dix lignes calculent le nombre de jours. L'année y commence en mars : le 29 février devient le dernier jour et ne dérange plus personne.

**C++23 : le doute, avec `std::variant`.** Quatre petites structures jouent le rôle des quatre cas. `std::visit` ne compile pas s'il en manque un. La date se lit avec `std::chrono::parse`, sans calcul à la main.

**C : rien n'oblige à y penser.** Le code HTTP est un simple entier, et 0 veut dire « aucune réponse ». La discipline vient de la condition, la même qu'en Python : seuls 200 et 404 autorisent une conclusion.

**Node.js : `fetch` ne se plaint pas.** Une réponse 500 n'est pas une exception. Et `notes[nom]` trouve aussi les propriétés héritées : pour un acteur nommé « constructor », il rendrait une fonction. D'où `Object.hasOwn`.

**Python : le plus court.** `match` sur la liste des arguments sert à la fois d'aiguillage et de contrôle d'usage.

# Tests et résultats

Les 17 tests passent dans les six langages. Un relevé réel de dix dépôts, le 23 décembre 2026, a donné dix projets vérifiés et aucun changement.

**Limite observée.** Le catalogue contient 85 dépôts sur GitHub, et le quota sans jeton est de 60 requêtes par heure. Un relevé complet sans jeton se termine donc avec le code 3. C'est le comportement voulu : il annonce qu'il est incomplet.

**Corrigé du mini-lab 1.** Les couches se cumulent. Un produit sans aucun des trois faits relève de l'infrastructure.

**Corrigé du mini-lab 2.** La consigne sort des messages, les arguments sont décodés, et les résultats simultanés partent ensemble.

**Corrigé du mini-lab 3.** Seules les réponses 200 et 404 autorisent une conclusion.

**Corrigé de l'incident.** Le modèle a été retiré à minuit. Le programme réessaie trois fois une erreur définitive, puis affiche « surchargé », ce qui est faux. La correction passe au modèle suivant, déclaré à l'avance, et émet une alerte. Le contrôle du matin aurait prévenu l'équipe. Quant à la question finale : un secours non évalué est acceptable quelques heures, avec une mention à l'utilisateur, le temps de lancer l'évaluation. Il ne doit pas devenir définitif par oubli.

# Améliorations possibles

- Utiliser l'en-tête `ETag` : GitHub ne décompte pas une réponse 304 du quota pour les demandes authentifiées.
- Lire la date de retrait des modèles utilisés et alerter 60 jours avant.
- Prendre en charge d'autres forges, chacune derrière un adaptateur.
- Suivre les annonces officielles par flux RSS, avec un résumé relu par une personne.
