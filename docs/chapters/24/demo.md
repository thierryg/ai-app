# Objectif de la démonstration

Le programme ne prévoit aucune heure de démonstration pour ce chapitre. Ces trois gestes courts illustrent le cours, à l'intérieur des deux heures.

# Préparation

- Docker et l'image `durable` du chapitre 20. Aucun modèle, aucun réseau.
- Un terminal à la racine du dépôt.

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 3 min | `04_equite_par_groupe.py` | 8 % d'erreurs, puis 37,5 % de refus injustes après 60 ans | cacher la fin, demander : « 8 %, est-ce bien ? » |
| 3 min | la porte, sur le dossier du fil rouge | sept preuves jouées, porte ouverte | une preuve se joue |
| 4 min | ajouter un mot à la consigne de `agent.py`, relancer | tests verts, porte fermée | un programme ne juge pas ce mot, une personne oui |

# Commandes

```bash
python3 examples/24/exemples-cours/04_equite_par_groupe.py
python3 scripts/conteneur.py durable /venv/temporal/bin/python \
  examples/24/workflows/conformite/porte.py verifier examples/24/solution/dossier
```

# Solution de repli

Sans Docker, la porte se lance avec le Python du poste. Elle reste fermée, car il lui manque une bibliothèque : « une preuve impossible à jouer ne prouve rien ». L'explication vaut la démonstration. Si un chapitre plus récent a modifié la plateforme, la porte le dit aussi.
