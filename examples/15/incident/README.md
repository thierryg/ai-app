# Incident du chapitre 15 : l'agent mélange les souvenirs de deux utilisateurs

Durée : 30 minutes. Public : tous les langages. Le défaut existe dans chacun d'eux.

## Les faits

Lundi, l'équipe ajoute une mémoire à son assistant. Tous les tests passent. Chacun l'essaie : rien à dire. Jeudi, douze clients l'utilisent ensemble, pendant une démonstration. Le client 1 pose une question, et lit le numéro de dossier du client 11. Personne ne retrouve le défaut le vendredi.

## Votre travail

1. Lisez `releve.jsonl` : 60 demandes une par une, puis 60 demandes faites à douze.
2. Lancez `python3 analyser.py`. Quelle différence entre les deux séries ?
3. Avant d'ouvrir `assistant.py`, écrivez une hypothèse. Quelle information suffit à l'écarter ?
4. Trouvez la ligne fautive. Expliquez-la avec une frise : deux demandes, une variable.
5. Écrivez le test qui aurait échoué lundi.
6. Proposez **deux** barrières : l'une supprime la cause, l'autre arrête la prochaine faute du même genre.

Vérifiez avec `python3 -m unittest discover -s examples/15/incident`.

**Un coup de pouce** : Chaque demande attend le modèle. Que font les autres, pendant ce temps ?
