# Interprétation de l'énoncé

« Préviens-nous une semaine avant, et ne nous réveille pas pour rien. » Deux exigences qui se battent. La première demande un bon rappel, la seconde une bonne précision. On ne les départage pas avec un F1, mais avec un coût, choisi par l'astreinte.

La seconde phrase importante est « personne ne sait le refaire ». Un modèle un peu moins bon, que l'on sait refaire et surveiller, vaut mieux qu'un excellent orphelin.

# Démarche

1. Écrire la question, l'horizon et le coût. Mesurer la règle de trois.
2. Couper dans le temps. Vérifier la coupe **avant** d'entraîner.
3. Écrire le calcul des variables une seule fois, dans le service.
4. Entraîner, régler en validation, juger une fois.
5. Exporter, puis juger le fichier exporté.
6. Registre, contrat, champion.
7. Changer le monde, et regarder qui s'en aperçoit.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Un carnet et un fichier pickle | rien à installer | ni refait, ni sûr, ni comparé |
| `mlflow models serve` | le service est offert | Python partout, contrat faible, bilan à ajouter |
| **DVC, MLflow, et un service à part** | chaque pièce se remplace | un format de modèle à définir et à tester |
| Une plateforme comme Kubeflow | grande échelle, étapes en parallèle | un cluster à tenir pour un modèle de 37 Ko |

# Architecture retenue

La troisième. Le point central est le **sens** de la dépendance : l'entraînement importe `prevoir.py`, le service. Jamais l'inverse. Le service reste petit, sans bibliothèque scientifique, et le calcul des variables n'existe qu'une fois.

# Implémentation

Le contrat, défaut par défaut, dans un ordre fixe :

```{include="examples/26/solution/python3/prevoir.py" lignes="45-55"}
```

Le parcours des arbres, avec l'arrondi de scikit-learn :

```{include="examples/26/solution/python3/prevoir.py" lignes="74-82"}
```

La dernière ligne a deux formes. Avec une somme de −800, `exp(800)` déborde. On choisit donc la forme qui ne calcule jamais une grande exponentielle.

Le bilan ne regarde pas seulement la dérive. Il commence par les refus : un service qui refuse 10 % des demandes a un problème plus simple, et plus urgent.

# Différences entre langages

| Langage | Ce qu'il faut savoir |
|---|----------|
| Python 3 | pas de nombre à 32 bits : `struct` fait l'aller et retour. `True` est un entier, il faut l'écarter |
| Node.js | `Math.fround` arrondit à 32 bits. Un seul type de nombre : 8 et 8.0 sont identiques, d'où notre règle « entier **en valeur** » |
| Go | `float32(x)` suffit. L'encodeur JSON écrit une ligne par objet, sans autre réglage |
| Rust | `as f32`, puis retour. `partition_point` trouve la case du PSI. Le type `Result` rend les refus très lisibles |
| C | un tableau tournant de huit mesures : une demande de 20 000 jours n'occupe pas plus de place |
| C++23 | une exception par refus, `std::ranges` pour les contrôles, `lower_bound` pour la case |

Partout, la vérification des arbres se fait au démarrage. En C et C++, elle évite une lecture hors de la mémoire. Dans les autres, elle évite une boucle sans fin.

# Tests et résultats

Vingt-sept tests communs. Le plus important compare 72 réponses à celles de scikit-learn, à 10^−12^ près, dans les six langages.

Trente-huit défauts ont été glissés exprès dans la version Python. Les tests les voient tous. Le dernier, un plancher de PSI trop haut, a demandé un test de plus.

`test_pipeline.py` joue le cycle entier : entraînement, trois environnements, quatre mondes, réentraînement, retour, puis reconstruction depuis un clone de Git.

| Mesure | Modèle | Règle de trois |
|---|---|---|
| Rappel | 0,979 | 0,892 |
| Précision | 0,543 | 0,654 |
| Coût, en minutes, sur huit semaines | 21 435 | 40 590 |

**Ce que les tests ne prouvent pas.** Les données sont simulées. Le modèle retrouve des règles que nous avons écrites. Sur un vrai parc, attendez-vous à des mesures absentes, des disques remplacés, des rôles faux, et une note plus basse.

# Améliorations possibles

- **Regrouper les alertes** : une par disque et par épisode, pas une par jour.
- **Prédire une durée**, « plein dans trois à cinq jours », plutôt que oui ou non.
- **Échantillonner les disques sans alerte** pour vérifier les oublis plus tôt.
- **Tenir compte des interventions** : quand quelqu'un vide un disque **grâce** à l'alerte, le modèle semble s'être trompé. Notez les interventions, sinon le prochain modèle apprendra que ses alertes sont fausses.
- **Livrer en ONNX** dès que le modèle devient plus complexe.
