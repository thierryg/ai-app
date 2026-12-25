# Objectif de la démonstration

Montrer en deux heures un même prompt sur le chemin complet, puis un changement que **personne** n'a fait. La salle doit repartir avec deux réflexes : sceller avant de changer, et rejouer avant d'accuser.

# Préparation

- Terminal 1 : `PORT=8164 python3 fournisseur.py`. Terminal 2 : les commandes. Terminal 3 : `watch cat $ESPACE/etat.json`.
- Un espace neuf : `export ESPACE=$(mktemp -d)`. Python suffit, sans réseau.
- Au tableau : les six pièces, dans six cases. Elles serviront à tous les moments de la séance.

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 45 min | **Un prompt suit le chemin complet** | | |
| 5 min | la salle réécrit le prompt, pour qu'il soit « plus aimable » | un texte proposé par la salle | personne ne pense aux sources |
| 10 min | sceller, puis évaluer les deux versions | « change : prompt », et deux notes | un nom, une note, le même examen |
| 5 min | la barrière | refusée, avec les cas perdus | lire une réponse perdue à voix haute |
| 10 min | `piloter.py … --sans-barriere` | retour arrière automatique | le second filet, et ce qu'il a coûté |
| 10 min | une variante à trois passages, chemin complet | « 100 % … est en service » | regarder l'état changer au terminal 3 |
| 5 min | `{"revenir": true}` | l'ancienne revient | une écriture, rien à reconstruire |
| 45 min | **Le fournisseur change de modèle** | | |
| 5 min | `sentinelle.py --memoriser`, puis `sentinelle.py` | 0 réponse différente | le calme, mesuré |
| 5 min | un complice lance `curl …/humeur?mode=maj`, **sans le dire** | rien ne se voit | aucun fichier n'a bougé |
| 15 min | « les gens se plaignent » : la salle propose des causes | une liste au tableau | on ne touche à rien avant une preuve |
| 10 min | la sentinelle | 17 réponses sur 20 différentes | même demande, au bit près : ce n'est pas nous |
| 10 min | `mode=renomme` | « 20 noms de modèle différents » | le cas facile, encore faut-il le lire |
| 30 min | **Du retour utilisateur au cas de test** | | |
| 10 min | trois avis mauvais, dont deux pour la même question | deux propositions de cas | la plainte la plus fréquente d'abord |
| 10 min | la salle écrit l'attendu, on scelle | « change : jeu » | un nouvel examen : on repasse l'ancienne version |
| 10 min | `accuser.py` sur deux pièces changées | « à examiner d'abord : index » | on échange, on ne devine pas |

# Commandes

```bash
cd examples/28/workflows/cycle
export ESPACE=$(mktemp -d) LLM_BASE_URL=http://127.0.0.1:8164/v1
python3 sceller.py application "Première version"
curl 'http://127.0.0.1:8164/humeur?mode=maj'          # normal, maj, renomme
printf '%s\n' '{"retour": "t12", "avis": "mauvais"}' > $ESPACE/avis.jsonl
python3 moissonner.py $ESPACE/avis.jsonl
```

# Solution de repli

Tout tourne sans réseau ni carte graphique. Si une commande échoue, `python3 test_cycle.py` rejoue le cycle entier en une dizaine de secondes, et prouve que le poste est bon.
