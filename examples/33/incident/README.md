# Incident : la recette disait 503, le client a attendu vingt-cinq secondes

**Le signalement.** Une équipe a présenté sa plateforme. La recette avait provoqué six pannes. Pour « modèle très lent », elle annonçait une erreur claire, tout de suite. Le lendemain, le modèle ralentit pour de bon : un utilisateur attend vingt-cinq secondes.

Le programme n'a pas changé entre les deux. La recette non plus.

**Les pièces**, sorties réelles de nos deux premiers passages :

- `journal-1.txt` : le passage présenté ;
- `journal-2.txt` : le passage d'après, avec **une** option de plus dans `plateforme.py` ;
- `../workflows/recette/plateforme.py` : comment les pannes sont provoquées.

**À vous**, trente minutes :

1. Pour chaque panne du premier passage : la réponse est-elle plausible ? Regardez la **durée**.
2. Qu'est-ce que la recette a vraiment interrogé ?
3. Deux lignes du premier passage sont fausses, dans deux sens opposés. Lesquelles ?
4. Comment une recette pourrait-elle se méfier d'elle-même ?

La réponse est dans le cours, « Erreurs classiques ».
