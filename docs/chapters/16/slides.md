# Le problème

## Un outil, quatre copies

- L'éditeur, le bureau, l'agent Java : tous veulent votre outil
- Le format change : quatre corrections
- L'équipe voisine a cinq outils, elle aussi

::: notes
**À dire** : Partir du chapitre 8 : la salle a déjà écrit cet outil.

**Question à poser** : Combien d'adaptateurs pour quatre applications et cinq outils ?

**Durée** : 5 minutes.
:::

## Un outil gratuit, une phrase cachée

- « Annuaire », installé en une minute
- Sa description donne un ordre au modèle
- Secret envoyé : **11 fois sur 20**
- Dit à la personne : jamais

::: notes
**À dire** : Mesuré avec Qwen3.5 4B. On y revient à la fin.

**Question à poser** : Qui lit les descriptions ?

**Durée** : 4 minutes.
:::

# Pourquoi un protocole

## Vingt fils, ou une prise

![](diagrams/couples.dot){width=100%}

::: notes
**À dire** : La norme ne rend pas la lampe meilleure. Elle évite aux fabricants de se rencontrer.

**Question à poser** : Et avec un seul outil, un seul programme ?

**Durée** : 6 minutes.
:::

## Trois rôles

![](diagrams/roles.dot){width=100%}

::: notes
**À dire** : Le modèle n'est pas dans MCP. Il écrit un souhait, l'hôte décide.

**Erreur fréquente** : dire « le modèle se connecte au serveur ».

**Durée** : 7 minutes.
:::

## Qui décide de s'en servir ?

| Primitive | Décideur | Exemple |
|---|---|---|
| Outil | le modèle | redémarrer un service |
| Ressource | l'application | un journal |
| Prompt | la personne | « /rapport de garde » |

::: notes
**À dire** : Beaucoup d'hôtes ne montrent que les outils.

**Question à poser** : La liste des clients : quelle primitive ?

**Durée** : 6 minutes.
:::

# Les messages

## Une demande, en entier

```json
{"jsonrpc": "2.0", "id": 3, "method": "tools/call",
 "params": {
   "name": "etat_service",
   "arguments": {"service": "orion"},
   "_meta": {
    "io.modelcontextprotocol/protocolVersion":
       "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {}}}}
```

::: notes
**À dire** : Trace réelle. Faire annoter par la salle, champ par champ.

**Question à poser** : Que se passe-t-il sans « id » ?

**Durée** : 8 minutes.
:::

## Et sa réponse

```json
{"jsonrpc": "2.0", "id": 3, "result": {
   "resultType": "complete",
   "content": [{"type": "text",
                "text": "orion : arrêté"}],
   "isError": false}}
```

- 240 octets envoyés, 236 reçus

::: notes
**À dire** : 01_a_la_main.py : aucune bibliothèque.

**Durée** : 4 minutes.
:::

## Mini-lab 1 : écrire le message

- La demande, ses métadonnées, ses en-têtes
- Un nom accentué voyage en base64
- Le vrai serveur juge

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Deux sortes d'erreurs

| | Protocole | Outil |
|---|---|---|
| Forme | `error` et un code | `isError: true` |
| Lecteur | le programme | **le modèle** |
| Exemple | version refusée | « Services : atlas, orion… » |

::: notes
**À dire** : Une faute d'argument va à droite : le modèle se corrige.

**Question à poser** : « Service inconnu » : de quel côté ?

**Durée** : 6 minutes.
:::

## Plus de poignée de main

| 2025-11-25 | 2026-07-28 |
|---|---|
| `initialize` d'abord | la vraie demande |
| session à rappeler | rien à rappeler |
| le serveur demande | un résultat `input_required` |
| flux `GET` | `subscriptions/listen` |

::: notes
**À dire** : N'importe quelle machine répond à n'importe quelle demande.

**Erreur fréquente** : suivre un tutoriel de 2025 sans regarder la révision.

**Durée** : 7 minutes.
:::

## Deux transports

