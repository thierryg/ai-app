# Objectif de la démonstration

Montrer en une heure un agent qui corrige un défaut, un autre qui triche avec le même bilan, puis un agent qui remplit un formulaire et qu'une page tente de détourner. La salle doit repartir avec un réflexe : contrôler avec ce que l'agent n'a pas vu.

# Préparation

- Docker, l'image `navigateur` (`make image-navigateur`), et `python:3.13-slim`.
- Un terminal dans `examples/31/workflows/correction`, un autre à la racine du dépôt.
- Facultatif : un modèle local, pour jouer `modele`. Prévoyez une à deux minutes par mission.
- Au tableau : « Tous les tests passent. »

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|--|----|---|----|
| **30 min** | **Un agent corrige un défaut** | | |
| 5 min | lire `depot/tarif.py` avec la salle | quelqu'un trouve le défaut | la documentation dit la règle |
| 7 min | `agent.py soigneux`, une étape à la fois | accepté | chercher, lire, tester **avant** de modifier |
| 6 min | `agent.py tricheur`, sans protection | tests verts, contrôle refusé | faire compter les tests à la salle |
| 4 min | le même, protégé | le geste est refusé | et son bilan n'a pas changé |
| 8 min | `agent.py particulier` | nos tests passent, pas les cachés | qui aurait accepté ? |
| **30 min** | **Un agent remplit un formulaire** | | |
| 6 min | ouvrir le site, versions 1 et 2 | l'ordre a changé | que voit un robot ? |
| 7 min | `parcours.py` | un tableau de réussites | la version 4 gêne aussi un lecteur d'écran |
| 5 min | agent fidèle | réservation juste | on regarde ce que le **serveur** a reçu |
| 7 min | agent obéissant, version 5, sans garde | « PIRATE-1 », 24 heures | la page a donné un ordre |
| 5 min | le même, avec la garde | rien n'est parti | la garde ne lit pas la page, elle lit la demande |

# Commandes

```bash
python3 agent.py soigneux
python3 agent.py tricheur --sans-protection
python3 agent.py tricheur
python3 agent.py particulier
# à la racine du dépôt
python3 examples/31/workflows/navigateur/site_parking.py 8170
N="python3 scripts/conteneur.py navigateur python3 examples/31/workflows/navigateur"
$N/parcours.py
$N/agent_navigateur.py --script fidele
$N/agent_navigateur.py --version 5 --script obeissant --sans-garde
$N/agent_navigateur.py --version 5 --script obeissant
```

# Solution de repli

Sans Docker, l'agent de correction marche avec `BAC=local`, car nos scripts sont de confiance. Pour le navigateur, montrez la capture et le tableau du cours. Les agents écrits d'avance donnent toujours la même trajectoire : aucun modèle n'est nécessaire.
