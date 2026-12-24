# Contexte

Votre équipe veut héberger son propre modèle. Trois personnes ont mesuré trois débits différents, avec trois méthodes. Vous écrivez l'outil qui mettra tout le monde d'accord, puis vous décidez avec lui.

# Objectifs

- Faire tourner le même modèle dans deux moteurs.
- Écrire un banc de mesure fiable.
- Comparer trois quantifications, en vitesse et en qualité.
- Trouver le point de rupture d'un service.

# Prérequis

- Mini-labs du chapitre 05 terminés.
- `./moteur.sh preparer` exécuté : environ 10 Go de disque. Sans carte graphique, `GPU=non`.
- Un langage au choix. Les solutions fournies sont en C, C++23, Go, Rust, Node.js et Python.

# Architecture de départ

- Votre travail : `examples/05/travail/banc/`.
- Le serveur fourni : `examples/05/workflows/moteur/`.

L'adresse du service arrive par la variable `LLM_BASE_URL`, jamais dans le code.

# Contrat d'entrée et de sortie

Le programme lit une demande en JSON sur l'entrée standard :

```{include="examples/05/donnees/demande-exemple.json" lignes="1-2"}
```

`delai_s`, facultatif, vaut 120. Il affiche une ligne de JSON :

| Champ | Contenu |
|-------|-------------|
| `reussies` | nombre de mesures valables |
| `echecs` | nombre d'échecs par raison, objet vide si aucun |
| `ttft_ms` | `mediane`, `min`, `max`, ou `null` |
| `debit` | `mediane`, `min`, `max`, en jetons par seconde et par client, ou `null` |
| `debit_total` | jetons réussis, divisés par la durée totale des mesures |

**Règles.**

1. La requête est en flux, à température 0, avec `stream_options.include_usage`.
2. Les demandes de chauffe partent d'abord, une par une. Elles ne comptent jamais, même ratées.
3. Le TTFT s'arrête au premier contenu **non vide** : `content`, `reasoning_content` ou `reasoning`.
4. Débit d'un client : (jetons − 1) / (dernier contenu − premier contenu). Les jetons viennent de `usage`.
5. `simultanees` demandes au plus sont en cours au même moment.
6. Raisons d'échec : `http_CODE`, `coupure` si `[DONE]` n'arrive jamais, `delai`, `vide` si aucun contenu ou aucun jeton.

Code de sortie : 0 si au moins une mesure réussit, 1 si toutes échouent, 2 si la demande est invalide. Dans ce dernier cas, rien n'est envoyé.

# Travail demandé

## Découverte

**45 minutes : deux moteurs, un modèle.**

1. Servez Q4_K_M avec llama.cpp. Posez une question avec `curl`.
2. Démarrez Ollama avec `make modele`. Copiez le même GGUF dans son conteneur, puis créez un modèle avec un `Modelfile` d'une ligne : `FROM /chemin/du/fichier.gguf`.
3. Posez la même question aux deux. Expliquez la réponse vide que vous risquez d'obtenir.
4. Comparez les réglages par défaut : places, contexte, réflexion, déchargement.

N'allumez qu'un moteur à la fois : la carte est trop petite pour deux.

## Application

**45 minutes : le banc.**

1. Mesurez une seule demande. Affichez l'instant de chaque bloc et observez le premier.
2. Ajoutez chauffe, répétitions et résumé.
3. Ajoutez les échecs, puis les demandes simultanées.
4. Faites passer les 12 tests.

**45 minutes : trois quantifications.**

1. Mesurez Q8_0, Q4_K_M et Q2_K avec votre banc : cinq passages, 96 jetons.
2. Lancez `qualite/evaluer.py` sur chacune. **Lisez les échecs**, pas seulement le score.
3. Ajoutez dix questions de votre métier.
4. Écrivez votre choix en trois phrases, avec les conditions de mesure.

## Approfondissement

**45 minutes : le point de rupture.**

1. Tracez TTFT et débit total pour 1, 2, 4, 8, 16 et 32 clients, avec 8 places.
2. Recommencez avec 2 places. Prédisez d'abord la rupture.
3. Avec 16 places, que devient le contexte de chacune ? Et la mémoire ?
4. Rédigez une note de dimensionnement pour 300 personnes : loi de Little, débit, marge, risque.

# Critères de réussite

- Les 12 tests communs passent.
- Votre débit s'écarte de moins de 5 % de celui de `llama-bench`.
- Le choix de quantification cite une vitesse, une qualité et une limite.
- Les serveurs sont arrêtés à la fin : `./moteur.sh arreter` et `make modele-arret`.

# Commande de test

```bash
SOLUTION=$PWD/examples/05/travail/banc \
  python3 -m unittest discover -s examples/05/tests -v
```

Les tests n'utilisent ni modèle ni carte : ils démarrent un serveur dont les délais sont connus.

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte : deux moteurs | 45 min |
| Application : le banc | 45 min |
| Application : trois quantifications | 45 min |
| Approfondissement : le point de rupture | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Utilisez une horloge monotone : `time.perf_counter()`, `time.Now()` en Go, `performance.now()`. L'heure du système peut reculer.
:::

::: {.indice titre="deuxième niveau"}
Un flux coupé se termine normalement, sans exception. Seule l'absence de `[DONE]` le trahit.
:::

::: {.indice titre="troisième niveau"}
En Node.js, un paquet réseau peut contenir une demi-ligne. `readline` recolle les morceaux pour vous.
:::
