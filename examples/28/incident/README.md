# La qualité baisse un lundi matin, sans déploiement

> « Depuis ce matin, l'assistant ne trouve plus rien. Pourtant, personne n'a rien livré. Aucune erreur, et il répond même plus vite que d'habitude. »

Trente minutes.

1. Lisez `traces.txt`, la sortie réelle de `jouer.py`. N'ouvrez pas encore `reindexer.py`.
2. Faites la liste de ce qui n'a **pas** changé. Que reste-t-il ?
3. Deux nombres ont changé, et personne ne les regardait. Lesquels ?
4. Regardez les questions touchées. Qu'ont-elles en commun ?
5. Ouvrez `reindexer.py`, puis comparez `VENDREDI` et `LUNDI` dans `jouer.py`. Qui a changé quoi ?
6. Corrigez, puis comparez avec `python3 examples/28/incident/jouer.py --corrige`.
7. Quelle alerte aurait sonné à 2 h du matin, plutôt qu'à 9 h ?

La réponse est dans le cours, « Incident ».
