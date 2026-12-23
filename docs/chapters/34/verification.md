Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** vLLM sert un modèle entraîné par un autre éditeur. Il appartient à la couche : *(objectif : connaître)*

- A. fournisseur de modèle
- B. plateforme
- C. agent
- D. infrastructure

**2.** Dans une boucle d'agent, qui exécute réellement un outil ? *(objectif : expliquer)*

- A. le modèle
- B. la plateforme
- C. le fournisseur, sur ses serveurs, dans tous les cas
- D. l'utilisateur

**3.** Une API de forge renvoie le code 403 pour un projet. Vous concluez : *(objectif : diagnostiquer)*

- A. le projet est archivé
- B. le projet a été supprimé
- C. rien sur l'état du projet
- D. le projet est privé, avec certitude

**4.** Au format Messages, la consigne générale se place : *(objectif : développer)*

- A. dans un champ `system` à part
- B. dans un message de rôle `system`
- C. dans le premier résultat d'outil
- D. dans le nom du modèle

**5.** Quand faut-il fixer les poids d'une grille de choix ? *(objectif : concevoir)*

- A. après avoir vu les notes
- B. avant de noter les candidats
- C. seulement en cas d'égalité
- D. jamais, ils sont inutiles

**6.** Un modèle « à poids ouverts » garantit : *(objectif : connaître)*

- A. la publication des données d'entraînement
- B. un usage commercial toujours libre
- C. la possibilité de télécharger ses paramètres
- D. l'absence de biais

**7.** Un modèle est « déprécié ». Aujourd'hui, vos appels : *(objectif : connaître)*

- A. échouent
- B. fonctionnent, jusqu'à une date annoncée
- C. passent à un autre modèle sans prévenir
- D. deviennent gratuits

**8.** Trois services achetés à trois éditeurs tombent ensemble. L'explication la plus probable est : *(objectif : diagnostiquer)*

- A. une coïncidence
- B. une attaque
- C. ils reposent sur le même modèle
- D. un problème de navigateur

**9.** Quel lien avec un fournisseur se réduit surtout avec un jeu d'évaluation à vous ? *(objectif : concevoir)*

- A. le format de l'API
- B. les prompts réglés pour un modèle
- C. la facturation
- D. l'export des données

**10.** Dans un tableau comparatif, une information n'a pas pu être vérifiée. Vous écrivez : *(objectif : développer)*

- A. la valeur la plus probable
- B. zéro
- C. rien, en supprimant la ligne
- D. « non vérifié », avec la date de l'essai

# Questions ouvertes

**11.** « Nous utilisons OpenAI. » Donnez trois situations différentes que cette phrase peut décrire, et une information qui change dans chacune. *(2 points, objectif : expliquer)*

**12.** Un projet compte 60 000 étoiles et son dépôt est archivé. Expliquez pourquoi les deux faits sont compatibles, et ce que vous en faites. *(2 points, objectif : diagnostiquer)*

**13.** Pourquoi ne faut-il pas prévoir un remplaçant pour *chaque* composant ? *(1 point, objectif : concevoir)*

**14.** Quelle différence y a-t-il entre un agent et une plateforme qui permet d'en construire ? *(1 point, objectif : expliquer)*

# Exercice de code

**15.** Écrivez une fonction `classer(candidats, poids)`. Chaque candidat possède `nom`, `etat` et `notes`, un dictionnaire qui associe un critère à une note de 0 à 5. La fonction écarte les projets archivés et ceux dont une note manque, puis renvoie les autres par moyenne pondérée décroissante. Une égalité est départagée par le nom. Justifiez le traitement d'une note absente. *(4 points, objectif : développer)*

# Diagnostic

**16.** Depuis minuit, un assistant échoue à chaque question. Voici son journal : *(3 points, objectif : diagnostiquer)*

```text
23:58:12 modele=assistant-4 code=200 duree=1840ms
00:00:07 modele=assistant-4 code=404 type=not_found_error essai=1
00:00:09 modele=assistant-4 code=404 type=not_found_error essai=2
00:00:13 modele=assistant-4 code=404 type=not_found_error essai=3
00:00:13 reponse="Le service est surchargé"
```

Quelle est la cause probable ? Quelles sont les deux erreurs du programme ? Comment prévenir ce cas ?

# Conception

**17.** Une mairie veut un assistant pour répondre aux questions des habitants. Les données ne doivent pas quitter ses serveurs. L'équipe compte une personne qui programme. Proposez une solution pour chacune des quatre couches, deux critères éliminatoires et un plan de sortie en trois lignes. *(3 points, objectif : concevoir)*
