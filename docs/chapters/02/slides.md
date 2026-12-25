# Le problème

## Un modèle ralentit, toute l'application tombe

- Chaque page attend le modèle
- Les utilisateurs rechargent
- Le programme réessaie aussi
- Le modèle, déjà lent, reçoit trois fois plus

::: notes
**À dire** : Un appel de modèle n'est pas un appel de fonction : lent, coûteux, incertain.

**Question à poser** : Que fait votre application si le modèle met 60 secondes ?

**Durée** : 4 minutes.
:::

## Objectif : rester debout quand une dépendance tombe

- Séparer le métier de la technique
- Choisir le bon protocole
- Attendre à plusieurs
- Réessayer sans aggraver
- Écrire un contrat d'API durable

::: notes
**À dire** : Relier chaque point à une séance de la journée.

**Durée** : 2 minutes.
:::

# Architecture hexagonale

## Le métier déclare ses besoins, la technique s'y plie

![](diagrams/hexagone.puml){height=62%}

::: notes
**À dire** : Lire chaque flèche. `DepotPostgres` dépend du domaine, jamais l'inverse.

**Question à poser** : Que faut-il modifier pour changer de base de données ?

**Durée** : 5 minutes.
:::

## Le domaine ne connaît ni HTTP ni JSON

```{include="examples/02/exemples-cours/01_hexagone.py" lignes="9-20"}
```

::: notes
**À dire** : Le port est écrit avec les mots du métier.

**Question à poser** : Combien de millisecondes dure un test de cette fonction ?

**Durée** : 4 minutes.
:::

## Deux adaptateurs, le même domaine

```text
mémoire : [18 caractères reçus]
HTTP    : Écho : Résume : Un texte.
```

::: retenir
Utile dès qu'une dépendance peut changer, tomber ou coûter.
:::

::: notes
**À dire** : Un modèle de langage coche les trois cases.

**Erreur fréquente** : appliquer cette structure à un script de cinquante lignes.

**Durée** : 3 minutes.
:::

# Protocoles

## Deux questions suffisent pour choisir

![](diagrams/protocoles.dot){width=100%}

::: notes
**À dire** : Qui parle ? Qui consomme ? Partir de l'échange, pas de la technologie.

**Question à poser** : Quel protocole pour un assistant vocal ?

**Durée** : 5 minutes.
:::

## Six besoins, six protocoles

| Besoin | Protocole |
|----------|------|
| API publique | REST |
| texte mot à mot | SSE |
| deux sens, à tout moment | WebSocket |
| services internes typés | gRPC |
| écrans variés | GraphQL |
| outils et agents | JSON-RPC |

::: notes
**À dire** : Masquer la colonne de droite et faire associer.

**Durée** : 4 minutes.
:::

## SSE : une ligne vide termine l'événement

```text
   0 ms  b'id: 1\ndata: Bon\n\n'
 101 ms  b'id: 2\ndata: jour\n\n'
 201 ms  b'id: 3\ndata:  !\n\n'
 301 ms  b'event: fin\ndata: {}\n\n'
```

::: notes
**À dire** : Sortie réelle de l'exemple 02. La réponse HTTP reste ouverte.

**Question à poser** : Pourquoi deux retours à la ligne ?

**Durée** : 4 minutes.
:::

## Un morceau réseau n'est pas un événement

- Il peut couper une ligne
- Il peut couper le caractère « é », codé sur deux octets
- Garder le reste, attendre la suite

::: notes
**À dire** : Le test du mini-lab essaie tous les découpages possibles.

**Erreur fréquente** : décoder chaque morceau séparément.

**Durée** : 3 minutes.
:::

## Mini-lab 2 : lire un flux SSE (30 min)

- Dossier `mini-labs/2-sse`
- Compléter `depart.py`
- Tester avec `MODULE=depart`
- Trois sortes de fin de ligne

::: notes
**À dire** : Laisser chercher. Donner l'indice du décodeur incrémental après 15 minutes.

**Durée** : 30 minutes.
:::

## JSON-RPC : un appel de fonction en JSON

```text
→ {"jsonrpc": "2.0", "id": 1,
   "method": "additionner", "params": [2, 3]}
← {"jsonrpc": "2.0", "id": 1, "result": 5}
```

Sans `id` : une notification, donc aucune réponse.

::: notes
**À dire** : C'est la base de MCP, au chapitre 16.

**Question à poser** : À quoi sert l'identifiant ? À relier réponse et question.

**Durée** : 3 minutes.
:::

# Concurrence

## Attendre et calculer sont deux problèmes

| Quatre tâches | À la suite | Threads | Autre |
|--------|------|------|--------|
| attendre 0,2 s | 0,80 s | 0,20 s | asyncio 0,20 s |
| calculer | 0,40 s | **0,56 s** | processus 0,29 s |

::: notes
**À dire** : Mesures réelles en Python 3.14. Les threads ralentissent le calcul à cause du verrou interne de Python.

