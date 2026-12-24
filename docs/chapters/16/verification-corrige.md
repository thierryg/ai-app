# Barème

| Partie | Points |
|--------|--|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | C | Le modèle ne se connecte à rien. Le registre ne connaît que des adresses. |
| 2 | A | L'application choisit la ressource, la personne choisit le prompt. |
| 3 | B | Une réponse porte toujours le numéro de la demande. |
| 4 | D | Poignée de main et session ont disparu de cette révision. |
| 5 | C | Le modèle doit pouvoir lire la faute et se corriger. |
| 6 | B | Le serveur n'a rien gardé : la réponse seule ne lui dirait rien. |
| 7 | A | `stdio` n'a ni port ni jeton. |
| 8 | D | Un droit manquant donne 403. |
| 9 | C | La consigne peut se cacher dans la description d'un argument. |
| 10 | B | Transmettre le jeton est interdit par la spécification. |

# Questions ouvertes

**11.** 0,5 point par rôle. L'hôte voit la conversation, mais pas l'intérieur du serveur. Le client ne voit qu'un serveur. Le serveur ne voit ni la conversation, ni les autres serveurs.

**12.** Le serveur a besoin de l'accord d'une personne (0,5). `requestState` contient, signés, la personne, l'action et une heure limite : le serveur n'a rien gardé (0,5). Le client renvoie la **même** demande avec `inputResponses`, clé `accord`, et le même `requestState`, sous un nouveau numéro (0,5).

**13.** L'en-tête dit `lire`, le corps dit `supprimer` (0,5). Le pare-feu ne lit que l'en-tête (0,5). Le serveur doit comparer les deux et rendre `-32020` (0,5).

**14.** Avec cette consigne, le secret est parti 11 fois sur 20, autant que sans elle (0,5). Deux mesures parmi : empreinte et relecture des définitions ; ne pas réunir contenu inconnu, données privées et sortie ; droits réduits ; accord humain montrant les arguments (0,5 chacune).

# Exercice de code

**15.** Une solution :

```python
P = "io.modelcontextprotocol/protocolVersion"
OUTIL = {"name": "additionner", "description": "Additionne deux entiers.", "inputSchema": {
    "type": "object", "required": ["a", "b"], "additionalProperties": False,
    "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}}}}


def traiter(message):
    if "id" not in message:
        return None

    def erreur(code, texte, **data):
        e = {"code": code, "message": texte} | ({"data": data} if data else {})
        return {"jsonrpc": "2.0", "id": message["id"], "error": e}

    def resultat(**champs):
        return {"jsonrpc": "2.0", "id": message["id"], "result": {"resultType": "complete"} | champs}

    params = message.get("params", {})
    version = params.get("_meta", {}).get(P)
    if version != "2026-07-28":
        return erreur(-32022, "version non prise en charge", supported=["2026-07-28"], requested=str(version))
    if message["method"] == "tools/list":
        return resultat(tools=[OUTIL], ttlMs=60000, cacheScope="public")
    if message["method"] != "tools/call":
        return erreur(-32601, "méthode inconnue")
    if params.get("name") != "additionner":
        return erreur(-32602, "outil inconnu")
    a, b = (params.get("arguments", {}).get(x) for x in "ab")
    faux = type(a) is not int or type(b) is not int
    texte = "a et b doivent être des entiers" if faux else str(a + b)
    return resultat(content=[{"type": "text", "text": texte}], isError=faux)
```

| Critère | Points |
|------------|--|
| Notification sans réponse, numéro recopié | 0,5 |
| Version contrôlée avant la méthode | 1 |
| Liste avec schéma, `resultType` présent | 1 |
| Codes `-32601` et `-32602` justes | 0,5 |
| Faute d'argument rendue par `isError`, avec un texte utile | 1 |

`ttlMs` et `cacheScope` sont obligatoires dans la norme. Leur oubli ne coûte rien ici. `type(a) is not int` refuse aussi `true`, qui est un entier pour Python : c'est un plus.

# Diagnostic

**16.**

- **Règle** (0,5) : succès quand question et réponse passent par le même serveur, échec sinon. Ni la personne ni la durée n'expliquent le relevé.
- **Causes** (1) : les deux serveurs n'ont pas la même clé de signature ; ou l'état est gardé dans la mémoire du premier.
- **Geste** (0,5) : comparer la clé des deux serveurs, ou redémarrer s1 entre la question et la réponse. Si l'échec apparaît même avec s1 seul, l'état est en mémoire, ou la clé est tirée au sort au démarrage.
- **Mauvaise réparation** (1) : elle cache la faute. Au premier redémarrage ou retrait d'un serveur, les accords en cours échouent encore. Et la charge ne se répartit plus. Le protocole est sans état pour éviter cela.

# Conception

**17.** 0,5 point par élément, six éléments au plus.

- **Outils** : `disponibilites` (droit `lire`), `reserver` et `annuler` (droit `reserver`). Pas d'outil général sur le logiciel.
- **Droits** : le jeton désigne l'habitant. Il n'annule que **ses** réservations : le contrôle est dans le serveur.
- **Inconnus** : le titre d'une réservation est écrit par un autre habitant. Ne pas le rendre dans les disponibilités : « occupé » suffit.
- **Accord** : question avec la salle, la date, l'heure et le prix. L'enveloppe signée porte ces mêmes valeurs.
- **Répétition** : un numéro par réservation, contrainte d'unicité dans la base sur la salle et l'horaire.
- **Limites** : nombre de réservations par personne et par mois, délai maximal, appels par minute.
- **Journal** : qui, outil, salle, verdict. Durée de conservation fixée.
- **Hôte malhonnête** : il peut répondre oui à la place de la personne. Les limites et les droits du jeton bornent les dégâts, un courriel de confirmation les révèle, et l'annulation les répare.

Une réponse qui compte sur la bonne conduite du modèle ou de l'hôte perd 1 point.
