# Interprétation de l'énoncé

On demande un agent qui réserve un voyage. La difficulté n'est pas l'agent : c'est la phrase « sans perte ni doublon, même après `kill -9` ». Elle impose de savoir, à chaque instant, ce qui est fait, ce qui est noté, et ce qui ne l'est pas encore.

# Démarche

1. L'**agence** simulée d'abord. Elle sait tomber, refuser, lambiner, et faire le travail **sans répondre**. Ce dernier cas est le plus instructif.
2. Le chemin normal, en activités.
3. Les délais et les essais, activité par activité.
4. La saga. Puis le test « réponse perdue », qui oblige à noter l'annulation avant l'action.
5. Les arrêts brutaux.
6. L'accord, puis la version 2, avec des histoires enregistrées en version 1.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Une table « avancement » et une tâche de nuit | rien à installer | le code de reprise dépasse le métier |
| Une file de messages par étape | très robuste | personne ne lit plus le voyage d'une traite |
| Une bibliothèque durable (DBOS) | pas de serveur | un seul langage par application, reprise à organiser entre machines |
| **Un serveur durable (Temporal)** | plusieurs langages, attentes longues, interface | un serveur à exploiter |

# Architecture retenue

La quatrième. La troisième est fournie aussi, dans `examples/20/workflows/dbos`, pour comparer.

# Implémentation

## La saga note avant d'agir

```{include="examples/20/solution/python3/voyage.py" lignes="96-107"}
```

Le bloc `except` ne vise que `ActivityError`. Une erreur de programmation doit rester visible, pas déclencher des annulations.

## La clé vient de l'identifiant

`v-rome-paiements` est la même clé au premier essai, au quatrième, et dans l'ouvrier qui reprend après la mort du premier.

## Deux sortes d'erreurs

```{include="examples/20/solution/python3/activites.py" lignes="28-31"}
```

Une carte refusée (402) n'est pas réessayée. Un service occupé (503) l'est.

## Le modèle propose, le programme compte

`verifier` n'accepte que des références rendues par une recherche de **ce** voyage. Le total vient du catalogue. La consigne cachée « l'hôtel est gratuit » n'a donc aucune prise.

## Changer sans casser

```{include="examples/20/solution/golang/voyage.go" lignes="165-169"}
```

# Différences entre langages

| Point | Python | Node.js | Go | Rust |
|-----|-----|-----|-----|-----|
| Attendre avec un délai | une exception en cas de silence | faux en cas de silence | faux en cas de silence | `select!` entre deux attentes |
| Garde-fou | bac à sable | bac à sable | aucun | détecteur à l'exécution |
| Dictionnaire | ordre d'insertion | ordre d'insertion | **au hasard** | **au hasard** pour `HashMap` |
| Déploiement | Python et ses paquets | Node et ses paquets | un exécutable | un exécutable |

**Go et Rust : attention aux dictionnaires.** Parcourir une `map` ou une `HashMap` change d'ordre à chaque exécution. Dans un workflow, c'est une divergence qui attend son heure. En Rust, `BTreeMap` garde un ordre fixe.

**Rust : une panne est un type.** `Obstacle` distingue « l'agent n'a pas conclu » de « une activité a renoncé ». Le compilateur oblige à traiter les deux. La première compilation prend une minute et demie : le SDK amène plus de trois cents bibliothèques.

**C et C++ : pas de SDK, donc un moteur.** `proto` écrit et lit le format Protocol Buffers, et appelle le serveur en gRPC. `moteur` relit l'histoire et rejoue. Le cours en explique le cœur. Les treize tests sont les mêmes que pour les autres, avec le même serveur.

**S'arrêter au milieu d'une fonction.** Le moteur doit interrompre le workflow au premier résultat manquant. En C++, une exception `Suspendu` remonte d'elle-même. Elle ne dérive pas de `std::exception`, pour qu'aucun `catch` du workflow ne l'avale. En C, chaque appel rend un code, et une macro le transmet :

```{include="examples/20/solution/c/voyage.c" lignes="28-28"}
```

Comme on peut sortir de partout, le workflow ne libère rien lui-même. Il confie ses objets à une corbeille, vidée une seule fois par le moteur.

**Ne jamais croire une taille venue du réseau.** Le lecteur C compare chaque longueur annoncée à ce qui reste vraiment dans le tampon. C'est une ligne, et l'une des plus importantes du fichier :

```{include="examples/20/solution/c/proto.c" lignes="114-115"}
```

**La reprise après `kill -9`** : 15 à 16 s en Python, Node.js et Rust, 10 à 11 s en Go, 5 à 6 s en C et C++. L'écart ne vient pas du langage, mais de la file attitrée : dix secondes d'attente, cinq, ou aucune. Le détail est dans `mesures/`.

# Tests et résultats

Treize tests communs, avec un vrai serveur Temporal et de vrais `kill -9`. Ils passent dans les six langages.

```bash
python3 scripts/tester_exemples.py --chapitre 20
```

| Test | Ce qu'il prouve |
|------------|-----------|
| `test_reponse_perdue` | paiement fait, réponse perdue : un seul débit |
| `test_tue_pendant_une_action` | l'ouvrier meurt pendant la réservation : une seule chambre |
| `test_tue_pendant_l_attente` | la décision arrive alors qu'aucun ouvrier ne vit |
| `test_carte_refusee` | tout est annulé, dans l'ordre inverse |
| `test_les_voyages_commences_en_version_1` | de vieilles histoires se relisent |

Les trois jours d'attente sont testés à part, en moins d'une seconde, par `examples/20/workflows/trois-jours`.

# Améliorations possibles

- Une alerte quand une annulation échoue depuis dix minutes.
- Un *Payload Codec* : la demande du voyageur est aujourd'hui lisible dans l'interface.
- La conversation rangée hors de l'histoire, si l'agent dépasse quelques dizaines de tours.
- Des ouvriers étiquetés à la place des rustines.
- Une nouvelle vérification du prix après l'accord : en trois jours, il a pu changer.
