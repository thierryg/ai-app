# Objectif de la démonstration

Montrer en une heure qu'un programme simple réduit deux cents alertes à un incident, puis défend une hypothèse avec des preuves. La salle doit repartir avec une exigence : « montrez-moi pourquoi, et ce que vous avez écarté ».

# Préparation

- Un terminal, dans `examples/30/workflows/nuit`. Python suffit, sans réseau.
- Au tableau : les onze services et leurs flèches, sans rien d'autre.
- Lancer `evaluer.py --essais 2` avant la salle : une minute, et garder la sortie.

# Déroulé

| Durée | Geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 30 min | **Mille alertes réduites à un incident** | | |
| 5 min | compter les relevés au-dessus d'un seuil, semaine de promotion | 988 alertes, aucune panne | un seuil fixe ne connaît pas l'habitude |
| 10 min | la figure du cours, puis `02_mediane.py` | 0,6 contre 44,5 | la moyenne a appris la panne |
| 5 min | le veilleur sur la nuit « connexions » | douze annonces | entourer les services au tableau |
| 10 min | le bilan | un incident, 192 alertes | pourquoi la carte, et non l'heure |
| 30 min | **Une hypothèse de cause et ses preuves** | | |
| 5 min | la salle vote : quel service est en cause ? | des avis partagés | le premier qui crie ? |
| 10 min | `nuit.py connexions`, lu ligne à ligne | base, 170 points | les « pour », les « contre », l'écartée |
| 5 min | `nuit.py cache` | il change d'avis à 3 h 30 | un diagnostic précoce est provisoire |
| 5 min | `nuit.py muet` | il accuse « rapports », à tort | ce qui n'est pas mesuré n'est pas accusé |
| 5 min | le tableau de `evaluer.py` | la carte fait l'essentiel | une belle nuit ne prouve rien |

# Commandes

```bash
cd examples/30/workflows/nuit
python3 ../../exemples-cours/02_mediane.py
python3 parc.py --panne connexions > /tmp/nuit.jsonl
export TOPOLOGIE=../../donnees/topologie.json
python3 ../../solution/python3/veilleur.py < /tmp/nuit.jsonl > /tmp/sortie
head -12 /tmp/sortie
tail -1 /tmp/sortie | python3 -m json.tool --no-ensure-ascii
python3 nuit.py connexions
python3 nuit.py cache
python3 nuit.py muet
python3 evaluer.py --essais 2
```

# Solution de repli

Tout tourne sans réseau ni carte graphique. Si le poste est lent, montrez les sorties recopiées dans le cours : elles sont identiques, car le hasard est semé.