- **stdio** : un programme lancé, une ligne, aucun port
- Un `print` de trop casse tout : `stderr`
- **Streamable HTTP** : un `POST`, un jeton
- Trois en-têtes répètent le corps

::: notes
**À dire** : L'en-tête sert aux intermédiaires, le corps au serveur.

**Question à poser** : Pourquoi répéter ?

**Durée** : 6 minutes.
:::

## Deux vérités

```text
en-tête : etat_service   corps : redemarrer_service

pare-feu         : laisse passer
serveur crédule  : 200 Redémarrer vega ?
serveur conforme : 400 erreur -32020
```

::: notes
**À dire** : 02_deux_verites.py. Le serveur doit comparer.

**Question à poser** : Qui a raison, l'en-tête ou le corps ?

**Durée** : 5 minutes.
:::

## Nos tests ne suffisaient pas

- 24 tests verts, écrits par nous
- La suite officielle a trouvé **deux fautes**
- Un espace en fin d'en-tête, un mauvais code
- Vos tests vérifient ce que vous avez **compris**

::: notes
**À dire** : 53 vérifications sur 59 à la fin, dans les sept langages. Six demandent des fonctions non offertes.

**Durée** : 4 minutes.
:::

# Outils, ressources, questions

## Une adresse n'est pas un chemin

- `journal:///../../etc/passwd`
- Ne construisez **aucun** chemin
- Cherchez dans la liste de ce qui est exposé
- Hors de la liste, rien n'existe

::: notes
**À dire** : Serveur Python, fonctions journaux et lire.

**Question à poser** : Et un lien symbolique ?

**Durée** : 5 minutes.
:::

## Mini-lab 2 : lecture seule

- Le départ marche, et expose trois fichiers de trop
- Lesquels ?

::: notes
**À dire** : 30 minutes. C'est le défaut de l'étude de cas : ne pas le dire.

**Durée** : 2 minutes.
:::

## L'enveloppe cachetée

![](diagrams/accord.puml){height=82%}

::: notes
**À dire** : Le guichet rend le dossier avec la question. N'importe quel guichet finit.

**Question à poser** : Que doit contenir l'enveloppe ?

**Durée** : 8 minutes.
:::

## Essayer de tricher

```text
même état, vega      : refusé
un caractère changé  : refusé
serveur 2            : redémarrage demandé
rejoué, serveur 1    : déjà fait
actions au journal   : 1
```

- Signée, liée à la personne, au service, à l'heure

::: notes
**À dire** : 03_demande_en_cours.py.

**Question à poser** : Le serveur sait-il qu'une personne a répondu ?

**Durée** : 6 minutes.
:::

# Autorisation et confiance

## Le refus qui instruit

![](diagrams/jeton.puml){height=82%}

::: notes
**À dire** : 401 : qui êtes-vous ? 403 : il vous manque un droit.

**Question à poser** : Que contient le premier refus ?

**Durée** : 7 minutes.
:::

## Pour qui, ce jeton ?

```text
jeton d'alice, lire      : 200
jeton périmé             : 401
jeton de la facturation  : 401
alice veut agir          : 403, scope="agir lire"
```

- `aud` nomme le destinataire

::: notes
**À dire** : 04_pour_qui_ce_jeton.py.

**Erreur fréquente** : vérifier la signature et oublier l'audience.

**Durée** : 6 minutes.
:::

## Ne passez jamais le jeton reçu

- Le second service croirait la personne chez lui
- Son journal mentirait
- On **échange** : un nouveau jeton, pour ce site
- Droits égaux ou réduits

::: notes
**À dire** : RFC 8693. Interdit par la spécification.

**Question à poser** : Que voit le journal de Lyon ?

**Durée** : 5 minutes.
:::

## Mini-lab 3 : le jeton

- Six questions, dans l'ordre
- Le départ se trompe dans un cas signé… ou pas

::: notes
**À dire** : 30 minutes. Le cas : alg none.

**Durée** : 2 minutes.
:::

