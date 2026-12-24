Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Un agent d'accueil comprend la demande, puis s'efface devant un expert. C'est : *(objectif : connaître)*

- A. un débat
- B. un tableau noir
- C. un passage de relais
- D. un essaim

**2.** Des parts indépendantes, une seule réponse à la fin. Vous prenez : *(objectif : connaître)*

- A. un superviseur
- B. un essaim
- C. un débat
- D. une chaîne de relais

**3.** Dans un tableau noir, les agents communiquent : *(objectif : connaître)*

- A. par un juge
- B. deux à deux
- C. par un chef
- D. par un état partagé

**4.** Lire une valeur dans une base, d'un coup : *(objectif : expliquer)*

- A. A2A
- B. MCP
- C. les deux, l'un après l'autre
- D. ni l'un ni l'autre

**5.** Que ne trouve-t-on pas dans une Agent Card ? *(objectif : expliquer)*

- A. l'adresse et la version
- B. les compétences
- C. les outils internes de l'agent
- D. le moyen de s'identifier

**6.** La réponse à `SendMessage` s'est perdue. Vous renvoyez : *(objectif : développer)*

- A. un message avec le même `messageId`
- B. un message avec un nouveau `messageId`
- C. `CancelTask`, sans identifiant
- D. rien, la tâche est perdue

**7.** Un résultat arrive après l'annulation. L'agent : *(objectif : développer)*

- A. passe la tâche à COMPLETED
- B. crée une nouvelle tâche
- C. rend une erreur au modèle
- D. jette le résultat

**8.** Quarante tâches COMPLETED, un seul `contextId`, aucune réponse. Vous cherchez : *(objectif : diagnostiquer)*

- A. un modèle trop petit
- B. deux agents qui se renvoient la demande
- C. un jeton périmé
- D. un agent trop lent

**9.** Le rédacteur propose une action interdite. Le fautif est : *(objectif : diagnostiquer)*

- A. toujours le rédacteur
- B. le modèle
- C. le premier maillon qui a reçu l'interdiction et ne l'a pas transmise
- D. le superviseur

**10.** Chaque étape dépend de la précédente. L'agent seul est déjà bon. Vous : *(objectif : concevoir)*

- A. gardez l'agent seul
- B. ajoutez un agent par étape
- C. ajoutez un débat
- D. passez à A2A

# Questions ouvertes

**11.** (1,5 point) Citez trois organisations multi-agents. Pour chacune, un besoin et un risque. *(objectif : connaître)*

**12.** (1,5 point) Un superviseur demande à l'agent d'un fournisseur de préparer un devis. Cet agent consulte son stock. Où est A2A, où est MCP ? Donnez deux différences entre les deux. *(objectif : expliquer)*

**13.** (1,5 point) Que doit faire un superviseur quand son délai est dépassé ? Que se passe-t-il s'il se contente de partir ? *(objectif : développer)*

**14.** (1,5 point) Une équipe obtient 22 causes justes sur 24, et zéro bonne réponse à « qui est tombé en premier ? ». Expliquez comment c'est possible, et comment vous trouvez le message fautif. *(objectif : diagnostiquer)*

# Exercice de code

**15.** (4 points) Écrivez `suivre(appeler, message, delai, horloge, dormir)`. *(objectif : développer)*

- `appeler(methode, params)` rend le résultat, ou lève `ConnectionError`.
- Envoyez le message avec `returnImmediately`. En cas de coupure, un seul second essai, avec le même message.
- Interrogez la tâche jusqu'à un état final ou une attente.
- Après `delai` secondes, annulez, et rendez `(None, "délai dépassé")`.
- Rendez `(artefacts, None)` pour COMPLETED, sinon `(None, état)`.

`horloge()` rend des secondes, `dormir(s)` attend.

# Diagnostic

**16.** (3 points) Un collègue ajoute un agent « valideur ». Depuis, chaque enquête dure deux minutes de plus et coûte le double. Aucune erreur. Voici le journal : *(objectif : diagnostiquer)*

```text
t-01 contexte c-9 lecteur   COMPLETED  trajet=[superviseur]
t-02 contexte c-9 valideur  COMPLETED  trajet=[superviseur]
t-03 contexte c-9 lecteur   COMPLETED  trajet=[valideur]
t-04 contexte c-9 valideur  COMPLETED  trajet=[lecteur]
t-05 contexte c-9 lecteur   COMPLETED  trajet=[valideur]
… 24 lignes de même forme, puis arrêt : budget épuisé
```

1. Que se passe-t-il ?
2. Les agents ont bien un champ `trajet`. Pourquoi ne protège-t-il pas ?
3. Donnez deux corrections, et une alerte.

# Conception

**17.** (3 points) Une mairie veut traiter les demandes d'urbanisme : lire le dossier, vérifier dix règles indépendantes, consulter l'agent d'un organisme extérieur, rédiger un avis. Un agent seul réussit 70 % des dossiers. *(objectif : concevoir)*

1. Un ou plusieurs agents ? Dites quelles parts sont indépendantes. (1 point)
2. Dessinez l'organisation. Placez MCP, A2A, et la personne. (1 point)
3. Quelle mesure ferez-vous avant de décider, et quel critère écrivez-vous d'avance ? (1 point)
