# Contexte

Une équipe d'exploitation veut deux services : une aide qui répond au fil de l'eau, et des fiches d'incident remplies automatiquement. Elle hésite encore entre deux fournisseurs. Vous écrivez le client qui servira aux deux usages, et aux deux fournisseurs.

# Objectifs

- Lire un flux sans perdre un caractère.
- Produire une fiche valide, ou un échec clair.
- Annuler et réessayer sans tromper la personne.
- Changer de format d'API avec une variable.

# Prérequis

- Mini-labs du chapitre 06 terminés.
- Un langage au choix : Python, Go, Rust, C, C++23, Node.js ou Java.
- Le moteur du chapitre 05 pour les essais réels. Les tests s'en passent.

# Architecture de départ

- Votre travail : `examples/06/travail/client/`.
- Le schéma fourni : `examples/06/donnees/incident.schema.json`.
- Un `Makefile` avec les cibles `construire` et `executer`, comme dans `solution/`.

# Contrat d'entrée et de sortie

Le programme a deux commandes. Il lit toujours le texte sur l'entrée standard.

| Commande | Sortie standard |
|-----------|-------------|
| `client discuter` | le texte, affiché au fil de l'eau |
| `client extraire schema.json` | une ligne de JSON validé, ou rien |

| Variable | Rôle | Défaut |
|---------|-----------|------|
| `LLM_BASE_URL` | adresse, avec `/v1` | obligatoire |
| `LLM_API` | `openai` ou `anthropic` | `openai` |
| `LLM_MODEL`, `LLM_API_KEY` | modèle et clé | |
| `LLM_MAX_JETONS` | limite de sortie | 4096 |
| `LLM_REASONING_EFFORT` | transmis au format `openai` seulement | |
| `ESSAIS`, `ATTENTE_MS` | reprises | 3 et 500 |
| `DELAI_S` | durée maximale d'un essai | 120 |

Sur l'erreur standard, une ligne termine chaque réponse complète :

```text
fin=complet entree=23 sortie=14
```

`fin` vaut `complet`, `longueur`, `refus` ou `inconnue`.

| Code | Sens |
|---|-------------|
| 0 | réussite |
| 1 | le fournisseur n'a pas répondu correctement |
| 2 | mauvais usage, rien n'est envoyé |
| 3 | réponse interrompue après un début d'affichage |
| 4 | réponse inutilisable : refusée, coupée ou invalide |
| 130 | arrêt par Ctrl+C |

**Règles.**

1. Assemblez les événements SSE. Un paquet peut couper une ligne, ou une lettre.
2. Sans signal final (`[DONE]` ou `message_stop`), la réponse est interrompue.
3. Réessayez les codes 429 et 5xx, et les coupures, **seulement si rien n'est affiché**.
4. N'attendez jamais moins que `Retry-After`. Respectez `x-should-retry: false`.
5. Validez l'objet vous-même, même si le service promet le schéma.
6. Au format `anthropic`, additionnez les jetons lus et ceux du cache.

# Travail demandé

## Découverte

**45 minutes : un appel complet.**

1. Envoyez une question sans flux, avec `curl`. Annotez chaque champ de la requête et de la réponse.
2. Écrivez `discuter` sans flux. Affichez la raison de fin et la consommation.
3. Provoquez `fin=longueur` avec une limite de 5 jetons.

## Application

**45 minutes : au fil de l'eau.**

1. Passez en flux. Affichez chaque morceau dès sa réception, sans mémoire tampon.
2. Traitez les lignes coupées, `\r\n`, les commentaires et les événements inachevés.
3. Faites passer les tests de flux, dont `un_octet_par_paquet`.

**45 minutes : une fiche valide.**

1. Ajoutez `extraire`. Envoyez le schéma et contrôlez l'objet reçu.
2. Refusez une réponse coupée ou refusée, sans l'analyser.
3. Essayez avec le vrai modèle, puis avec dix messages de votre invention. Notez les valeurs fausses mais valides.

## Approfondissement

**45 minutes : annuler, reprendre, changer.**

1. Ajoutez les reprises, avec une attente qui double et du hasard.
2. Interrompez une longue réponse avec Ctrl+C. Vérifiez dans le journal du serveur que le modèle s'est arrêté.
3. Ajoutez le format `anthropic`. Combien de fonctions avez-vous modifiées ?
4. Lancez `extraire` dans les deux formats sur llama.cpp. Expliquez la différence.

# Critères de réussite

- Les 26 tests communs passent.
- Aucun nom de champ propre à un fournisseur n'apparaît hors de son adaptateur.
- La clé d'API n'apparaît ni dans le code ni dans les messages d'erreur.
- Vous savez montrer une fiche valide et fausse.

# Commande de test

```bash
SOLUTION=$PWD/examples/06/travail/client \
  python3 -m unittest discover -s examples/06/tests -v
```

Les tests démarrent un serveur simulé, qui coupe, ralentit et refuse à la demande.

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte : un appel complet | 45 min |
| Application : au fil de l'eau | 45 min |
| Application : une fiche valide | 45 min |
| Approfondissement : annuler, reprendre, changer | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Séparez trois fonctions : lire des événements, les interpréter, décider de réessayer. Testez la première avec une simple suite d'octets.
:::

::: {.indice titre="deuxième niveau"}
Gardez les octets non terminés entre deux lectures. Décodez seulement une ligne complète.
:::

::: {.indice titre="troisième niveau"}
Une exception « passagère » et une exception « définitive » suffisent. La première transporte l'attente minimale demandée par le serveur.
:::
