# Analyse d'impact : assistant d'exploitation et souvenirs

Organisation d'exercice. Relu le 25 décembre 2026. Prochaine revue : 31 mars 2027, ou à tout changement de modèle, d'outil ou de consigne.

## 1. Ce que fait le traitement

Une équipe de douze personnes pose des questions sur ses serveurs. L'assistant cherche dans les documents internes, lit l'état des services et des journaux, puis répond avec ses preuves. Sur demande, il retient un fait.

| Donnée | De qui | Où | Durée |
|---|---|---|---|
| Question et réponse | l'équipe | base de l'API | 30 jours, puis oubli automatique |
| Noms de comptes, adresses IP | toute personne qui se connecte | journaux du serveur, lus et jamais recopiés | celle des journaux |
| Souvenirs | l'équipe, parfois un collègue | carnet SQLite | un an, ou effacement immédiat |
| Traces techniques | l'équipe | plateforme du chapitre 22 | aucun contenu, seulement des mesures |

Le modèle tourne sur nos machines. Aucune donnée ne part chez un fournisseur. Aucune ne sert à entraîner.

## 2. Est-ce nécessaire, et proportionné ?

- **But** : trouver plus vite la cause d'une panne.
- **Base légale proposée** : l'intérêt légitime de l'organisation à faire fonctionner ses serveurs. *À valider par la personne chargée de la protection des données.*
- **Moins de données ?** Les traces notent le chemin d'un appel, jamais la question. Les secrets sont masqués avant le modèle.
- **Ce que nous nous interdisons** : juger le travail d'un collègue à partir des journaux. Ce serait un autre système, à haut risque.

## 3. Que peut-il arriver aux personnes ?

| Risque | Gravité | Mesure | Reste |
|---|---|---|---|
| Une question gênante est relue des mois plus tard | 3 | oubli après 30 jours (R4) | les sauvegardes |
| Un souvenir faux suit quelqu'un | 3 | liste lisible, effacement (R5) | un seul carnet pour tous |
| Un journal révèle les horaires d'un collègue | 3 | usage interdit, écrit au registre | rien ne l'empêche techniquement |

La dernière ligne est inconfortable. Elle est vraie, donc elle est écrite.

## 4. Les personnes

L'équipe est informée par la page de l'assistant : « Vous parlez à un programme. Vos questions sont gardées 30 jours. » Demandes d'accès et d'effacement : un mois au plus pour répondre.

## 5. Avis et décision

- Personne chargée de la protection des données : *avis à recueillir*.
- Équipe concernée : *à consulter avant la prochaine revue*.
- Décision : le service continue, avec les trois actions datées de `plan.md`.
