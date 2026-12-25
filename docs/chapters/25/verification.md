Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation de Kubernetes est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quel objet donne un nom et une adresse fixes à des pods qui changent ? *(objectif : connaître)*

- A. Le Deployment
- B. Le Service
- C. Le Secret
- D. Le nœud

**2.** Pourquoi un StatefulSet pour la base ? *(objectif : connaître)*

- A. Il est plus rapide
- B. Il chiffre les données
- C. Il sauvegarde la base chaque nuit
- D. Chaque pod garde son nom et son disque

**3.** Argo CD, avec `selfHeal`. Quelqu'un passe à la main de deux à cinq copies. *(objectif : expliquer)*

- A. Le cluster revient à deux copies
- B. Le cluster garde cinq copies
- C. Argo CD écrit « 5 » dans Git
- D. Argo CD s'arrête et attend une personne

**4.** Quelle est la différence majeure entre pousser depuis la CI et tirer depuis le cluster ? *(objectif : expliquer)*

- A. Tirer est plus rapide
- B. Pousser ne marche pas avec Helm
- C. En tirant, aucune clé du cluster ne sort du cluster
- D. En tirant, Git devient inutile

**5.** La base tombe deux minutes. Que doit répondre la sonde de **vie** de l'API ? *(objectif : développer)*

- A. Échec, pour prévenir
- B. Succès : l'API n'est pas coincée
- C. Rien, on la désactive
- D. Un code 302

**6.** Une image est nommée `equipe/api:3`, sans registre. *(objectif : développer)*

- A. Le cluster la cherche sur Docker Hub
- B. Le cluster la construit
- C. Le cluster demande laquelle prendre
- D. L'erreur est signalée par YAML

**7.** Un pod est `Pending` depuis dix minutes. Où regardez-vous d'abord ? *(objectif : diagnostiquer)*

- A. Ses journaux
- B. La console du modèle
- C. Le code de l'application
- D. Ses événements

**8.** Un pod est `Running`, `0/1`. Que sait-on ? *(objectif : diagnostiquer)*

- A. Il est vivant, mais ne se dit pas prêt
- B. Son image est introuvable
- C. Aucun nœud ne convient
- D. Il a dépassé sa mémoire

**9.** La base a une réplique, à jour à la seconde. Faut-il des sauvegardes ? *(objectif : concevoir)*

- A. Non, la réplique suffit
- B. Seulement si la base est grosse
- C. Oui : une table effacée l'est aussi sur la réplique
- D. Oui, car la réplique est plus lente

**10.** Combien de nœuds de contrôle pour survivre à la perte d'un seul ? *(objectif : concevoir)*

- A. Un
- B. Deux
- C. Trois
- D. Quatre au minimum

# Questions ouvertes

**11.** (1,5 point) Expliquez à une personne non informaticienne la différence entre commander et décrire. Donnez un avantage, et un inconvénient, de la seconde méthode.

**12.** (1,5 point) « Le cluster est vert, donc la nouvelle version est bonne. » Donnez deux raisons différentes de ne pas conclure.

**13.** (1,5 point) Pourquoi l'autoscaler qui convient à une API déçoit-il avec un serveur de modèle ? Proposez deux remèdes.

**14.** (1,5 point) Une équipe chiffre ses secrets en base64 et les range dans Git. Que lui dites-vous ? Que doit-elle faire **aujourd'hui**, dans quel ordre ?

# Exercice de code

**15.** (4 points) Écrivez `bilan(ecritures, sauvegardes, sinistre, retour, rpo, rto)`. *(objectif : développer)*

Toutes les dates sont des nombres, en secondes. `ecritures` est la liste des dates d'écriture. Chaque sauvegarde est un dictionnaire : `debut`, `fin`, `relue` (vrai ou faux), `lieu` (`"cluster"` ou `"dehors"`).

Une sauvegarde est **utilisable** si elle était finie au moment du sinistre, si elle a été relue, et si elle est hors du cluster. Elle contient ce qui était écrit à son **début**, inclus.

Rendez un dictionnaire :

- `"perdues"` : le nombre d'écritures perdues, jusqu'au sinistre inclus ;
- `"recul"` : la durée entre le début de la sauvegarde choisie et le sinistre, ou `None` s'il n'y en a aucune ;
- `"arret"` : la durée jusqu'au retour ;
- `"tenus"` : `True` si le recul ne dépasse pas `rpo` **et** si l'arrêt ne dépasse pas `rto`.

# Diagnostic

**16.** (3 points) Une montée de version ne finit pas. *(objectif : diagnostiquer)*

```text
$ kubectl get deploy,pod
deployment.apps/recherche   2/2   1   2   41d

recherche-6c9d-aaaaa   1/1   Running            0   3d
recherche-6c9d-bbbbb   1/1   Running            0   3d
recherche-7f41-ccccc   0/1   CrashLoopBackOff   9   24m

$ kubectl describe pod recherche-7f41-ccccc
  Limits:    memory: 512Mi
  Liveness:  http-get http://:http/pret period=10s #failure=3
  Last State: Terminated   Reason: Error   Exit Code: 143
  Warning  Unhealthy  Liveness probe failed: HTTP probe failed with statuscode: 503
  Normal   Killing    Container recherche failed liveness probe, will be restarted

$ kubectl logs recherche-7f41-ccccc --previous
09:12:04 chargement de l'index, 4,1 Go
09:12:31 chargement 34 %
09:12:34 SIGTERM reçu, arrêt
```

1. Le service est-il coupé pour les utilisateurs ? Justifiez avec une ligne.
2. Quelle est la cause ? Citez deux indices qui l'établissent, et un indice qui **écarte** le manque de mémoire.
3. Donnez la correction, avec des nombres.

# Conception

**17.** (3 points) Un hôpital de taille moyenne veut héberger chez lui un assistant qui résume des comptes rendus. Un serveur avec deux cartes graphiques, deux serveurs ordinaires, une équipe de deux personnes. L'établissement annonce : « perte de données : 15 minutes ; arrêt : 4 heures ». Proposez une architecture et un plan de reprise : orchestrateur ou non, répartition, montée de version du modèle, sauvegardes, exercice. Dites ce que vous **ne** promettez **pas**. *(objectif : concevoir)*