**Question à poser** : Appeler un modèle distant : attendre ou calculer ?

**Durée** : 5 minutes.
:::

## Trois façons d'attendre à plusieurs

| Modèle | Langages |
|----------|--------|
| threads du système | C, C++, Rust, Python |
| boucle d'événements | Node.js |
| threads légers | Go, Java |

::: notes
**À dire** : Dans une boucle d'événements, un calcul long fige tout le monde.

**Durée** : 4 minutes.
:::

## Un budget de temps pour l'ensemble

```{include="examples/02/exemples-cours/04_annulation.py" lignes="5-11"}
```

::: notes
**À dire** : Libérer les ressources, puis relancer l'annulation.

**Question à poser** : Que se passe-t-il si l'on retire `raise` ?

**Durée** : 4 minutes.
:::

# Réessayer

## On ne réessaie que les erreurs passagères

| Réponse | Réessayer ? |
|--------|--------|
| aucune | oui |
| 429 | oui, après `Retry-After` |
| 5xx | oui |
| 400, 401, 404 | **non** |

::: notes
**À dire** : Une clé fausse restera fausse.

**Durée** : 3 minutes.
:::

## L'attente double, le hasard disperse

![](diagrams/reprise.puml){height=64%}

::: notes
**À dire** : Calculer au tableau : 100, 200, 400, puis tirer entre la moitié et la totalité.

**Question à poser** : Quelle attente après le quatrième échec ?

**Durée** : 4 minutes.
:::

## Sans hasard, le serveur ne se rétablit jamais

```text
stratégie      appels     fin  charge
sans_attente     6000  jamais  100 100 100 100
exponentielle     600  jamais  100 100 0 100 0 0 0 100
dispersee         303      19  100 51 60 21 29 19 4 2
```

Hypothèse : refuser coûte un cinquième de servir.

::: notes
**À dire** : Simulation, pas mesure. Le dire clairement.

**Question à poser** : Que voyez-vous dans la deuxième ligne ? Des pics réguliers.

**Durée** : 6 minutes.
:::

## Trois niveaux de reprise font 27 appels

- Interface : 3 essais
- API : 3 essais
- Passerelle : 3 essais
- Total : 3 × 3 × 3 = **27**

::: notes
**À dire** : Réessayer à un seul niveau, avec une limite.

**Question à poser** : Où placer les reprises dans votre application ?

**Durée** : 3 minutes.
:::

# Protéger

## Le disjoncteur cesse d'insister

![](diagrams/disjoncteur.puml){width=94%}

::: notes
**À dire** : Différence avec le disjoncteur électrique : il se réenclenche seul, après vérification.

**Question à poser** : Pourquoi un seul essai ?

**Durée** : 5 minutes.
:::

## Seconde par seconde

```text
  4 s  panne    fermé       appel : échec
  5 s  panne    ouvert      refus immédiat
  8 s  panne    à l'essai   appel : échec
  9 s  panne    ouvert      refus immédiat
 11 s  sain     ouvert      refus immédiat
 12 s  sain     à l'essai   appel : succès
 13 s  sain     fermé       appel : succès
```

::: notes
**À dire** : Seuil 3, repos 4 s, lignes choisies. À la seconde 11, le serveur est guéri mais nous refusons encore : c'est le prix.

**Question à poser** : Quel réglage réduit cette perte ?

**Durée** : 5 minutes.
:::

## Réserver l'essai est une seule opération

```{include="examples/02/solution/python3/client.py" lignes="28-34"}
```

::: notes
**À dire** : Sans verrou, cent threads verraient ensemble la fin du repos.

**Question à poser** : Quelle ligne échouerait sans verrou ?

**Durée** : 4 minutes.
:::

## Cloisonner empêche la propagation

| Route | Avant | Après |
|----------|------|------|
| `/profil` | 6 811 ms | **10 ms** |
| `/recommandations` | 8 802 ms | échec en 50 ms |

::: notes
**À dire** : Médianes mesurées dans l'incident. Loi de Little : 25 × 2 = 50 connexions pour une réserve de 8.

**Question à poser** : Un échec rapide est-il préférable à une réussite lente ?

**Durée** : 5 minutes.
:::

## Incident : la page saine devenue lente (30 min)

- Lancer `incident/service.py`
- Quelle route est touchée sans raison ?
- Calculer avec la loi de Little
- Corriger, puis comparer avec `--corrige`

::: notes
**À dire** : Exiger le calcul avant la correction.

**Durée** : 30 minutes.
:::

# Cohérence et identité

## Une réponse perdue laisse un doute

![](diagrams/idempotence.puml){height=66%}

::: notes
**À dire** : La demande ou la réponse a pu se perdre. La clé lève le doute.

**Question à poser** : Qui choisit la clé ? Le client.

**Durée** : 5 minutes.
:::

## La base tranche entre deux demandes simultanées

