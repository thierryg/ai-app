# Mini-lab 2 : automatiser un parcours avec Playwright (30 min)

Depuis la racine du dépôt : `python3 scripts/conteneur.py navigateur python3 examples/31/mini-labs/2-parcours/essayer.py depart`

| Étape | Durée | Travail |
|---|---|---|
| 1 | 5 min | Lancez, et lisez l'erreur de chaque version. Ouvrez le site : `python3 examples/31/workflows/navigateur/site_parking.py 8170` |
| 2 | 5 min | Remplacez le repère du champ « Plaque » par son étiquette : `get_by_label` |
| 3 | 8 min | Choisissez le parking, la durée, et envoyez |
| 4 | 5 min | La version 3 a changé le texte du bouton. Faites-en un seul programme |
| 5 | 7 min | Attendez la confirmation, et rendez `True` seulement si elle cite votre plaque |

**Question de fin** : votre repère accepterait-il un bouton « Annuler la réservation » ? Que feriez-vous ?
