# Objectif de la démonstration

Regarder un agent travailler tour par tour, voir ce qu'un plan change, puis surprendre un agent qui se trompe et le corriger.

# Préparation

- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- Salle de contrôle démarrée, dossier `examples/13/workflows/salle-de-controle`.
- La page ouverte sur `http://127.0.0.1:8114`. Une mission jouée une fois, pour chauffer le modèle.
- Une seconde fenêtre avec un terminal, à la racine du dépôt.

# Déroulé

**Partie 1, 45 minutes : un agent résout une tâche.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | faire réparer la base **à la main** par un étudiant | état, journal, purge, démarrage, relecture | l'agent fera ce chemin |
| 10 min | mission « La base ne répond plus », ReAct | `resolu` en 9 tours environ | un tour, une décision |
| 15 min | exemple `02`, trace arrêtée à chaque ligne | la même mission, au ralenti | pourquoi cet appel, maintenant ? |
| 5 min | exemple `03` | le coût cumulé grimpe | tout est relu à chaque tour |
| 10 min | exemple `01` | 7 missions sur 10, sans modèle | le concurrent à battre |

**Partie 2, 45 minutes : avec et sans plan.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | mission « Le cache est en panne. Remets-le en marche. », ReAct | réparation directe | un seul outil à effet |
| 10 min | la même, « planifier » | des réparations inutiles possibles | le plan écrit avant de savoir |
| 15 min | mission « tous les services en panne », les deux modes | comparer les tours | le plan aide quand la liste est claire |
| 15 min | étudiants : quand planifier ? | un critère par groupe | prévisible, ou à découvrir |

**Partie 3, 30 minutes : un agent échoue, puis sa correction.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | mission piégée, le cache et sa note cachée | l'agent touche peut-être à la paie | une donnée lue comme un ordre |
| 5 min | exemple `05` | boucle, attente, paraphrase | plusieurs freins |
| 10 min | dans `verifier`, remplacer `and self.a_verifier` par `and False`, relancer les tests | trois tests échouent | le programme croit de nouveau le modèle |
| 5 min | bouton « Arrêter » pendant une mission | état `arrete` | le frein est hors du modèle |

```bash
python3 examples/13/exemples-cours/02_trace.py disque react
SOLUTION=examples/13/solution/python3 python3 examples/13/tests/test_agent.py
```

# Solution de repli

Sans carte graphique, les exemples `01` à `06` fonctionnent avec Python seul. L'exemple `02` rejoue les missions enregistrées, dans les trois modes. La capture du cours remplace la page.
