Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Un logiciel de facturation doit vous prévenir dès qu'une facture arrive. Vous utilisez : *(objectif : connaître)*

- A. un horaire toutes les minutes
- B. un webhook
- C. une boucle
- D. un nœud d'attente

**2.** Le nœud qui choisit un chemin selon le montant est : *(objectif : connaître)*

- A. une transformation
- B. un déclencheur
- C. une branche
- D. une corbeille

**3.** Une action planifiée à 2 h 30, heure de Paris, le jour du passage à l'heure d'été : *(objectif : connaître)*

- A. tombe à une heure qui n'existe pas
- B. a lieu deux fois
- C. a lieu normalement
- D. a toujours lieu à 3 h 30

**4.** Dans n8n, trois éléments entrent dans un nœud HTTP. En général, il fait : *(objectif : expliquer)*

- A. un appel
- B. aucun appel
- C. neuf appels
- D. trois appels

**5.** Le nœud `http request` de Node-RED reçoit un code 503 : *(objectif : expliquer)*

- A. le nœud `catch` se déclenche
- B. il réessaie trois fois
- C. il transmet le message, avec `statusCode`
- D. Node-RED s'arrête

**6.** Dify répond 200. Le workflow a : *(objectif : diagnostiquer)*

- A. forcément réussi
- B. peut-être échoué : il faut lire `data.status`
- C. forcément échoué
- D. été mis en file

**7.** « Continuer en cas d'erreur » est activé, sans branche derrière. Le risque est : *(objectif : diagnostiquer)*

- A. une donnée incomplète traitée comme une bonne
- B. un arrêt du serveur
- C. un essai de trop
- D. une exécution plus lente

**8.** La meilleure clé d'idempotence pour créer un dossier de facture est : *(objectif : développer)*

- A. l'heure de réception
- B. le numéro de l'envoi
- C. un nombre tiré au sort
- D. l'identifiant de la facture

**9.** Lequel de ces échecs mérite un nouvel essai automatique ? *(objectif : développer)*

- A. 422, montant manquant
- B. 503, service occupé
- C. 401, clé refusée
- D. 404, dossier inconnu

**10.** Ce qui se transporte le mieux d'une plateforme à une autre : *(objectif : concevoir)*

- A. l'export JSON
- B. les réglages des nœuds
- C. le contrat et les tests vus de l'extérieur
- D. l'historique des exécutions

# Questions ouvertes

**11.** (1,5 point) Pour chaque besoin, donnez la famille de nœud : relancer chaque lundi, garder seulement deux champs, traiter chaque pièce jointe, attendre un accord, ranger un document illisible. *(objectif : connaître)*

**12.** (1,5 point) Cinq factures arrivent ensemble, la troisième est illisible. Décrivez ce qui arrive aux quatre autres dans n8n, réglage par défaut, puis dans Node-RED avec un message par facture. *(objectif : expliquer)*

**13.** (1,5 point) Un service en panne reçoit 27 appels pour un seul document. Expliquez, puis corrigez. *(objectif : développer)*

**14.** (1,5 point) Votre plateforme annonce son arrêt dans quinze jours. Citez trois choses qui rendent le départ facile, et une décision à prendre le premier jour. *(objectif : concevoir)*

# Exercice de code

**15.** (4 points) Écrivez `livrer(document, appeler, jeter, dormir)`. *(objectif : développer)*

- `appeler(document, cle)` rend un code HTTP, ou lève `TimeoutError`.
- 200 ou 201 : rendez `"classé"`.
- 429, un code d'au moins 500, ou `TimeoutError` : réessayez. Trois essais **au plus**. Entre deux essais, `dormir(1)`, puis `dormir(2)`. Pas d'attente après le dernier.
- Tout autre code : aucun nouvel essai.
- En cas d'échec définitif : `jeter(document, raison)`, puis rendez `"en erreur"`. La raison contient le code ou le mot « délai ».
- Si `jeter` lève une exception, elle doit **remonter** à l'appelant.
- La clé est la même à chaque essai, et vient du document (`document["id"]`).

# Diagnostic

**16.** (3 points) Lundi matin, 40 factures sont arrivées, 39 dossiers existent. Toutes les exécutions sont vertes. Voici la seule ligne inhabituelle dans la base : *(objectif : diagnostiquer)*

```text
execution 8812   succès
  Extraire   entrée   {"id": "f-23", "texte": "FACTURE … Montant : 310,00 €"}
             sortie d'erreur  {"id": "f-23", "texte": "FACTURE …", "error": "timeout"}
  Vérifier   entrée   {"id": "f-23", "texte": "FACTURE …", "error": "timeout"}
             sortie   {"id": "f-23", "etat": "à trier"}
  Corbeille  essai 1 : 503   essai 2 : 503   essai 3 : 503   → continue
  Répondre   200 {"id": "f-23", "etat": "à trier"}
```

1. Où est la facture `f-23` ? Pourquoi l'exécution est-elle verte ?
2. Trouvez deux défauts du workflow.
3. Comment rejouez-vous `f-23`, et elle seule ? Pourquoi le renvoi est-il sans danger ?

# Conception

**17.** (3 points) Un cabinet médical veut trier 200 courriels par jour : rendez-vous, ordonnances, urgences. Deux secrétaires, un développeur une journée par semaine. *(objectif : concevoir)*

1. No-Code, code ou hybride ? Justifiez avec trois des onze critères, et une preuve à recueillir pour chacun.
2. Que devient un courriel que le modèle ne comprend pas ? Et une urgence mal classée ?
3. Citez deux mesures de sécurité indispensables.
