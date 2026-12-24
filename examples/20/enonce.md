# Contexte

Un agent prépare les déplacements d'une entreprise : train, hôtel, paiement. Au-dessus de 1 000 €, une responsable donne son accord, parfois deux jours plus tard. Votre travail : aucun voyage perdu, aucun débit en double, même si le programme est tué à n'importe quel instant.

# Objectifs

- Développer un workflow durable, avec activités, délais et reprises.
- Défaire proprement un voyage à moitié réservé.
- Placer un agent dans des activités, sans repayer ses appels.
- Attendre une personne plusieurs jours, puis faire évoluer le code sans bloquer les voyages en cours.

# Prérequis

- Docker Compose. Images : `make images` (l'image `durable` pèse 3,8 Go, dont 1,5 Go qui lui est propre).
- Mini-labs du chapitre 20 terminés.
- Aucun modèle : l'agence en fournit un, factice.

# Architecture de départ

- `examples/20/agence/agence.py` : trains, hôtels, banque et modèle simulés. `POST /remise` prépare les pannes.
- `examples/20/workflows/voyage/compose.yaml` : serveur Temporal, agence, deux ouvriers. L'interface s'ouvre sur `http://127.0.0.1:8132`.
- `examples/20/tests/test_voyage.py` : treize comportements communs.
- Votre code : `examples/20/travail/<langage>/`, dans le langage de votre choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js et Python.
- En C et en C++, Temporal n'a pas de SDK. Partez de `moteur` et `proto`, fournis dans la solution, et écrivez `voyage`.

# Contrat d'entrée et de sortie

Workflow `Voyage`, file `voyages`. L'identifiant de l'exécution est celui du voyage.

```json
{"texte": "Congrès à Rome, 4 nuits.", "delai_accord_s": 259200}
```

`delai_accord_s` est facultatif : trois jours par défaut. Message `decider` : `{"accord": true, "par": "ana"}`. Question `ou_en_est` : rend l'étape en cours. Résultat :

```json
{"id": "v-rome", "etat": "réservé", "motif": "", "total": 1080}
```

| État | Quand |
|-----|----------|
| `réservé` | les trois actions ont eu lieu, une seule fois chacune |
| `annulé` | une action a échoué ; **plus rien** n'est réservé |
| `refusé` | la responsable a dit non |
| `expiré` | personne n'a répondu à temps |
| `à préciser` | l'agent n'a pas abouti à une proposition valable |

| Adresse de l'agence | Rôle |
|------|--------|
| `POST /v1/chat/completions` | le modèle, au format OpenAI |
| `GET /catalogue/trains/Rome` | offres : `ref`, `prix` ; de même pour `hotels` |
| `POST /trains`, `/hotels`, `/paiements`, `/messages` | agir, avec l'en-tête `Idempotency-Key` |
| `DELETE /trains/CLE` | annuler par la clé, même si rien n'existe |

**Règles à respecter.**

- Clés : `<voyage>-trains`, `<voyage>-hotels`, `<voyage>-paiements`.
- Quatre essais au plus par action. Une annulation, elle, ne renonce jamais.
- Un refus définitif (4xx, sauf 429) n'est pas réessayé.
- Le total est calculé par votre code, avec les prix du catalogue.
- La première décision compte. Les suivantes sont ignorées.

# Travail demandé

## Découverte

**45 minutes : un premier workflow.**

1. Démarrez `workflows/voyage`. Lancez un voyage à Lyon avec la commande du cours, puis lisez son histoire dans l'interface.
2. Écrivez un ouvrier avec une seule activité : `chercher`.
3. Arrêtez votre ouvrier, lancez un voyage, attendez, redémarrez l'ouvrier. Que s'est-il passé pendant l'attente ?

## Application

1. **Activités, délais, reprises (45 minutes).** Réservez train et hôtel. Provoquez des pannes avec `/remise`.
2. **Saga (45 minutes).** Ajoutez le paiement, puis les annulations. Faites passer `test_carte_refusee`, puis `test_reponse_perdue`.
3. **L'agent (45 minutes).** Le modèle choisit les outils, six tours au plus. Tuez l'ouvrier au troisième tour : combien d'appels au modèle sont refaits ?
4. **L'accord (30 minutes).** Un message, un délai de trois jours, une question `ou_en_est`.

## Approfondissement

**30 minutes : la version 2.**

1. Enregistrez l'histoire d'un voyage terminé : `temporal workflow show --output json`.
2. Ajoutez l'envoi d'un message au voyageur après la réservation. Rejouez l'ancienne histoire. Lisez l'erreur.
3. Corrigez avec une rustine. Quand pourrez-vous la retirer ?

# Critères de réussite

- Les treize tests passent.
- Vous savez montrer, dans l'interface, l'instant exact d'une panne et celui de la reprise.
- Aucun appel réseau, aucune horloge, aucun hasard dans le workflow.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 20 --langage python3
```

Votre dossier : copiez-le sous `examples/20/solution/`, avec un `Makefile` et le fichier vide `.image-durable`.

# Durée par étape

| Étape | Durée |
|--------------|-----|
| Premier workflow | 45 min |
| Activités, délais, reprises | 45 min |
| Saga | 45 min |
| Agent | 45 min |
| Accord | 30 min |
| Version 2 | 30 min |

# Indices

::: {.indice titre="1, le voyage reste « Running » et rien ne bouge"}
Aucun ouvrier n'écoute cette file. Comparez le nom de la file, lettre à lettre, dans la commande et dans l'ouvrier.
:::

::: {.indice titre="2, l'ouvrier Python refuse de démarrer : « Failed validating workflow »"}
Le fichier du workflow importe le réseau. Rangez les activités dans un autre fichier.
:::

::: {.indice titre="3, il reste un paiement après l'annulation"}
Vous notez l'annulation après l'action. Relisez l'exemple `04_saga.py`, colonne « réponse perdue ».
:::

::: {.indice titre="4, la reprise prend plus de dix secondes"}
C'est normal. Cherchez `WORKFLOW_TASK_TIMED_OUT` dans l'histoire.
:::

::: {.indice titre="5, « Nondeterminism error » après votre modification"}
Une étape de plus, de moins, ou déplacée. `patched` en Python et JavaScript, `GetVersion` en Go.
:::
