# Barème

| Critère | Points | Où on le juge |
|---|--|---|
| Besoin et exigences | 2 | dossier, questions |
| Architecture et décisions | 4 | soutenance, questions |
| Fonctionnement | 3 | démonstration |
| Tests et évaluation | 3 | recette, dossier |
| Sécurité | 3 | dossier, questions |
| Incident | 2 | démonstration |
| Coûts | 1 | dossier, questions |
| Soutenance | 2 | soutenance |

Le niveau attendu pour chaque ligne est dans `examples/33/grille.md`. Notez seul, puis comparez entre membres du jury **avant** de parler du total.

# Soutenance

**Une bonne présentation** commence par une personne et finit par une limite. **Un signal d'alerte** : aucune des vingt minutes ne montre un échec.

Contrôlez deux nombres au hasard : demandez la commande, et faites-la lancer. Un nombre qui ne se retrouve pas n'est pas forcément une fraude ; demandez la version et les conditions. Une mesure inventée est éliminatoire.

# Démonstration et incident

**Choisir la panne.** Adaptez-la au projet. Elle doit être réparable en dix minutes par quelqu'un qui connaît la plateforme.

| Panne | Ce que l'équipe devrait voir | Le piège |
|---|----|---|
| Modèle arrêté | erreur immédiate, conteneur absent | tout redémarrer, sans chercher |
| Base gelée | erreur après un délai rond, conteneur « Paused » | la croire en marche : elle est dans la liste |
| Clé périmée | erreur immédiate, 401 dans la gateway | accuser le modèle |
| Modèle très lent | erreur après le délai de la gateway | allonger le délai |
| Disque plein | écritures refusées, lectures correctes | regarder seulement `/sante` |

**Noter l'incident**, 2 points :

- 1 point : le service est rétabli, et l'équipe le **prouve** par une vraie demande ;
- 0,5 point : la cause est juste, avec sa source ;
- 0,5 point : quelqu'un a noté les heures pendant le travail.

Une équipe qui redémarre tout sans comprendre a le premier point, pas les autres. Une équipe qui annonce « c'est rétabli » sans poser de question perd le premier.

# Questions du jury

| Question | Une bonne réponse contient |
|---|-----|
| Retirez une pièce | une pièce précise, l'exigence qui tombe ; ou « rien », et l'aveu qu'elle était de trop |
| Dix fois plus de monde | la pièce qui sature la première, son occupation actuelle |
| Une réponse fausse | un exemple réel, la façon dont on l'a trouvée, ce que l'on a changé |
| Document piégé | ce que le programme **interdit**, pas ce que le modèle promet |
| Pire dépense cette nuit | un plafond, et l'endroit du code où il se trouve |
| Trois heures du matin | un rôle, un document, un droit de décider |

« Je ne sais pas, voici comment je le mesurerais » vaut une bonne réponse, une fois par personne.

# Bilan et restitution

Rien n'est noté. Lisez à voix haute une réponse à la troisième question pour chaque équipe. C'est souvent le seul moment où l'on dit à une équipe ce qu'elle a réussi.
