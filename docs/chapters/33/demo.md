# Objectif de la démonstration

Aucune démonstration n'est prévue au programme. Celle-ci tient en dix minutes, au milieu du cours : une plateforme passe de l'état de marche au verdict, et la salle voit une panne se jouer.

# Préparation

- `python3 passer.py --sur-place` une fois à l'avance : les images Docker sont prêtes.
- Le port 8171 est libre.
- Au tableau : les six pannes, et une colonne vide « que voit l'utilisateur ? ».

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|--|----|---|----|
| 2 min | la salle remplit la colonne | des avis partagés sur « gelée » | arrêtée refuse, gelée se tait |
| 3 min | `python3 passer.py --sur-place` | six lignes, puis le verdict | comparer avec les paris |
| 3 min | `surprise.py demarrer`, `provoquer`, puis une question | une erreur 503 | le **temps** avant l'erreur est un indice |
| 2 min | la salle répare, `surprise.py verifier` | `rétabli` | on le prouve par une question |

# Commandes

```bash
cd examples/33/workflows/recette
python3 passer.py --sur-place
python3 surprise.py demarrer
python3 surprise.py provoquer
python3 surprise.py verifier
python3 surprise.py reveler
python3 surprise.py arreter
```

# Solution de repli

Sans Docker, `examples/33/incident/` contient les sorties réelles de deux passages, et le juge fonctionne seul : `make -C examples/33/solution/python3 executer`.
