# Contexte

L'équipe d'exploitation a un agent qui lit les journaux et sait redémarrer un service, purger des journaux, écrire à des équipes. Personne ne veut le laisser agir seul. Personne ne veut non plus cliquer cent fois par jour. Vous construisez la console qui les réconcilie.

# Objectifs

- Montrer l'exécution d'un agent, étape par étape, en AG-UI 1.0.
- Faire approuver, modifier ou refuser une action, conséquences sous les yeux.
- Garantir qu'aucune action n'a lieu sans décision enregistrée, et qu'aucune n'a lieu deux fois.
- Retrouver la conversation après une déconnexion ou un redémarrage.

# Prérequis

- Flux d'une API de LLM (chapitre 06), boucle d'agent (chapitre 13).
- Mini-labs du chapitre 18 terminés.
- Aucun modèle n'est nécessaire pour les tests. Le workflow utilise le moteur du chapitre 05.

# Architecture de départ

- `examples/18/monde/monde.py` : la salle des machines simulée. Elle donne des aperçus et agit une fois par clé.
- `examples/18/page` : une page complète. Elle marchera avec votre console, sans modification.
- `examples/18/tests/test_console.py` : 29 comportements, communs à tous les langages.
- `examples/18/tests/ag-ui-1.0.json` : le schéma officiel. Chaque événement lui est comparé.
- Votre travail : `examples/18/travail/<langage>/`, avec un `Makefile` et les cibles `construire`, `commande` et `executer`.

# Contrat d'entrée et de sortie

Le programme reçoit un numéro de port. Chaque requête porte `Authorization: Bearer <jeton>`.

| Adresse | Droit | Réponse |
|--------|---|---------|
| `POST /agent` | `demander`, ou `approuver` avec `resume` | le flux d'événements |
| `GET /fils/ID` | `lire` | la dernière exécution depuis son début, puis en direct |
| `POST /fils/ID/annuler` | `demander` | arrêt, connexion au modèle fermée |
| `POST /apercu` | `approuver` | l'aperçu d'une action et son `empreinte` |
| `GET /audit` | `lire` | le registre, une ligne JSON par fait |
| `GET /sante` | aucun | 200 |

La réponse à une interruption :

```json
{"interruptId": "…", "status": "resolved",
 "payload": {"approved": true, "empreinte": "…", "motif": "", "editedArgs": {"service": "base", "garder_jours": 60}}}
```

| Variable | Rôle |
|------|----------|
| `MONDE_URL` | la salle des machines |
| `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` | le modèle |
| `JETONS` | jeton → nom et droits |
| `DOSSIER` | conversations et registre `audit.jsonl` |
| `DELAI_ACCORD` | secondes avant expiration, 900 par défaut |
| `SEUIL` | une action réversible qui touche au plus ce nombre de personnes se fait sans demander |
| `PAGE` | dossier de la page à servir |
| `ADRESSE` | adresse d'écoute, `127.0.0.1` par défaut |

**Règles à respecter.**

- La décision est écrite dans le registre **avant** l'action.
- Un accord porte l'empreinte de l'aperçu affiché. Si l'aperçu a changé, on redemande.
- Le même envoi, deux fois : la même exécution. Une décision contraire : 409.
- La clé d'idempotence est le numéro de l'appel d'outil.
- Demande expirée : 410. Réponse incomplète : 422.
- De l'historique envoyé par la page, seule la dernière question compte.
- Après un refus, les actions suivantes du même lot sont redemandées.

# Travail demandé

## Découverte

**45 minutes : afficher la progression d'un agent.**

1. Déroulez une exécution qui ne fait que lire. Émettez `RUN_STARTED`, les photos, les étapes, le texte, les appels d'outils, `RUN_FINISHED`.
2. Validez chaque événement avec le schéma officiel.
3. Ouvrez la page. Ajoutez l'arrêt : le modèle doit se taire, pas seulement la page.

## Application

**45 minutes : approuver, modifier ou refuser.**

1. Une action demande un aperçu, puis finit l'exécution par une interruption.
2. `resume` reprend : décision au registre, aperçu refait, action, suite du raisonnement.
3. Traitez les cas désagréables : deux clics, situation changée, réponse perdue, délai dépassé.

## Approfondissement

**30 minutes : reprise après déconnexion et piste d'audit.**

1. `GET /fils/ID` rejoue depuis le début, puis suit. L'exécution continue sans la page.
2. Arrêtez la console pendant une attente, relancez-la, acceptez.
3. Enchaînez les lignes du registre par leurs empreintes.

**Pour aller plus loin** : branchez le client officiel (`examples/18/interop/client_officiel.mjs`) sur votre console.

# Critères de réussite

- Les 29 tests communs passent.
- La page fournie fonctionne avec votre console.
- Le registre répond seul à la question : qui a accepté quoi, en voyant quoi, et qu'est-il arrivé ?

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 18 --langage python3
```

Un seul test, pendant la mise au point :

```bash
SOLUTION=$PWD/examples/18/travail/python3 python3 examples/18/tests/test_console.py -k accord
```

# Durée par étape

Deux heures. Si le temps manque, gardez la découverte et le début de l'application : un accord, un refus, et le registre.

| Étape | Durée |
|--------------|-----|
| Progression et arrêt | 45 min |
| Approuver, modifier, refuser | 45 min |
| Reprise et audit | 30 min |

# Indices

::: {.indice titre="1, la page reste sur « connexion perdue »"}
Votre flux se termine sans `RUN_FINISHED` ni `RUN_ERROR`. Une exception traverse sans doute votre code. Attrapez-la au plus haut niveau, fermez ce qui est ouvert, puis annoncez l'échec.
:::

::: {.indice titre="2, les deux clics passent tous les deux"}
Regardez ce qui sépare « une décision est attendue » de « c'est moi qui la traite ». Les deux doivent tenir sous un seul verrou, ou dans un seul bloc sans `await`.
:::

::: {.indice titre="3, le modèle refuse la conversation après un arrêt"}
Un appel d'outil sans résultat rend l'historique invalide. Avant de finir, donnez un résultat à chaque appel resté ouvert.
:::

::: {.indice titre="4, l'accord échoue après un redémarrage"}
Qu'avez-vous enregistré avant d'attendre ? Il faut la demande, son empreinte, sa date limite et la conversation.
:::