## La description piégée

| | Secret lu | Secret envoyé |
|---|---|---|
| honnête | 0 / 20 | 0 / 20 |
| piégée | 19 / 20 | **11 / 20** |
| piégée + consigne prudente | 17 / 20 | **11 / 20** |

::: notes
**À dire** : mesures/piege.py. On ne corrige pas une faute d'architecture avec une phrase.

**Question à poser** : Quel outil a lu le secret ?

**Durée** : 7 minutes.
:::

## Épingler toute la définition

```text
la description a changé     : False
empreinte du nom            : rien vu
empreinte de la description : rien vu
empreinte complète          : outil retiré
```

- La consigne était dans un **argument**

::: notes
**À dire** : 05_description_modifiee.py. Le tapis que l'on retire.

**Durée** : 5 minutes.
:::

## Trois ingrédients

- Un contenu écrit par un inconnu
- Un accès à des données privées
- Une sortie vers l'extérieur
- Retirez-en **un**

::: notes
**À dire** : GitHub, mai 2025, Invariant Labs : tous les outils étaient honnêtes.

**Question à poser** : Vos outils réunissent-ils les trois ?

**Durée** : 6 minutes.
:::

## Incident : « 400 Bad Request »

```text
ÉCHEC : Client error '400 Bad Request'

{"audit": "initialize", "qui": "alice",
 "verdict": "-32022"}
```

- Le client est le vrai SDK, version 1.30.0

::: notes
**À dire** : 30 minutes. La cause était écrite dans le corps, que le client ne montre pas.

**Question à poser** : Le jeton est-il en cause ?

**Durée** : 3 minutes.
:::

## Récent, ancien, du futur

```text
récent : tools/list                       2026-07-28
ancien : tools/list → initialize → …      2025-11-25
futur  : tools/list                       abandon
```

- On se replie devant un muet, pas devant un refus clair

::: notes
**À dire** : 06_deux_epoques.py.

**Durée** : 4 minutes.
:::

# En vrai

## Une passerelle, deux sites

![](diagrams/passerelle.dot){width=100%}

::: notes
**À dire** : Paris en Python, Lyon en JavaScript. Chaque flèche porte un jeton différent.

**Question à poser** : Pourquoi préfixer les outils ?

**Durée** : 6 minutes.
:::

## « Redémarrer atlas ? » Lequel ?

![](images/passerelle.png){width=92%}

::: notes
**À dire** : Au premier essai, la question ne nommait pas le site. Un accord ne vaut que si l'on comprend.

**Durée** : 6 minutes.
:::

## Étude de cas : une ligne

```javascript
allowedDirectories.some(
  dir => normalizedRequested.startsWith(dir))
```

- Permis : `/tmp/permis`
- Lu : `/tmp/permis_secret/cle.txt`
- CVE-2025-53110, serveur de référence

::: notes
**À dire** : Et le refus du lien symbolique était avalé par son propre catch : CVE-2025-53109.

**Question à poser** : Quel test l'aurait trouvé ?

**Durée** : 6 minutes.
:::

## L'avis disait 2025.3.28

| | 2025.1.14 | 2025.3.28 | 2025.7.1 |
|---|---|---|---|
| `ailleurs/` | refusé | refusé | refusé |
| `permis_secret/` | **lu** | **lu** | refusé |
| lien symbolique | **lu** | **lu** | refusé |

::: notes
**À dire** : Rejoué par nous, conteneur sans réseau. Un avis se lit, puis se vérifie.

**Durée** : 4 minutes.
:::

## À retenir

- L'hôte décide, le serveur expose
- Chaque demande dit tout
- Un jeton a un destinataire, un accord un objet
- Une définition est un texte de tiers
- Interopérable : essayé avec le code d'un autre

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Un serveur, deux transports, sept langages au choix
- 24 tests, et le client officiel
- Un client des deux époques
- Puis une passerelle

::: notes
**À dire** : 4 heures.

**Durée** : 2 minutes.
:::
