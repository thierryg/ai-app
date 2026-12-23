# Contexte

Votre équipe démarre une plateforme d'administration Linux assistée par IA. Avant tout développement, il faut un poste de travail identique pour chacun et un premier programme qui interroge un modèle. Plusieurs langages cohabiteront dans la plateforme.

# Objectifs

- Mettre en route le poste et exécuter le programme de référence dans les sept langages.
- Écrire un client qui interroge un modèle et traite proprement chaque panne.
- Écrire un outil qui diagnostique un poste mal configuré.
- Porter le client dans un second langage et comparer.

# Prérequis

- Git, Docker et Docker Compose, Python 3.11 ou plus récent.
- Environ 6 Go d'espace disque libre pour les images.
- Avoir terminé les trois mini-labs du chapitre.

# Architecture de départ

Le dossier `outils/faux-llm` fournit un serveur de modèle factice. Il répond « Écho : » suivi de votre question. Vos programmes le trouvent grâce à la variable `LLM_BASE_URL`.

Vous écrivez votre code dans `examples/01/travail/<langage>/`, avec un `Makefile` contenant trois cibles :

| Cible | Rôle |
|--------|------------|
| `construire` | compile ou vérifie le programme |
| `commande` | affiche la commande de lancement |
| `executer` | lance le programme avec la variable `QUESTION` |

# Contrat d'entrée et de sortie

| Variable | Obligatoire | Rôle |
|----------|------|------------|
| `LLM_BASE_URL` | oui | adresse de base, terminée par `/v1` |
| `LLM_MODEL` | non | modèle, `faux-llm-1` par défaut |
| `LLM_API_KEY` | non | envoyée dans `Authorization: Bearer …` si elle existe |
| `LLM_REASONING_EFFORT` | non | copiée dans le champ `reasoning_effort` si elle existe |

Le programme reçoit **un seul argument** : la question. Il écrit le texte de la réponse sur la sortie standard, et `jetons : N en entrée, M en sortie` sur la sortie d'erreur.

| Code de sortie | Situation |
|------|--------------|
| 0 | réponse affichée |
| 2 | argument ou `LLM_BASE_URL` absent |
| 3 | serveur injoignable ou délai de 30 secondes dépassé |
| 4 | code HTTP différent de 200 |
| 5 | réponse illisible ou incomplète |

En cas d'échec, la sortie standard reste vide et le message commence par `erreur : `. La clé n'apparaît jamais.

# Travail demandé

## Découverte

**45 minutes.** Lancer le poste et exécuter les sept programmes.

1. Construisez les images avec `make images`.
2. Démarrez le workflow `examples/01/workflows/poste` et expliquez chaque ligne affichée.
3. Lancez `python3 scripts/tester_exemples.py --chapitre 01`. Combien de langages passent ?
4. Ouvrez le client du langage que vous connaissez le mieux. Repérez les cinq codes de sortie.

## Application

**45 minutes : le client.** Dans le langage de votre choix, sans copier la solution.

1. Écrivez d'abord le cas nominal.
2. Ajoutez les erreurs une par une, en testant chacune : serveur arrêté, code 401, JSON tronqué.
3. Vérifiez une question contenant des guillemets, des accents et un retour à la ligne.

**45 minutes : le diagnostic.** Écrivez un outil qui vérifie au moins Git, Docker, le démon Docker, l'espace disque, un port et l'accès au modèle.

1. Chaque contrôle affiche un état, un détail et **un remède**.
2. Le code de sortie est 1 dès qu'un élément indispensable manque.
3. Prouvez qu'il signale trois défauts : outil absent, port occupé, modèle injoignable.

## Approfondissement

**45 minutes.** Portez votre client dans un second langage, choisi dans une autre famille : avec ou sans ramasse-miettes, compilé ou interprété. Remplissez ensuite ce tableau.

| Question | Langage 1 | Langage 2 |
|------------|------|------|
| Comment une erreur est-elle signalée ? | | |
| Qui libère la mémoire et la connexion ? | | |
| Comment distinguer un champ absent d'un champ vide ? | | |
| Combien de dépendances externes ? | | |

# Critères de réussite

- Les dix tests communs passent dans vos deux langages.
- Le diagnostic signale les trois défauts et propose un remède pour chacun.
- Une question avec guillemets et emoji revient intacte.
- Vous savez expliquer chaque ligne de votre code.

# Commande de test

Démarrez le serveur factice, puis lancez les tests en indiquant votre dossier.

```bash
python3 outils/faux-llm/faux_llm.py --port 8099 &
export LLM_BASE_URL=http://127.0.0.1:8099/v1
SOLUTION=$PWD/examples/01/travail/python3 \
  python3 -m unittest discover -s examples/01/tests -v
```

# Durée par étape

| Étape | Durée |
|------------|------|
| Découverte | 45 min |
| Application : client | 45 min |
| Application : diagnostic | 45 min |
| Approfondissement | 45 min |
| **Total** | **3 h** |

# Indices

::: {.indice titre="premier niveau"}
Testez chaque panne avec `curl` avant de la programmer. Vous saurez ainsi à quoi ressemble la réponse.
:::

::: {.indice titre="deuxième niveau"}
Ne fabriquez jamais le JSON en collant des chaînes : un guillemet dans la question casserait la requête. Utilisez la bibliothèque JSON du langage.
:::

::: {.indice titre="troisième niveau"}
Traitez les erreurs dans l'ordre où elles arrivent : connexion, code HTTP, format JSON, puis présence des champs. Une seule fonction, quatre sorties possibles.
:::
