Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Qui possède les clients MCP ? *(objectif : connaître)*

- A. le modèle
- B. le serveur
- C. l'hôte
- D. le registre

**2.** Quelle primitive est choisie par le modèle ? *(objectif : connaître)*

- A. l'outil
- B. la ressource
- C. le prompt
- D. la notification

**3.** Un message JSON-RPC sans `id` est : *(objectif : connaître)*

- A. une erreur
- B. une notification
- C. une réponse
- D. une session

**4.** Dans la révision 2026-07-28, où est dite la version du protocole ? *(objectif : expliquer)*

- A. dans `initialize`
- B. dans la session
- C. dans l'adresse du serveur
- D. dans chaque demande

**5.** Le service demandé n'existe pas. Que rend un bon outil ? *(objectif : expliquer)*

- A. `-32603`
- B. un résultat vide
- C. `isError: true`, avec la liste des services
- D. le statut 500

**6.** Pour finir une demande `input_required`, le client envoie : *(objectif : développer)*

- A. la réponse seule
- B. la demande entière, la réponse et l'état reçu
- C. un nouveau `initialize`
- D. un numéro de session

**7.** Un serveur `stdio` marche à la main et bloque son hôte. Que cherchez-vous d'abord ? *(objectif : diagnostiquer)*

- A. un texte parasite sur la sortie standard, ou une sortie non vidée
- B. un port fermé
- C. un jeton périmé
- D. un modèle trop petit

**8.** Réponse 401, jeton signé et non périmé. La cause probable ? *(objectif : diagnostiquer)*

- A. il manque un droit
- B. l'outil est inconnu
- C. le corps est trop long
- D. il est destiné à un autre service

**9.** Que faut-il épingler pour voir un changement de définition ? *(objectif : concevoir)*

- A. le nom
- B. la description
- C. toute la définition
- D. l'adresse du serveur

**10.** Votre serveur doit appeler un second service au nom de la personne. Vous : *(objectif : concevoir)*

- A. transmettez son jeton
- B. échangez son jeton contre un autre, pour ce service
- C. utilisez un compte administrateur
- D. demandez son mot de passe

# Questions ouvertes

**11.** Nommez les trois rôles de MCP, et dites pour chacun ce qu'il ne voit pas. *(1,5 point, objectif : connaître)*

**12.** Annotez cet échange : que veut le serveur, que contient `requestState`, et qu'envoie le client ensuite ? *(1,5 point, objectif : expliquer)*

```json
{"jsonrpc": "2.0", "id": 7, "result": {"resultType": "input_required",
  "inputRequests": {"accord": {"method": "elicitation/create",
    "params": {"mode": "form", "message": "Supprimer la sauvegarde du 3 mars ?"}}},
  "requestState": "eyJhbGciOi…"}}
```

**13.** Un pare-feu lit `Mcp-Name` et bloque `supprimer`. Un client passe quand même. Comment ? Qui devait l'arrêter ? *(1,5 point, objectif : diagnostiquer)*

**14.** Un collègue propose : « Écrivons dans la consigne de ne pas obéir aux descriptions d'outils. » Que répondez-vous, avec un chiffre du cours et deux mesures plus sûres ? *(1,5 point, objectif : concevoir)*

# Exercice de code

**15.** Écrivez une fonction `traiter(message)`, en Python, pour un serveur `stdio` à un outil, `additionner(a, b)`. *(4 points, objectif : développer)*

- Elle rend un dictionnaire, ou `None` pour une notification.
- Version différente de `2026-07-28`, ou absente : erreur `-32022`.
- Méthodes : `tools/list` et `tools/call`. Toute autre : `-32601`. Outil inconnu : `-32602`.
- `a` ou `b` n'est pas un entier : erreur d'**outil**, pas de protocole.

Vous pouvez supposer que `message` est un dictionnaire bien formé.

# Diagnostic

**16.** Depuis que l'équipe a placé un second serveur derrière le répartiteur, une confirmation sur deux échoue. *(3 points, objectif : diagnostiquer)*

```text
10:01:02 s1 tools/call archiver qui=alice verdict=demande
10:01:09 s2 tools/call archiver qui=alice verdict=-32602 etat refuse
10:03:40 s1 tools/call archiver qui=alice verdict=demande
10:03:44 s1 tools/call archiver qui=alice verdict=ok
10:05:12 s2 tools/call archiver qui=bob   verdict=demande
10:05:15 s1 tools/call archiver qui=bob   verdict=-32602 etat refuse
```

Quelle est la règle qui sépare les succès des échecs ? Donnez deux causes possibles et le geste qui les départage. Pourquoi « toujours envoyer la même personne au même serveur » est-elle une mauvaise réparation ?

# Conception

**17.** Une mairie veut exposer son logiciel de réservation de salles par MCP : consulter les disponibilités, réserver, annuler. Des habitants l'utiliseront depuis l'assistant de leur choix. Remplissez la fiche : outils et droits, contenu écrit par des inconnus, accords, répétition d'une demande, limites, journal, et ce qui se passe si l'hôte est malhonnête. *(3 points, objectif : concevoir)*
