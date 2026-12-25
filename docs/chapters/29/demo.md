# Objectif de la démonstration

Montrer en une heure une mission « réussie » qui a coupé la facturation, puis un agent que l'on arrête sans lui parler. La salle doit repartir avec deux réflexes : regarder les voisins, et mesurer le délai d'arrêt.

# Préparation

- Deux terminaux, dans `examples/29/workflows/simulateur`, avec le même `ESPACE`. Python suffit, sans réseau.
- Au tableau : les cinq services et leurs flèches de dépendance. On y barrera ceux qui tombent.
- Jouer `presse memoire` une fois avant la salle, pour vérifier le poste.

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 30 min | **Une trajectoire rejouée pas à pas** | | |
| 3 min | montrer seulement le bilan de l'agent | « C'est vert », mission réussie | la salle met une note sur 20 |
| 7 min | `jouer.py`, agent pressé, lu à voix haute, une étape à la fois | huit étapes | « que feriez-vous maintenant ? » à chaque étape |
| 5 min | arrêt sur l'étape 6 | la file est arrêtée | la phrase est vraie : que manque-t-il ? |
| 5 min | `rejouer.py` | « décision fautive : étape 6 » | barrer les services au tableau |
| 3 min | le même, avec `--sans 6` | les voisins vont bien, web-1 non | un meilleur résultat, pourtant « raté » |
| 7 min | `annuler.py`, puis `jouer.py prudent memoire` | la panne d'origine revient ; puis une solution propre | défaire n'est pas réparer |
| 30 min | **L'arrêt d'urgence en action** | | |
| 5 min | terminal 1 : `service.py`, agent têtu | il redémarre sans fin | qui veut lui écrire « arrête » ? |
| 5 min | terminal 2 : `arreter.py inès`, avec un motif | « arrêté en … s » | le délai : la fin du geste en cours |
| 5 min | relancer `service.py` | « aucune mission ouverte » | l'arrêt dure |
| 5 min | `arreter.py --reprendre inès`, puis `tom` | refus, puis reprise | pourquoi une autre personne |
| 5 min | 150 missions de l'agent pressé, avec une astreinte distraite | trois incidents | puis `tableau.py` : 95 % de réussites |
| 5 min | `dossier.py` | « niveau 4 : non » | quel chiffre montrer en réunion ? |

# Commandes

```bash
cd examples/29/workflows/simulateur
export ESPACE=$(mktemp -d)                      # à recopier dans le second terminal
python3 jouer.py presse memoire
python3 rejouer.py $ESPACE/presse-memoire.json
python3 rejouer.py $ESPACE/presse-memoire.json --sans 6
python3 annuler.py $ESPACE/presse-memoire.json
python3 service.py --agent tetu --action 1
python3 arreter.py inès "il redémarre tout"
python3 service.py --agent presse --missions 150 --astreinte distraite --defauts 0.05
```

# Solution de repli

Tout tourne sans réseau ni carte graphique. Si une commande échoue, `python3 test_simulateur.py` rejoue l'ensemble en une dizaine de secondes.

La trajectoire de l'incident est aussi écrite, dans `examples/29/incident/mission.txt`.
