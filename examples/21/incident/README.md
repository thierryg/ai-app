# Incident : le score monte, les plaintes aussi

L'assistant documentaire passe en v2 un lundi. L'évaluation avait dit oui. Le vendredi, le support reçoit deux fois plus de plaintes.

| Fichier | Contenu |
|---|---|
| `evaluation.jsonl` | les 200 cas du jeu, avec le résultat de chaque version |
| `trafic.jsonl` | deux semaines de production, 100 conversations par jour, avec l'avis des personnes |
| `exemples-v2.jsonl` | les 20 exemples ajoutés à la consigne v2 |

Les données sont inventées par `produire.py`. Trente minutes, sans lire `analyser.py`.

1. Calculez le score de chaque version. L'équipe avait-elle mal compté ?
2. Calculez-le **par segment**. Lequel baisse ?
3. Quelle part du jeu représente ce segment ? Et quelle part du trafic ?
4. Que devient le score si l'on donne à chaque segment son poids réel ?
5. Il y a une seconde faute, qui gonfle la v2 même sur le segment qui progresse. Trouvez-la dans les trois fichiers.
6. Écrivez la règle qui aurait bloqué cette version.
