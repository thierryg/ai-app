# Objectif de la démonstration

Voir un agent mourir et reprendre sans rien répéter. Puis voir deux faits se contredire, et le programme les ranger dans le temps.

# Préparation

- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- Page démarrée, dossier `examples/15/workflows/souvenirs`, ouverte sur `http://127.0.0.1:8116`. Mémoire vide : bouton « Tout effacer ».
- Un terminal à la racine du dépôt.

# Déroulé

**Partie 1, 30 minutes : un agent tué en plein travail reprend sa tâche.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | la salle liste les endroits où un paiement peut être coupé | quatre endroits | lequel fait le plus peur ? |
| 10 min | exemple `03` | un tableau : 2, 0, puis toujours 1 | l'étape douteuse |
| 10 min | test 06 de l'atelier, puis lecture des appels reçus par l'outil | quatre appels, trois effets | même clé, donc un seul effet |
| 5 min | remplacer la clé par un nombre au hasard, relancer | le test échoue | l'idempotence est une promesse à deux |

**Partie 2, 30 minutes : deux faits contradictoires dans la mémoire.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | page, date 2026-01-10 : « Je travaille à Lyon. » | un fait apparaît | qui a choisi « ville » ? |
| 5 min | date 2026-06-08 : « J'ai déménagé, je travaille à Nantes. » | Lyon barré, avec ses dates | fermé, pas détruit |
| 5 min | date 2026-12-24 : « Où est-ce que je travaillais en avril 2026 ? » | Lyon ; lire le texte envoyé | la date est l'affaire du programme |
| 5 min | choisir « bob », poser la même question | il ne sait pas | la séparation est dans la base |
| 10 min | chercher « Nantes » dans les fichiers, tout effacer, chercher encore | plusieurs traces, puis zéro | la preuve par les octets |

Le modèle peut choisir un autre nom d'attribut, ou manquer un fait. Ne le cachez pas : ouvrez la table, et demandez à la salle ce que cela change.

# Commandes

```bash
python3 examples/15/exemples-cours/03_tue.py
SOLUTION=$PWD/examples/15/solution/python3 python3 examples/15/tests/test_memoire.py Memoire.test_06_tue_en_plein_travail_puis_repris
python3 examples/15/exemples-cours/06_effacer.py
```

# Solution de repli

Les exemples et les tests n'ont besoin ni de modèle ni de réseau. Sans moteur, la seconde partie se fait avec `04_faits_dates.py`, `06_effacer.py` et la capture du cours.
