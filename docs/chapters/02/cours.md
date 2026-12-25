# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Fondamental |
| Durée | 10 h encadrées (cours 3 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitre 01, bases de HTTP |
| Chapitres liés | 06 (flux des modèles), 09 (gateway), 16 (MCP), 20 (exécution durable) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les protocoles d'échange et leur usage | Associer six besoins au bon protocole |
| Expliquer | Expliquer l'inversion de dépendance | Justifier le sens de chaque flèche d'un schéma |
| Développer | Développer un client résilient | Tous les tests de panne passent |
| Diagnostiquer | Diagnostiquer une tempête de reprises | Montrer l'effet de l'attente sur une trace |
| Concevoir | Concevoir le contrat d'une API versionnée | Document OpenAPI valide, évolution compatible |

# Le problème

Votre client du chapitre 01 fonctionne. Vous le placez dans une application utilisée par cent personnes. Un matin, le serveur de modèle ralentit. Dix minutes plus tard, *toute* l'application est arrêtée, y compris les pages qui n'utilisent pas l'IA.

Que s'est-il passé ? Chaque page attendait le modèle. Les utilisateurs, impatients, ont rechargé. Le programme a réessayé, lui aussi. Le modèle, déjà lent, a reçu trois fois plus de demandes.

Un appel de modèle n'est pas un appel de fonction. Il est lent, il coûte, il échoue parfois, et il peut réussir *sans que vous le sachiez*.

**La question de ce chapitre** : comment construire une application qui reste debout quand ses dépendances tombent ?

# Concepts

## Où placer le métier ? L'architecture hexagonale

**La question.** Vous changez de fournisseur de modèle. Combien de fichiers devez-vous modifier ?

**L'intuition.** Une prise électrique. L'appareil ne sait pas si le courant vient du vent ou d'un barrage. Il exige seulement une forme de prise. L'image a une limite : une prise ne décrit que la forme, alors qu'un bon port décrit aussi les échecs possibles.

**Le mécanisme.** Le **domaine** contient les règles. Il déclare ses besoins sous forme d'interfaces, appelées **ports**. Des **adaptateurs** remplissent ces besoins avec une technique précise.

```{include="examples/02/exemples-cours/01_hexagone.py" lignes="8-20"}
```

Lisez les imports du fichier : le domaine n'utilise ni HTTP ni JSON. `resumer` reçoit un objet qui sait `completer`. Peu lui importe comment.

L'exécution utilise le même domaine avec deux adaptateurs :

```text
mémoire : [18 caractères reçus]
HTTP    : Écho : Résume : Un texte.
```

![Le sens des dépendances dans l'API du fil rouge](diagrams/hexagone.puml){#fig:hexagone width=85%}

::: arret
Dans la [](#fig:hexagone), la flèche de `DepotPostgres` va vers le domaine. Pourquoi pas l'inverse ?
:::

::: reponse
Le besoin est écrit dans le domaine. `DepotPostgres` doit donc connaître le domaine pour s'y conformer. Le domaine, lui, ignore que PostgreSQL existe. On peut remplacer la base sans toucher aux règles. C'est l'**inversion de dépendance**.
:::

**Le bénéfice immédiat** : les tests du domaine s'exécutent sans réseau ni base, en quelques millisecondes.

**Le coût** : davantage de fichiers et d'interfaces. Pour un script de cinquante lignes, c'est inutile. La structure se justifie quand une dépendance peut changer, tomber en panne ou coûter de l'argent. Un modèle de langage coche les trois cases.

::: retenir
Le métier déclare ses besoins. La technique s'y plie. Jamais l'inverse.
:::

## Choisir un protocole selon l'échange

![Deux questions pour choisir](diagrams/protocoles.dot){#fig:protocoles width=100%}

Ne partez pas de la technologie. Partez de l'échange : qui parle, et à qui ?

| Besoin | Protocole | Pourquoi |
|------------|------|--------------|
| API publique, ressources à lire et modifier | REST | compris partout, mise en cache par HTTP |
| Afficher un texte produit mot à mot | SSE | un sens suffit, passe par HTTP ordinaire |
| Conversation vocale, jeu, édition à plusieurs | WebSocket | les deux côtés parlent à tout moment |
| Services internes à fort trafic | gRPC | contrat typé, format binaire, flux intégrés |
| Écrans aux besoins très différents | GraphQL | le client choisit les champs |
| Appeler des outils, y compris sans réseau | JSON-RPC | minimal, fonctionne aussi sur l'entrée standard |

: Six besoins, six protocoles {#tbl:protocoles}

### SSE, le format des modèles

Un modèle produit son texte jeton par jeton. Avec SSE, le serveur garde la réponse HTTP ouverte et envoie chaque morceau. Voici exactement ce que reçoit le client :

```text
   0 ms  b'id: 1\ndata: Bon\n\n'
 101 ms  b'id: 2\ndata: jour\n\n'
 201 ms  b'id: 3\ndata:  !\n\n'
 301 ms  b'event: fin\ndata: {}\n\n'
```

Tout le format tient dans une règle : des lignes `champ: valeur`, puis **une ligne vide qui termine l'événement**.

::: panne
Un étudiant découpe chaque morceau reçu en lignes. Ses tests passent. En production, des caractères accentués deviennent illisibles et des événements disparaissent. Pourquoi ?
:::

::: reponse
Le réseau transporte des octets, pas des événements. Un morceau peut s'arrêter au milieu d'une ligne, ou même au milieu du caractère « é », codé sur deux octets. Il faut garder le reste et attendre la suite.
:::

::: {.minilab titre="n° 2, lire un flux SSE sans bibliothèque (30 min)"}
Dossier `examples/02/mini-labs/2-sse`. Complétez `depart.py`, puis lancez :

`MODULE=depart python3 -m unittest discover -s examples/02/mini-labs/2-sse`

Le test découpe le même flux de toutes les façons possibles, avec trois sortes de fin de ligne.
:::

### JSON-RPC, en quarante lignes

JSON-RPC décrit un appel de fonction en JSON. MCP, étudié au chapitre 16, repose dessus.

```text
→ {"jsonrpc": "2.0", "id": 1, "method": "additionner", "params": [2, 3]}
← {"jsonrpc": "2.0", "id": 1, "result": 5}
→ {"jsonrpc": "2.0", "id": 2, "method": "inconnue"}
← {"jsonrpc": "2.0", "id": 2, "error": {"code": -32601, "message": "méthode inconnue"}}
```

L'`id` relie chaque réponse à sa question : plusieurs appels peuvent donc se croiser. Une requête **sans** `id` est une **notification** : elle n'attend aucune réponse.

```{include="examples/02/exemples-cours/06_jsonrpc.py" lignes="11-29"}
```

## Attendre ou calculer ? La concurrence

**La question.** Quatre tâches de 0,2 seconde chacune. Combien de temps au total ?

Cela dépend de ce que font les tâches. Voici une mesure réelle en Python 3.14, sur le poste de référence.

| Tâche | L'une après l'autre | Threads | Autre approche |
|------------|------|------|--------|
| Attendre 0,2 s, quatre fois | 0,80 s | 0,20 s | asyncio : 0,20 s |
| Calculer, quatre fois | 0,40 s | **0,56 s** | processus : 0,29 s |

: Même nombre de tâches, deux natures de travail {#tbl:concurrence}

**Attendre.** Un appel réseau n'occupe pas le processeur. Pendant qu'une tâche attend, une autre avance. C'est un cuisinier qui met quatre plats au four.

**Calculer.** Dans la version standard de Python, un verrou interne (le GIL) ne laisse qu'un thread exécuter du code Python à la fois. Les threads se gênent : 0,56 s au lieu de 0,40 s. Il faut plusieurs processus. Le gain reste modeste ici, car démarrer un processus coûte du temps.

::: retenir
Appeler un modèle distant, c'est attendre. Exécuter un modèle, c'est calculer.
:::

### Trois façons d'attendre à plusieurs

| Modèle | Principe | Langages de l'atelier |
|--------|------------|--------|
| Threads du système | le noyau alterne entre les threads | C, C++, Rust, Python |
| Boucle d'événements | un seul thread, chaque tâche rend la main avec `await` | Node.js |
| Threads légers | de nombreuses tâches sur peu de threads système | Go, Java |

: Trois modèles de concurrence {#tbl:modeles}

::: attention
Dans une boucle d'événements, un calcul long bloque **toutes** les tâches. Symptôme : le serveur entier se fige pendant qu'un seul utilisateur travaille.
:::

### Un budget de temps pour l'ensemble

Trois étapes de 30 secondes au plus donnent 90 secondes d'attente possible. L'utilisateur est parti. Fixez plutôt **un budget global**, et annulez ce qui reste quand il est épuisé.

```{include="examples/02/exemples-cours/04_annulation.py" lignes="5-21"}
```

```text
recherche : terminée
traduction : annulée, ressources libérées
modèle : annulée, ressources libérées
budget de 0,3 s épuisé
```

La ligne `raise` est capitale. Une tâche annulée doit libérer ses ressources, **puis transmettre l'annulation**. Sinon, l'appelant croit que tout s'est bien passé.

## Réessayer sans aggraver la panne

**Que peut-on réessayer ?** Une erreur *passagère* : absence de réponse, code 429, codes 5xx. Une clé fausse (401) restera fausse. Une requête mal formée (400) aussi.

**Quand réessayer ?** Pas tout de suite. On double l'attente après chaque échec : c'est l'**attente exponentielle**. On y ajoute du hasard : c'est la **gigue**.

![Trois essais avec attente dispersée, ATTENTE_MS = 100](diagrams/reprise.puml){#fig:reprise width=42%}

Calculons à la main, avec `ATTENTE_MS = 100` :

| Après l'essai | Attente pleine | Attente réelle, tirée au hasard |
|------|----------|------------|
| 1 | 100 × 2⁰ = 100 ms | entre 50 et 100 ms |
| 2 | 100 × 2¹ = 200 ms | entre 100 et 200 ms |
| 3 | 100 × 2² = 400 ms | entre 200 et 400 ms |

: Attente avant chaque reprise {#tbl:attente}

### Pourquoi du hasard ? La tempête

::: question
Doubler l'attente suffit-il ? Après tout, les clients appellent moins souvent.
:::

Simulons 100 clients et un serveur capable de traiter 20 requêtes par instant. **Hypothèse importante** : refuser une requête coûte un cinquième du travail nécessaire pour la servir. Il faut en effet la recevoir, la lire et répondre.

```{include="examples/02/exemples-cours/05_tempete.py" lignes="22-26"}
```

Voici le résultat de la simulation :

```text
stratégie      appels     fin  charge par instant
sans_attente     6000  jamais  100 100 100 100 100 100 100 100 100 100 …
exponentielle     600  jamais  100 100 0 100 0 0 0 100 0 0 0 0 0 0 0 100 …
dispersee         303      19  100 51 60 21 29 19 4 2 7 0 4 3 2 0 0 …
```

- **Sans attente**, le serveur dépense toute son énergie à refuser. Il ne sert personne et ne se rétablit jamais.
- **Exponentielle sans hasard**, la charge tombe à zéro, puis *tout le monde revient au même instant*. Le serveur ne se rétablit pas non plus.
- **Dispersée**, les appels s'étalent. Tous les clients sont servis à l'instant 19.

Regardez la deuxième ligne avec attention : des zéros, puis 100. Dans une vraie courbe de trafic, ces **pics réguliers** signent une tempête synchronisée.

::: attention
C'est un modèle simplifié, pas une mesure. Avec un coût de refus nul, les trois stratégies finiraient par réussir. Le coût du refus est justement ce qu'on oublie souvent.
:::

### Les reprises se multiplient

Si l'interface, l'API et la passerelle essaient chacune trois fois, une demande peut produire 3 × 3 × 3 = **27 appels** au modèle. Réessayez à **un seul niveau**, et limitez toujours le nombre d'essais.

## Le disjoncteur : cesser d'insister

**L'intuition.** Le disjoncteur électrique coupe le courant pour protéger l'installation. Le nôtre diffère sur un point : il se réenclenche seul, après vérification.

![Les trois états du disjoncteur](diagrams/disjoncteur.puml){#fig:disjoncteur width=88%}

- **Fermé** : les appels passent. On compte les échecs *consécutifs*.
- **Ouvert** : aucun appel n'est émis. Le refus est immédiat.
- **À l'essai** : après un repos, **un seul** appel passe. Son résultat décide.

Suivons-le seconde par seconde, avec un seuil de 3 et un repos de 4 secondes. Le serveur est en panne de la seconde 2 à la seconde 9.

```text
  2 s  panne    fermé       appel : échec
  3 s  panne    fermé       appel : échec
  4 s  panne    fermé       appel : échec
  5 s  panne    ouvert      refus immédiat
  6 s  panne    ouvert      refus immédiat
  7 s  panne    ouvert      refus immédiat
  8 s  panne    à l'essai   appel : échec
  9 s  panne    ouvert      refus immédiat
 10 s  sain     ouvert      refus immédiat
 11 s  sain     ouvert      refus immédiat
 12 s  sain     à l'essai   appel : succès
 13 s  sain     fermé       appel : succès
```

Aux secondes 10 et 11, le serveur est guéri mais nous refusons encore. C'est le **prix** du mécanisme. Un repos court réagit vite, mais sollicite davantage un serveur fragile.

**Le point délicat est la concurrence.** Si cent threads voient en même temps que le repos est terminé, cent appels partent. Il faut vérifier *et* réserver l'essai en une seule opération, sous un verrou.

```{include="examples/02/solution/python3/client.py" lignes="20-44"}
```

## Cloisonner : une panne ne doit pas se propager

**La question.** Votre page de profil est rapide et saine. Pourquoi devient-elle lente quand le service de recommandations ralentit ?

Parce que les deux partagent la même réserve de connexions. Avec 25 demandes par seconde vers un service qui répond en 2 secondes, il faudrait 25 × 2 = **50 connexions**. La réserve en contient 8. Tout le monde fait la queue, y compris le profil.

Ce calcul porte un nom, la **loi de Little** :

$$L = \lambda \times W$$

où $L$ est le nombre moyen de demandes en cours, $\lambda$ le nombre d'arrivées par seconde et $W$ la durée moyenne d'une demande.

Résultat de l'incident du chapitre, avant et après correction :

| Route | Avant, médiane | Avant, p95 | Après, médiane | Après, p95 |
|----------|------|------|------|------|
| `/profil` | 6 811 ms | 13 546 ms | **10 ms** | 10 ms |
| `/recommandations` | 8 802 ms | 15 546 ms | 50 ms, en échec | 345 ms, en échec |

: Effet du cloisonnement {#tbl:cloisonnement}

La correction donne à chaque dépendance sa propre réserve, un délai et une attente bornée. Les recommandations échouent toujours : le fournisseur est en panne. Mais elles échouent **vite et seules**. La page peut s'afficher sans elles.

Le **p95** est la valeur que 95 % des mesures ne dépassent pas. Il révèle ce que vivent les utilisateurs malchanceux, que la moyenne cache.

## Répéter sans dommage : l'idempotence

**La question.** Vous envoyez un paiement. Aucune réponse. A-t-il été effectué ?

Vous ne pouvez pas le savoir. La demande a pu se perdre à l'aller, ou la réponse au retour. Réessayer risque de payer deux fois. Ne pas réessayer risque de ne pas payer.

**La solution.** Le client joint une **clé** unique à sa demande. S'il réessaie, il envoie la *même* clé. Le serveur reconnaît la demande et renvoie la première réponse.

![Deux demandes, un seul appel au modèle](diagrams/idempotence.puml){#fig:idempotence width=82%}

::: panne
Un premier code fait un `SELECT` pour vérifier la clé, puis un `INSERT`. Il fonctionne en test. En production, des doublons apparaissent. Pourquoi ?
:::

::: reponse
Deux demandes simultanées font toutes deux le `SELECT`, ne trouvent rien, puis insèrent. Vérifier puis agir laisse un intervalle. Il faut une seule opération indivisible.
:::

```{include="fil-rouge/api/assistant/adaptateurs.py" lignes="94-100"}
```

La clé primaire de PostgreSQL tranche, même si deux serveurs reçoivent la demande. Notre test envoie 20 demandes simultanées avec la même clé : une seule obtient le code 201.

::: {.minilab titre="n° 1, rendre une opération idempotente (30 min)"}
Dossier `examples/02/mini-labs/1-idempotence`. La version de départ débite deux fois. Corrigez-la.

Le dernier test lance 200 demandes sur 16 threads. Passe-t-il sans verrou ? Pouvez-vous en être certain ?
:::

## Reconnaître l'appelant : le jeton JWT

Un **JWT** contient trois parties séparées par des points : en-tête, contenu, signature. Les deux premières sont encodées, **pas chiffrées** : tout le monde peut les lire. La signature garantit que personne ne les a modifiées.

```{include="examples/02/mini-labs/3-jwt/corrige.py" lignes="33-43"}
```

Quatre contrôles, dans cet ordre :

1. **L'algorithme est imposé par le serveur.** Un jeton falsifié peut annoncer `"alg": "none"`, c'est-à-dire « sans signature ».
2. **La signature**, comparée en durée constante. Une comparaison ordinaire s'arrête à la première différence, et sa durée donne un indice.
3. **Le destinataire** (`aud`). Un jeton valable pour un autre service ne l'est pas pour le vôtre.
4. **L'expiration** (`exp`). Un jeton sans expiration est refusé.

::: {.minilab titre="n° 3, valider un jeton JWT (30 min)"}
Dossier `examples/02/mini-labs/3-jwt`. Le code de départ lit le jeton sans le vérifier : un utilisateur peut se déclarer administrateur. Faites passer les sept tests.
:::

::: attention
Ce code sert à comprendre. En production, employez une bibliothèque éprouvée et une clé longue tirée au hasard.
:::

## Le contrat d'une API

Un contrat dit ce que l'API accepte et renvoie. Le format **OpenAPI** le rend lisible par des outils : documentation, clients générés, tests. Voici un extrait du contrat du fil rouge, vérifié par un validateur.

```{include="fil-rouge/api/openapi.yaml" lignes="15-33"}
```

**Faire évoluer sans casser.** La question à se poser : un client écrit hier fonctionnera-t-il encore demain ?

| Changement | Compatible ? |
|--------------|----------|
| Ajouter un champ facultatif à la requête | oui |
| Ajouter un champ à la réponse | oui, si les clients ignorent les champs inconnus |
| Rendre un champ obligatoire | **non** |
| Renommer ou retirer un champ | **non** |
| Ajouter une valeur à une énumération de réponse | **souvent non** : un client peut ne pas la prévoir |

: Compatibilité d'une évolution {#tbl:compatibilite}

Un changement incompatible impose une nouvelle version, `/v2`, et une période où les deux coexistent.

# Architecture

L'API du fil rouge, dans `fil-rouge/api`, applique tout ce qui précède.

| Fichier | Rôle | Dépend de |
|--------|------------|------|
| `domaine.py` | règles, ports, refus métier | rien |
| `adaptateurs.py` | modèle HTTP, dépôt en mémoire, dépôt PostgreSQL | domaine |
| `web.py` | HTTP vers domaine, refus vers codes HTTP | domaine, adaptateurs |
| `openapi.yaml` | contrat | |

: Quatre fichiers, un seul sens de dépendance {#tbl:fichiers}

Le domaine lève `DemandeEnCours`. Seul `web.py` sait que cela devient un code 409. Une future version en ligne de commande traduirait le même refus autrement.

**Une limite assumée.** Si le serveur s'arrête brutalement entre la réservation et l'enregistrement, la clé reste « en cours » indéfiniment. Le chapitre 20, sur l'exécution durable, traite ce problème.

# Workflow complet

![Le parcours d'une question](diagrams/workflow.dot){#fig:workflow width=100%}

| Nœud | Entrée | Traitement | Sortie | Erreur possible | Reprise |
|------|------|--------|------|--------|--------|
| Lire et borner | requête HTTP | taille limitée à 20 000 octets | corps | 413 | réduire l'envoi |
| Valider | clé, JSON | format et longueur | question | 400 ou 422 | corriger la demande |
| Clé libre ? | clé | `INSERT … ON CONFLICT` | réservation | 409, 422 | même clé, plus tard |
| Appeler le modèle | question | HTTP, délai de 30 s | texte | panne, texte vide | clé libérée |
| Enregistrer | texte | `UPDATE` | 201 | base arrêtée | limite citée plus haut |
| Rendre l'existant | clé connue | `SELECT` | 200 | aucune | |

: Le workflow, nœud par nœud {#tbl:workflow}

Pour le lancer :

```bash
cd examples/02/workflows/api
export BASE_MOT_DE_PASSE=$(openssl rand -hex 16)
docker compose up -d --build --wait
curl -H 'Idempotency-Key: demo-0001' \
  -d '{"question":"Que contient /var/log ?"}' http://127.0.0.1:8000/v1/questions
```

Deux appels identiques donnent `[201]`, puis `[200]` avec la même réponse. Après un redémarrage de l'API, la réponse est toujours là : elle se trouve dans un volume.

Arrêtons ensuite le modèle :

```text
HTTP/1.1 503 Service Unavailable
Content-Type: application/problem+json
Content-Length: 154
Retry-After: 1

{"type": "/problemes/modele-indisponible", "title": "modele-indisponible", "status": 503,
 "detail": "le modèle n'a pas répondu correctement (URLError)"}
```

L'API reste debout. Elle dit ce qui ne va pas, dans un format standard, et conseille d'attendre une seconde.

# Technologies

| Besoin | Choix du cours | Autre possibilité | Quand préférer l'autre |
|--------|--------|--------|------------|
| Serveur HTTP Python | bibliothèque standard | FastAPI, Litestar | dès un vrai projet : validation et documentation automatiques |
| Base de données | PostgreSQL | SQLite | une seule machine, peu d'écritures simultanées |
| Contrat HTTP | OpenAPI | Protocol Buffers | services internes en gRPC |
| Contrat d'événements | | AsyncAPI, CloudEvents | échanges par files de messages (chapitre 20) |
| Identité | JWT | session côté serveur | besoin de révoquer immédiatement |

: Choix technologiques {#tbl:choix}

Pourquoi un serveur sans framework ? Pour que rien ne soit caché dans ce chapitre. Le serveur de la bibliothèque standard n'est pas conçu pour être exposé sur Internet.

# Référence technique

## Codes HTTP

| Code | Nom | À employer quand |
|----|--------|--------------|
| 200 | OK | la réponse est dans le corps |
| 201 | Created | une ressource est créée, avec `Location` |
| 202 | Accepted | le travail se fera plus tard |
| 204 | No Content | succès sans corps |
| 400 | Bad Request | la syntaxe est incorrecte |
| 401 | Unauthorized | l'identité manque ou est invalide |
| 403 | Forbidden | l'identité est connue, le droit manque |
| 404 | Not Found | la ressource n'existe pas |
| 409 | Conflict | l'état actuel empêche l'opération |
| 413 | Content Too Large | le corps dépasse la limite |
| 422 | Unprocessable Content | la syntaxe est bonne, le sens est refusé |
| 429 | Too Many Requests | le quota est dépassé, avec `Retry-After` |
| 500 | Internal Server Error | une erreur imprévue du serveur |
| 502 | Bad Gateway | un intermédiaire a reçu une réponse invalide |
| 503 | Service Unavailable | une indisponibilité temporaire |
| 504 | Gateway Timeout | un intermédiaire n'a pas reçu de réponse à temps |

: Codes HTTP courants {#tbl:codes}

## Méthodes HTTP

| Méthode | Sans effet sur l'état | Idempotente |
|--------|----------|--------|
| GET, HEAD | oui | oui |
| PUT, DELETE | non | oui |
| POST | non | **non**, d'où la clé |
| PATCH | non | non |

: Propriétés définies par la RFC 9110 {#tbl:methodes}

## Erreur au format `application/problem+json`

| Champ | Rôle |
|--------|--------------|
| `type` | adresse qui identifie le genre de problème |
| `title` | résumé court, identique pour toutes les occurrences |
| `status` | code HTTP |
| `detail` | explication de cette occurrence |
| `instance` | adresse de cette occurrence |

: Champs de la RFC 9457, tous facultatifs {#tbl:probleme}

## Format SSE

| Ligne | Effet |
|--------|--------------|
| `data: texte` | ajoute une ligne aux données |
| `event: nom` | change le type, `message` par défaut |
| `id: 42` | identifiant, renvoyé dans `Last-Event-ID` après une reconnexion |
| `retry: 3000` | délai de reconnexion conseillé, en millisecondes |
| `: texte` | commentaire ignoré, utile pour garder la connexion ouverte |
| ligne vide | envoie l'événement |

: Champs SSE {#tbl:sse}

Un seul espace après les deux-points est retiré. Un événement non terminé par une ligne vide est abandonné. Le type de contenu est `text/event-stream`, toujours en UTF-8.

## Codes d'erreur JSON-RPC 2.0

| Code | Signification |
|------|--------------|
| -32700 | JSON illisible |
| -32600 | requête invalide |
| -32601 | méthode inconnue |
| -32602 | paramètres invalides |
| -32603 | erreur interne |
| -32000 à -32099 | erreurs propres au serveur |

: Codes réservés {#tbl:jsonrpc}

## Réglages d'un client résilient

| Réglage | Valeur de départ | Comment l'ajuster |
|--------|------|--------------|
| Délai | p99,9 observé du service | trop court : reprises inutiles ; trop long : ressources bloquées |
| Essais | 3 | davantage seulement pour un travail de fond |
| Attente initiale | 100 ms à 1 s | selon la durée normale de la réponse |
| Attente maximale | 5 à 60 s | selon la patience de l'appelant |
| Seuil du disjoncteur | 5 échecs | plus haut si les erreurs isolées sont fréquentes |
| Repos du disjoncteur | 1 à 30 s | selon le temps de redémarrage du service |
| Concurrence | $\lambda \times W$ plus une marge | loi de Little |

: Point de départ, à remplacer par vos mesures {#tbl:reglages}

Le choix du délai à partir d'un percentile vient de la pratique d'Amazon, citée en références. Les autres valeurs sont des ordres de grandeur à adapter.

## Champs usuels d'un JWT

| Champ | Sens |
|----|------------|
| `iss` | émetteur |
| `sub` | sujet, souvent l'utilisateur |
| `aud` | destinataire prévu |
| `exp` | fin de validité, en secondes depuis 1970 |
| `nbf` | début de validité |
| `iat` | date d'émission |
| `jti` | identifiant unique du jeton |

: Champs enregistrés par la RFC 7519 {#tbl:jwt}

# Sécurité

- **Bornez tout ce qui entre.** Notre API refuse un corps de plus de 20 000 octets *avant* de le lire. Sinon, un seul client peut remplir la mémoire.
- **Bornez le temps.** Un client qui envoie un octet par minute occupe un thread. L'API coupe après 10 secondes d'inactivité.
- **Paramétrez les requêtes SQL.** `%s` transmet la valeur à part. Une chaîne assemblée à la main ouvre la porte à l'injection SQL.
- **N'exposez pas les détails internes.** L'erreur 503 indique `URLError`, pas l'adresse du serveur de modèle.
- **Chiffrez le transport.** Un jeton envoyé sans TLS peut être copié. TLS se place en général dans un serveur frontal.
- **Attention aux clés d'idempotence.** Si l'API a plusieurs utilisateurs, la clé doit être liée à l'utilisateur. Sinon, l'un pourrait lire la réponse de l'autre. Notre version n'a pas encore d'utilisateurs : ce point est à traiter avant de l'ouvrir.

# Coûts et performance

Les sept solutions de l'atelier ont envoyé 600 appels de 100 ms, 100 à la fois. La durée idéale est de 0,6 seconde.

| Langage | Durée | Mémoire | Threads du système |
|------|------|------|------|
| C | 0,68 s | 22 Mio | 101 |
| C++23 | 0,66 s | 24 Mio | 101 |
| Go | 0,66 s | 18 Mio | 19 |
| Java | 1,43 s | 188 Mio | 55 |
| Node.js | 0,86 s | 117 Mio | 7 |
| Python | 0,89 s | 43 Mio | 101 |
| Rust | 0,71 s | 46 Mio | 102 |

: Médiane de 3 essais, démarrage compris, 23 décembre 2026 {#tbl:charge}

**Comment lire ce tableau.** La durée comprend le démarrage du programme, qui pèse beaucoup sur un essai si court, notamment en Java. L'écart serait bien plus faible dans un serveur qui tourne en continu.

**Ce qu'il montre vraiment** : tous les langages attendent très bien. Quand le modèle met deux secondes à répondre, le langage du client n'est pas le goulot d'étranglement. Observez plutôt les threads : Go suit 100 appels avec 19 threads, Node.js avec 7.

**Reprises et facture.** Chaque reprise d'un appel de modèle peut être facturée. Un appel abandonné après 30 secondes a parfois été calculé jusqu'au bout.

# Étude de cas

::: {.cas titre="Amazon DynamoDB, 20 septembre 2015 : quand les reprises entretiennent la panne"}
DynamoDB est une base de données d'Amazon, utilisée par de nombreux autres services. Les faits proviennent du compte rendu publié par AWS.
:::

**Le contexte.** Des serveurs de stockage demandent régulièrement à un service interne, le service de métadonnées, la liste des données dont ils ont la charge. S'ils n'obtiennent pas la réponse à temps, ils se retirent du service et **réessaient**.

**Le déclencheur.** À 2 h 19, heure du Pacifique, une brève coupure réseau touche une partie de ces serveurs. Tous redemandent leur liste en même temps. Or ces listes avaient beaucoup grossi depuis quelques mois, à cause d'une nouvelle fonction. Les traiter prenait presque tout le temps autorisé.

**L'enchaînement.** Les demandes simultanées ralentissent le service. Les délais sont dépassés. Les serveurs réessaient, ce qui maintient la charge. Des serveurs *sains*, étrangers à la coupure, échouent à leur tour lors de leur demande habituelle. À 2 h 37, le taux d'erreur des clients atteint environ 55 %.

**Le piège.** Les équipes veulent ajouter des machines. Impossible : le service est trop chargé pour traiter les commandes d'administration.

**La sortie.** À 5 h 06, elles **suspendent les demandes** vers le service de métadonnées. Les reprises diminuent, la capacité est ajoutée, puis le trafic est rétabli. La situation redevient normale vers 7 h 10.

| Fait | Notion du chapitre |
|------------|------------|
| Tous demandent en même temps | tempête, absence de dispersion |
| Le délai était presque atteint en temps normal | délai à surveiller et à ajuster |
| Des serveurs sains tombent à leur tour | panne en cascade |
| La coupure du trafic permet la guérison | c'est le rôle d'un disjoncteur |
| Division prévue du service en plusieurs instances | cloisonnement |

: Du récit aux notions {#tbl:cas}

::: retenir
Le déclencheur a duré un instant. La panne a duré près de cinq heures, car le système l'entretenait lui-même.
:::

# Erreurs classiques

| Symptôme | Cause | Diagnostic | Correction |
|--------|--------|--------|--------|
| Pics de charge réguliers après une panne | reprises synchronisées | courbe des appels par seconde | ajouter du hasard à l'attente |
| Tout est lent, un seul service est en panne | réserve partagée | compter les connexions occupées par dépendance | cloisonner, borner le délai |
| Opérations en double | reprise d'un `POST` sans clé | chercher deux demandes identiques | clé d'idempotence |
| Doublons malgré la clé | vérification puis insertion | test avec demandes simultanées | contrainte d'unicité |
| Accents illisibles dans un flux | décodage morceau par morceau | afficher les octets reçus | décodeur incrémental |
| Le texte arrive d'un seul bloc | un intermédiaire met en tampon | comparer avec un appel direct | désactiver le tampon du serveur frontal |
| Le serveur se fige par moments | calcul long dans la boucle d'événements | mesurer le retard de la boucle | déplacer le calcul dans un processus |
| 27 appels pour une demande | reprises à chaque niveau | suivre un identifiant de bout en bout | réessayer à un seul niveau |

: Symptôme, cause, diagnostic, correction {#tbl:erreurs}

# Synthèse

- Le **domaine** déclare ses besoins, les **adaptateurs** les réalisent.
- Le protocole se choisit selon **qui parle et à qui**. Pour un texte produit mot à mot : SSE.
- **Attendre** se fait à plusieurs sans effort. **Calculer** demande plusieurs processeurs.
- Tout appel distant a un **délai**. On réessaie peu, plus tard, **au hasard**, et à un seul niveau.
- Le **disjoncteur** cesse d'insister. Le **cloisonnement** empêche la propagation.
- Une opération que l'on peut répéter exige une **clé** et une vérification **indivisible**.
- Un contrat évolue par **ajout**. Sinon, on change de version.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Compte rendu de la panne DynamoDB : <https://aws.amazon.com/message/5467D2/>
- Délais, reprises et gigue, bibliothèque d'Amazon : <https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/>
- Traiter les pannes en cascade, livre SRE de Google : <https://sre.google/sre-book/addressing-cascading-failures/>
- HTTP, RFC 9110 : <https://www.rfc-editor.org/rfc/rfc9110>
- Format des erreurs, RFC 9457 : <https://www.rfc-editor.org/rfc/rfc9457>
- JWT, RFC 7519 : <https://www.rfc-editor.org/rfc/rfc7519>
- Format SSE : <https://html.spec.whatwg.org/multipage/server-sent-events.html>
- JSON-RPC 2.0 : <https://www.jsonrpc.org/specification>
- OpenAPI : <https://spec.openapis.org/oas/latest.html>
- gRPC : <https://grpc.io/docs/>
- GraphQL : <https://graphql.org/learn/>
- PostgreSQL, `INSERT … ON CONFLICT` : <https://www.postgresql.org/docs/current/sql-insert.html>
