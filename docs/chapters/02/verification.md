Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 1 point chacune.

**1.** Vous affichez un texte produit mot à mot par un modèle. Le protocole le plus adapté est : *(objectif : connaître)*

- A. SSE
- B. GraphQL
- C. gRPC, depuis un navigateur
- D. une requête REST par mot

**2.** Dans une architecture hexagonale, l'interface `Depot` appartient : *(objectif : expliquer)*

- A. à l'adaptateur PostgreSQL
- B. au serveur HTTP
- C. au domaine
- D. à la bibliothèque SQL

**3.** Quel code ne doit pas déclencher de reprise ? *(objectif : développer)*

- A. 503
- B. 429
- C. 401
- D. aucune réponse

**4.** Pourquoi ajouter du hasard à l'attente ? *(objectif : diagnostiquer)*

- A. pour réduire la latence de chaque appel
- B. pour chiffrer les échanges
- C. pour économiser des jetons
- D. pour éviter que tous les clients reviennent ensemble

**5.** 40 demandes arrivent par seconde et chacune dure 0,5 seconde. Combien sont en cours en moyenne ? *(objectif : développer)*

- A. 8
- B. 20
- C. 40
- D. 80

**6.** Quel changement d'API est compatible ? *(objectif : concevoir)*

- A. renommer un champ de la réponse
- B. rendre un champ de la requête obligatoire
- C. ajouter un champ facultatif à la requête
- D. retirer un champ inutilisé

# Questions ouvertes

**7.** Un client n'a pas reçu de réponse à une demande de paiement. Expliquez pourquoi il ne peut pas conclure, et comment l'API peut l'aider. *(2 points, objectif : concevoir)*

**8.** Dessinez les trois états d'un disjoncteur et nommez chaque transition. *(2 points, objectif : expliquer)*

# Exercice de code

**9.** Écrivez une fonction `attente(essai, base, maximum, minimum)` qui renvoie la durée à attendre avant la reprise suivante. Elle double à chaque essai, est tirée au hasard entre la moitié et la totalité, et respecte le maximum. `minimum` provient de `Retry-After`. Précisez lequel l'emporte si `minimum` dépasse `maximum`, et justifiez. *(4 points, objectif : développer)*

# Diagnostic

**10.** Voici le nombre d'appels reçus chaque seconde par un serveur de modèle, après une coupure de deux secondes : *(3 points, objectif : diagnostiquer)*

```text
100 100 0 100 0 0 0 100 0 0 0 0 0 0 0 100
```

Que se passe-t-il ? Quelle correction proposez-vous ? À quoi doit ressembler la nouvelle courbe ?

# Conception

**11.** Une API possède `POST /v1/resumes`, qui reçoit un texte et renvoie un résumé en 20 secondes en moyenne. Les utilisateurs rechargent souvent la page. Proposez une évolution du contrat : chemins, codes, en-têtes. Est-elle compatible avec `/v1` ? *(3 points, objectif : concevoir)*
