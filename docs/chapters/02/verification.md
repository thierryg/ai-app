Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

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

**7.** Que contient la partie centrale d'un JWT ? *(objectif : connaître)*

- A. des données chiffrées
- B. le mot de passe de l'utilisateur
- C. des données lisibles par tous
- D. la clé du serveur

**8.** Dans un flux SSE, qu'est-ce qui termine un événement ? *(objectif : expliquer)*

- A. une ligne vide
- B. le mot `END`
- C. la fermeture de la connexion
- D. un octet nul

**9.** La page de profil ralentit quand le service de recommandations est lent. La cause probable est : *(objectif : diagnostiquer)*

- A. un jeton expiré
- B. une réserve de connexions partagée
- C. un schéma OpenAPI incomplet
- D. une base trop petite

**10.** Trois couches réessaient chacune trois fois au total. Combien d'appels au pire pour une demande ? *(objectif : développer)*

- A. 3
- B. 9
- C. 12
- D. 27

# Questions ouvertes

**11.** Un client n'a pas reçu de réponse à une demande de paiement. Expliquez pourquoi il ne peut pas conclure, et comment l'API peut l'aider. *(2 points, objectif : concevoir)*

**12.** Dessinez les trois états d'un disjoncteur et nommez chaque transition. *(2 points, objectif : expliquer)*

**13.** Vous disposez de 10 secondes pour répondre, et de trois appels successifs. Pourquoi donner 10 secondes de délai à chacun est-il une erreur ? *(1 point, objectif : développer)*

**14.** Donnez deux avantages concrets d'un domaine qui n'importe ni HTTP ni SQL. *(1 point, objectif : expliquer)*

# Exercice de code

**15.** Écrivez une fonction `attente(essai, base, maximum, minimum)` qui renvoie la durée à attendre avant la reprise suivante. Elle double à chaque essai, est tirée au hasard entre la moitié et la totalité, et respecte le maximum. `minimum` provient de `Retry-After`. Précisez lequel l'emporte si `minimum` dépasse `maximum`, et justifiez. *(4 points, objectif : développer)*

# Diagnostic

**16.** Voici le nombre d'appels reçus chaque seconde par un serveur de modèle, après une coupure de deux secondes : *(3 points, objectif : diagnostiquer)*

```text
100 100 0 100 0 0 0 100 0 0 0 0 0 0 0 100
```

Que se passe-t-il ? Quelle correction proposez-vous ? À quoi doit ressembler la nouvelle courbe ?

# Conception

**17.** Une API possède `POST /v1/resumes`, qui reçoit un texte et renvoie un résumé en 20 secondes en moyenne. Les utilisateurs rechargent souvent la page. Proposez une évolution du contrat : chemins, codes, en-têtes. Est-elle compatible avec `/v1` ? *(3 points, objectif : concevoir)*
