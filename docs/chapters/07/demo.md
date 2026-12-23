# Objectif de la démonstration

Montrer qu'un prompt s'améliore par la mesure, puis qu'un contexte plus riche peut donner de moins bonnes réponses.

# Préparation

- Moteur du chapitre 05 préparé, carte graphique libre.
- Le fichier `examples/07/donnees/mise-au-point.jsonl` ouvert dans un éditeur.
- Une feuille au tableau avec trois colonnes : version, score, cas gagnés et perdus.

```bash
examples/05/workflows/moteur/moteur.sh servir q8_0 -c 32768 -np 4 --reasoning-budget 0
export LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0
cd examples/07
```

# Déroulé

**Partie 1, 30 minutes : améliorer un prompt en mesurant à chaque essai.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | faire classer dix messages par la salle, à main levée | des désaccords sur le VPN | la règle n'est pas devinable |
| 5 min | `banc.py evaluer prompts/triage/v1 …` | environ 13 sur 30 | lire un rapport |
| 7 min | lire trois erreurs, proposer une règle, mesurer `v2` | 15 environ, plus de hors format | une aide peut nuire ailleurs |
| 5 min | mesurer `v3`, avec cinq exemples | 21 environ | l'exemple montre le format |
| 8 min | `banc.py comparer` sur chaque paire | souvent `indecis` | seuls comptent les cas qui basculent |

Commandes complètes :

```bash
for v in v1 v2 v3; do
  python3 solution/python3/banc.py evaluer prompts/triage/$v donnees/mise-au-point.jsonl > /tmp/$v.json
done
python3 solution/python3/banc.py comparer /tmp/v1.json /tmp/v3.json
```

**Partie 2, 30 minutes : le même contenu au début, au milieu et à la fin.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | faire parier la salle : quelle place est la pire ? | « le milieu » | l'article de 2023 |
| 5 min | `mesures/contexte.py position` | 10 sur 10 presque partout | un résultat publié se vérifie |
| 5 min | montrer un journal de vingt changements | la salle cherche la dernière valeur | nous aussi, nous nous trompons |
| 8 min | `mesures/contexte.py perime` | chute de 30 vers 5 sur 30 | la valeur périmée trompe |
| 7 min | ouvrir `mini-labs/3-compression/corrige.py` | trois lignes suffisent | du code avant un modèle |

Les scores varient de quelques cas d'une exécution à l'autre. Annoncez-le *avant* de lancer.

# Solution de repli

Sans carte graphique, utilisez les rapports enregistrés : `prompts/rapports` et `incident/rapports`. La commande `comparer` fonctionne sans modèle. Les sorties de la partie 2 figurent dans le cours.