```{include="fil-rouge/api/assistant/adaptateurs.py" lignes="96-99"}
```

::: notes
**À dire** : Vérifier puis insérer laisse un intervalle. Ici, une seule opération.

**Erreur fréquente** : un SELECT suivi d'un INSERT.

**Durée** : 4 minutes.
:::

## Mini-lab 1 : une opération idempotente (30 min)

- Dossier `mini-labs/1-idempotence`
- La version de départ débite deux fois
- 200 demandes, 16 threads
- Un test qui passe est-il une preuve ?

::: notes
**À dire** : Un défaut de synchronisation peut rester invisible longtemps.

**Durée** : 30 minutes.
:::

## Un JWT se lit par tous, se modifie par personne

1. Imposer l'algorithme
2. Vérifier la signature
3. Vérifier le destinataire
4. Vérifier l'expiration

::: notes
**À dire** : Encodé ne veut pas dire chiffré. Rien de confidentiel dans un JWT.

**Question à poser** : Que se passe-t-il si l'on accepte `alg: none` ?

**Durée** : 4 minutes.
:::

## Mini-lab 3 : refuser les faux jetons (30 min)

- Dossier `mini-labs/3-jwt`
- Le code de départ croit tout ce qu'il lit
- Sept tests, dont six attaques
- En production : une bibliothèque éprouvée

::: notes
**À dire** : Commencer par fabriquer un faux jeton d'administrateur : c'est plus parlant.

**Durée** : 30 minutes.
:::

# Contrat et workflow

## Un client d'hier fonctionnera-t-il demain ?

| Changement | Compatible |
|----------|------|
| champ facultatif ajouté | oui |
| champ devenu obligatoire | **non** |
| champ renommé | **non** |
| nouvelle valeur d'énumération | souvent non |

::: notes
**À dire** : Un changement incompatible impose `/v2`.

**Durée** : 4 minutes.
:::

## Le parcours d'une question

![](diagrams/workflow.dot){width=100%}

::: notes
**À dire** : Pour chaque nœud : entrée, traitement, sortie, erreur, reprise.

**Question à poser** : Que devient la clé si le modèle échoue ?

**Durée** : 5 minutes.
:::

## L'API reste debout quand le modèle s'arrête

```text
HTTP/1.1 503 Service Unavailable
Content-Type: application/problem+json
Retry-After: 1
```

::: notes
**À dire** : Réponse réelle, obtenue après l'arrêt du service `modele`.

**Question à poser** : Quelle information ne faut-il pas mettre dans l'erreur ?

**Durée** : 3 minutes.
:::

# Étude de cas

## DynamoDB, 2015 : la panne s'entretient seule

- Une brève coupure réseau
- Tous les serveurs redemandent ensemble
- Délais dépassés, donc reprises
- Des serveurs sains tombent
- Environ 55 % d'erreurs

::: notes
**À dire** : Faits du compte rendu d'AWS. Le déclencheur est bref, la panne dure près de cinq heures.

**Question à poser** : Quel mécanisme du cours aurait aidé ?

**Durée** : 5 minutes.
:::

## La sortie : couper les demandes

- Ajouter des machines était impossible
- Suspendre les demandes a permis la guérison
- Puis capacité ajoutée, trafic rétabli

::: notes
**À dire** : C'est le rôle d'un disjoncteur, joué ici à la main.

**Durée** : 3 minutes.
:::

# Atelier

## Un client résilient, dix-sept tests

- Découverte : mesurer la latence
- Application : délai et reprise
- Application : disjoncteur et concurrence
- Approfondissement : deux langages sous charge

::: notes
**À dire** : Quatre étapes de 45 minutes. Faire dessiner les états avant de coder.

**Durée** : 4 minutes.
:::

## Sous charge, tous les langages savent attendre

| Langage | Durée | Threads |
|------|------|------|
| Go | 0,66 s | 19 |
| Rust | 0,71 s | 102 |
| Node.js | 0,86 s | 7 |
| Java | 1,43 s | 55 |

::: notes
**À dire** : 600 appels de 100 ms, 100 à la fois, démarrage compris. À montrer après l'atelier.

**Question à poser** : Pourquoi Java est-il pénalisé ici ? Le démarrage pèse beaucoup.

**Durée** : 4 minutes.
:::

# À retenir

## L'essentiel du chapitre

- Le métier déclare, la technique s'adapte
- Un délai sur tout appel distant
- Réessayer peu, plus tard, au hasard
- Couper et cloisonner
- Une clé pour toute opération répétable

::: notes
**À dire** : Faire reformuler chaque point.

**Durée** : 4 minutes.
:::

## La suite : livrer sans casser

- Chapitre 03 : DevOps et cinq cycles Ops
- À préparer : les tests passent trois fois de suite
- Travail personnel : 3 heures

::: notes
**À dire** : Annoncer la vérification : une heure.

**Durée** : 2 minutes.
:::
