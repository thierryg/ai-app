# Excellent en validation, mauvais en production

> « Nous n'avons jamais eu un aussi bon modèle : tout juste sur huit semaines de validation. Depuis qu'il est en service, il rate plus d'un disque sur deux. Le programme tourne, aucune erreur dans les journaux. »

Trente minutes.

1. Lisez `traces.txt`. C'est la sortie réelle de `jouer.py`. N'ouvrez pas encore `entrainement.py`.
2. Le modèle a-t-il vieilli, ou n'a-t-il **jamais** été bon ? Quelle ligne vous le dit ?
3. Quelle variable est fautive ? Écrivez votre hypothèse en une phrase.
4. Ouvrez `entrainement.py`. Trouvez la ligne.
5. Corrigez, puis comparez :

```bash
python3 scripts/conteneur.py mlops python3 examples/26/incident/jouer.py
python3 scripts/conteneur.py mlops python3 examples/26/incident/jouer.py --corrige
```

6. Le modèle réparé a une note de validation **plus basse**. Que dites-vous à la direction ?

La réponse est dans le cours, « Incident ».
