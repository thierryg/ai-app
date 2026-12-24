# Contexte

L'agent d'exploitation répare des pannes. Lundi, un responsable montre une réponse : « Qui a payé cela, combien, et pourquoi a-t-il fallu une minute ? » Personne ne sait. Vous rendez l'agent observable : chaque réponse connaît sa trace et son coût. Et la télémétrie ne doit jamais gêner la mission.

# Objectifs

- Lire une trace existante avant d'en écrire une.
- Instrumenter l'agent, le modèle et les outils avec les noms d'OpenTelemetry.
- Construire un tableau de bord et trois alertes qui appellent une action.
- Maîtriser le volume, le coût et les données personnelles.

# Prérequis

- Mini-labs du chapitre 22 terminés, agent du chapitre 13 compris.
- Un langage au choix parmi six : C, C++23, Go, Rust, Node.js, Python.
- Docker pour la plateforme. Les tests n'en ont pas besoin.

# Architecture de départ

- La plateforme : `examples/22/workflows/plateforme`, avec son `README.md`.
- Le monde simulé et ses outils : `examples/13/monde/monde.py`.
- La consigne : `examples/22/donnees/agent.json`.
- Votre travail : `examples/22/travail/agent/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

**Une mission par ligne sur l'entrée standard, un bilan par ligne en sortie.** Commande : `agent agent.json`.

```json
{"tache": "Le cache est en panne.", "conversation": "c-12", "traceparent": "00-4bf92f35…-00f067aa…-01"}
{"etat": "resolu", "reponse": "…", "tours": 5, "jetons": 4893, "cout": 0.001602, "trace": "4bf92f35…"}
```

`etat` vaut `resolu`, `impossible`, `information`, `echec`, `budget` ou `erreur`.

| Span | Nature | Attributs principaux |
|------|--|--------------|
| `invoke_agent exploitation` | interne | jetons et coût **totaux**, `cursus.issue`, `cursus.tours` |
| `chat {modèle}` | client | `gen_ai.usage.*`, `gen_ai.response.time_to_first_chunk`, `cursus.cout` |
| `execute_tool {outil}` | interne | `gen_ai.tool.name`, `gen_ai.tool.call.id` |

**Règles.**

1. Le modèle est appelé en flux, avec `stream_options.include_usage`. Un flux coupé est une erreur ; les jetons déjà payés sont comptés.
2. `traceparent` part vers le modèle et vers les outils. Reçu et valide, il est suivi. Faux, il est ignoré, et la mission continue.
3. Coût : `PRIX="entrée,cache,sortie"`, en euros par million de jetons. Les jetons du cache sont **compris** dans l'entrée.
4. Une étape ratée porte `error.type`, choisi dans une liste courte. Aucune étiquette de métrique sans limite : un outil inventé devient `inconnu`.
5. Aucun contenu par défaut. Avec `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT=SPAN_ONLY`, courriels et téléphones sont masqués.
6. L'envoi suit la réponse, en OTLP sur HTTP et en JSON, vers `/v1/traces`, `/v1/metrics` et `/v1/logs`. Deux secondes au plus par envoi. Ce qui n'est pas parti est gardé pour la mission suivante, dans la limite de `FILE_MAX` spans (512).
7. Tri à la fin : un échec, ou une mission plus longue que `LENT_S` (30), est toujours gardé. Le reste, si les huit derniers chiffres du numéro de trace, divisés par 2³², sont inférieurs à `ECHANTILLON` (1). Métriques et journaux ne sont **jamais** échantillonnés.

# Travail demandé

## Découverte

**45 minutes : brancher la télémétrie existante.**

1. Démarrez la plateforme. Lancez `trafic.py --missions 60 --changement 30`.
2. Dans le tableau de bord, trouvez l'heure du changement. Ouvrez une trace d'avant, une d'après.
3. Depuis une trace, atteignez son journal. Depuis le journal, revenez à la trace.

## Application

**45 minutes : instrumenter l'agent et ses outils.**

1. Écrivez l'agent sans télémétrie, puis les trois sortes de spans.
2. Transmettez `traceparent`. Vérifiez avec `curl` ce que reçoit l'outil.
3. Ajoutez les compteurs, les histogrammes et le journal de fin.

**45 minutes : tableau de bord et alertes.**

1. Branchez votre agent : `AGENT="votre commande" python3 …/trafic.py --missions 60 --changement 30`.
2. Ajoutez un panneau dans `tableau.py`. À quelle question répond-il, à lui seul ?
3. Écrivez une quatrième alerte, son action, et son test dans `regles_test.yaml`.

## Approfondissement

**45 minutes : coût par agent et échantillonnage.**

1. Ajoutez le tri à la fin. Avec `ECHANTILLON=0.05`, combien de traces et combien d'erreurs gardez-vous sur 60 missions, avec `--panne 5` ?
2. Affichez le coût par issue. Que coûte une mission ratée, face à une réussie ?
3. Arrêtez le collecteur pendant le trafic, puis relancez-le. Qu'avez-vous perdu ?

# Critères de réussite

- [ ] Les 23 tests communs passent.
- [ ] Chaque bilan ouvre sa trace, et son coût est celui de la trace.
- [ ] Le collecteur arrêté ne fait échouer aucune mission.
- [ ] Une recherche de « @ » dans vos traces ne rend rien.
- [ ] Chacune de vos alertes dit quoi faire.

# Commande de test

```bash
SOLUTION=examples/22/travail/agent python3 -m unittest discover -s examples/22/tests
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte | 45 min |
| Application, instrumentation | 45 min |
| Application, tableau et alertes | 45 min |
| Approfondissement | 45 min |

# Indices

::: {.indice titre="Un enfant finit après son parent"}
Vous mélangez deux horloges, ou vous arrondissez à la milliseconde. Prenez l'heure murale une fois, au début ; ajoutez ensuite une durée mesurée par l'horloge monotone.
:::

::: {.indice titre="Le collecteur refuse mes entiers"}
En OTLP JSON, les entiers de 64 bits voyagent **en texte** : `{"intValue": "12"}`. Les énumérations restent des nombres.
:::

::: {.indice titre="Le coût est trop élevé"}
Avez-vous retiré les jetons du cache du plein tarif ? Et n'additionnez pas la mission avec ses appels : elle les contient déjà.
:::
