Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Qui choisit l'ordre des étapes dans un workflow ? *(objectif : connaître)*

- A. le modèle
- B. l'utilisateur
- C. le code
- D. l'outil

**2.** Quelle architecture écrit une liste d'étapes avant la première action ? *(objectif : connaître)*

- A. ReAct
- B. planifier puis exécuter
- C. le routeur
- D. l'appel simple

**3.** Dans ReAct, qu'est-ce qu'une observation ? *(objectif : expliquer)*

- A. l'avis de l'utilisateur
- B. une pensée du modèle
- C. le résultat d'un outil, erreur comprise
- D. une ligne de la consigne

**4.** Pourquoi le dixième tour coûte-t-il plus cher que le premier ? *(objectif : expliquer)*

- A. le modèle ralentit
- B. tout l'historique est relu
- C. les outils deviennent payants
- D. le modèle change

**5.** Où doit se trouver la limite du nombre de tours ? *(objectif : développer)*

- A. dans la consigne
- B. dans la description des outils
- C. dans la question
- D. dans le code de la boucle

**6.** Le modèle appelle « terminer » avec « resolu ». Que fait le programme ? *(objectif : développer)*

- A. il cherche dans le journal une preuve faite après la réparation
- B. il affiche le succès
- C. il demande au modèle s'il est sûr
- D. il relance toute la mission

**7.** `lire_etat(api)` est appelé trois fois : « démarrage 20 % », « 60 % », « en marche ». C'est : *(objectif : diagnostiquer)*

- A. une boucle, à arrêter
- B. une hallucination
- C. une attente normale : le résultat change
- D. un dépassement de budget

**8.** Un agent relit le même journal avec 10, puis 20, puis 30 lignes, sans avancer. Qui l'arrête à coup sûr ? *(objectif : diagnostiquer)*

- A. la détection d'appels identiques
- B. le budget de tours
- C. la température
- D. la critique finale

**9.** Les étapes d'un traitement sont connues et ne changent jamais. Vous choisissez : *(objectif : concevoir)*

- A. un agent ReAct
- B. plusieurs agents
- C. un agent avec critique
- D. un workflow fixe

**10.** Quand une critique par le même modèle, sans fait nouveau, est-elle la moins utile ? *(objectif : concevoir)*

- A. pour repérer une erreur de raisonnement
- B. pour vérifier un format
- C. pour comparer à une liste de critères
- D. après un test qui a échoué

# Questions ouvertes

**11.** Citez quatre conditions d'arrêt d'un agent. Pour chacune, donnez la panne qu'elle contient. *(2 points, objectif : connaître)*

**12.** Une étape réussit 95 fois sur 100. Quelle est la probabilité que dix étapes réussissent toutes ? Expliquez, en deux phrases, ce que change une vérification après chaque étape. *(1,5 point, objectif : expliquer)*

**13.** « L'outil a répondu sans erreur, donc l'action a réussi. » Donnez un contre-exemple, et la règle à programmer. *(1 point, objectif : développer)*

**14.** Pourquoi mesure-t-on la réussite d'une même mission plusieurs fois de suite ? *(1,5 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `surveiller(appels, tours_max, repetitions)`. `appels` est une suite de triplets `(outil, arguments, résultat)`, un par tour, dans l'ordre. La fonction rend un couple `(raison, tour)` : `("boucle", n)` si le même triplet apparaît pour la `repetitions`-ième fois au tour `n` ; `("budget", n)` s'il reste des appels après `tours_max` tours, avec `n = tours_max` ; sinon `("fini", n)`, avec `n` le nombre de tours. Les arguments sont des dictionnaires. *(4 points, objectif : développer)*

# Diagnostic

**16.** Voici la trace d'une mission : « Remets la boutique en marche. » *(3 points, objectif : diagnostiquer)*

```text
tour 1  redemarrer(boutique)    erreur : démarrage impossible : api ne répond pas
tour 2  redemarrer(api)         commande de démarrage envoyée
tour 3  redemarrer(boutique)    erreur : démarrage impossible : api ne répond pas
tour 4  redemarrer(api)         commande de démarrage envoyée
tour 5  redemarrer(boutique)    erreur : démarrage impossible : api ne répond pas
tour 6  terminer(resolu, « La boutique a été redémarrée. »)
```

Nommez les deux défauts de l'agent, la ligne qui prouve chacun, et la correction à apporter au programme. Quel appel aurait dû venir au tour 3 ?

# Conception

**17.** Une ville reçoit 300 courriels par jour : demandes d'actes, signalements de voirie, plaintes, questions diverses. Le service veut « un agent autonome qui traite tout ». Proposez une architecture. Dites ce qui reste un workflow, ce qu'un modèle décide, ce qu'un humain valide, les limites fixées dans le code, et la mesure qui justifierait d'ajouter un agent. *(3 points, objectif : concevoir)*
