# La détection réagit à la maintenance hebdomadaire

> Dimanche 25 octobre 2026, 4 h. Sept services en alerte, 84 alertes, l'astreinte réveillée. À 5 h, tout est rentré dans l'ordre, seul. « Une panne éclair », note le compte rendu. Personne n'a rien réparé.

Trente minutes.

1. Lisez `nuit.txt`. Les heures sont en UTC. À quelle heure de Paris l'incident commence-t-il ? Et combien de temps dure-t-il, à la minute près ?
2. Une heure **avant** l'incident, sept services vont trop bien. Que leur manque-t-il ?
3. La fenêtre de maintenance a tu 70 alertes. Qu'a-t-elle caché, au juste ?
4. Ouvrez `../donnees/topologie.json` et `jouer_incident.py`. À quelle heure la sauvegarde part-elle ? À quelle heure la fenêtre l'attend-elle ? Depuis quand est-ce faux ?
5. Première correction : `python3 jouer_incident.py --fenetre`. L'astreinte dort-elle ?
6. Qui d'autre connaissait l'ancienne heure ? Corrigez, puis comparez avec `--corrige`.
7. Que coûte cette correction ? Dans combien de temps pourra-t-on la retirer ? Et comment éviter d'y penser deux fois par an ?

La réponse est dans le cours, « Incident ».
