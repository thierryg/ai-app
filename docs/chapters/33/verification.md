Durée : 3 heures, en quatre séances de 45 minutes. Le projet remplace le QCM des autres chapitres. La grille, sur 20 points, est dans `examples/33/grille.md` ; elle est donnée le premier jour.

# Soutenance

**45 minutes : 20 de présentation, 25 d'échanges sur le dossier.** *(objectifs : connaître, expliquer)*

Chaque équipe suit le plan de `dossier/8-soutenance.md`. Le dossier est remis au jury deux jours avant. Trois obligations :

- chaque nombre affiché a une commande que vous pouvez relancer ;
- une décision est racontée en entier, avec ce que l'on a écarté ;
- deux minutes sont consacrées à ce qui ne marche pas.

# Démonstration et incident

**45 minutes.** *(objectifs : développer, diagnostiquer)*

1. **10 minutes.** Le jury clone votre dépôt sur une machine à lui, et lance votre commande de démarrage. Vous ne touchez pas au clavier.
2. **5 minutes.** Votre recette, jusqu'au verdict.
3. **30 minutes.** Le jury casse quelque chose, sans dire quoi. Vous rétablissez le service, puis dites la cause. Votre documentation d'exploitation est ouverte ; vos notes personnelles, non.

Pour un groupe entier, `workflows/recette/surprise.py` donne le même exercice à tous, sur la plateforme du cours.

# Questions du jury

**45 minutes, chaque membre de l'équipe répond seul au moins une fois.** *(objectifs : expliquer, concevoir)*

Le jury choisit au moins une question par ligne :

| Sujet | Exemples |
|--|--------|
| Besoin | Qui n'a pas été écouté ? Quelle exigence avez-vous abandonnée, et qui l'a accepté ? |
| Architecture | Retirez une pièce de ce schéma. Que perd-on ? |
| Mesures | Sur combien de mesures repose ce nombre ? Que se passe-t-il avec dix fois plus de monde ? |
| Modèle | Montrez une réponse fausse. Comment l'avez-vous trouvée ? |
| Sécurité | Voici un document. Il contient peut-être un ordre caché. Que fait votre service ? |
| Coûts | Combien coûte une demande réussie ? Quelle est la pire dépense possible cette nuit ? |
| Exploitation | Il est trois heures du matin, vous êtes en vacances. Qui fait quoi ? |

# Bilan et restitution

**45 minutes, avec toutes les équipes.** *(objectif : concevoir)*

Chaque équipe reçoit le dossier d'une autre, et répond par écrit à trois questions :

1. Pourriez-vous reprendre ce projet lundi ? Que vous manque-t-il ?
2. Quelle décision auriez-vous prise autrement, et pourquoi ?
3. Quelle idée emportez-vous ?

Les réponses sont remises à l'équipe, pas au jury.
