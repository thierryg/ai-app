# Contexte

L'équipe d'astreinte veut un assistant qui constate avant de parler. Il pourra lister des journaux, en lire la fin et demander l'état d'un service. Rien d'autre. Vous écrivez la boucle, les trois outils, et les refus.

# Objectifs

- Écrire une boucle d'outils qui s'arrête toujours.
- Refuser les arguments hostiles, avec un message utile.
- Exécuter plusieurs appels en parallèle, sous un délai.
- Empêcher un outil de lire vos secrets.

# Prérequis

- Mini-labs du chapitre 08 terminés.
- Un langage au choix : Python, Go, Rust, C, C++23, Node.js ou Java.
- Le moteur du chapitre 05 pour les essais réels. Les tests s'en passent.

# Architecture de départ

- Les contrats : `examples/08/donnees/outils.json`. Ne les recopiez pas dans le code.
- Des journaux et une sonde d'exercice : `examples/08/donnees/`.
- Votre travail : `examples/08/travail/agent/`.
- Un `Makefile` avec les cibles `construire` et `executer`, comme dans `solution/`.

# Contrat d'entrée et de sortie

`agent outils.json` lit la question sur l'entrée standard et écrit la réponse finale sur la sortie standard.

| Variable | Rôle | Défaut |
|---------|-----------|------|
| `LLM_BASE_URL` | adresse, avec `/v1` | obligatoire |
| `JOURNAUX` | dossier des journaux | obligatoire |
| `SONDE` | programme qui donne l'état d'un service | obligatoire |
| `SERVICES` | services permis, séparés par des virgules | aucun |
| `TOURS_MAX` | appels au modèle | 6 |
| `DELAI_OUTIL_MS` | durée maximale de la sonde | 2000 |
| `TAILLE_MAX` | octets rendus par `lire_journal` | 4000 |
| `LLM_MODEL`, `LLM_API_KEY` | modèle et clé | |

| Outil | Résultat rendu au modèle |
|---------|-------------|
| `lister_journaux` | `{"resultat": ["base.log", "web.log"]}` |
| `lire_journal` | `{"resultat": "…", "tronque": false}` |
| `etat_service` | `{"resultat": "failed", "code": 3}` |
| tout refus ou échec | `{"erreur": "…", "conseil": "…"}` |

Sur l'erreur standard, une ligne par appel, puis une ligne de bilan :

```text
outil=etat_service statut=ok
tours=2 appels=1
```

`statut` vaut `ok`, `refuse`, `erreur` ou `delai`.

| Code | Sens |
|---|-------------|
| 0 | réponse finale obtenue |
| 1 | modèle en panne, ou réponse inutilisable |
| 2 | mauvais usage, rien n'est envoyé |
| 3 | limite de tours atteinte |
| 4 | même appel demandé une troisième fois |

**Règles.**

1. Rendez le message du modèle tel quel, puis un résultat par appel, dans l'ordre.
2. Si la raison de fin n'est ni `stop` ni `tool_calls`, n'exécutez rien.
3. Un nom de journal suit le motif `[a-z0-9][a-z0-9_-]{0,63}\.log`. Les liens symboliques sont ignorés.
4. La sonde est lancée sans shell, avec `PATH=/usr/bin:/bin` pour seul environnement.
5. Après le délai, la sonde *et ses enfants* sont arrêtés.
6. Un résultat coupé garde la fin, et ne commence pas au milieu d'une lettre.
7. Aucun chemin interne n'apparaît dans un message rendu au modèle.

# Travail demandé

## Découverte

**45 minutes : un outil, un aller-retour.**

1. Envoyez une question et les contrats avec `curl`. Repérez `id`, `name` et `arguments`.
2. Écrivez `etat_service`, puis un aller-retour complet, sans boucle.
3. Dessinez la séquence. Marquez l'endroit exact où quelque chose s'exécute.

## Application

**45 minutes : la boucle complète, avec ses limites.**

1. Transformez l'aller-retour en boucle. Ajoutez `TOURS_MAX`.
2. Ajoutez la détection de répétition. Quels arguments la trompent ?
3. Traitez une réponse coupée et un modèle en panne.

**45 minutes : outils en lecture seule et validation.**

1. Ajoutez `lister_journaux` et `lire_journal`.
2. Écrivez les refus, puis lancez les tests hostiles un par un.
3. Remplissez la matrice de vos trois outils : effet, étendue, risque, contrôle.

## Approfondissement

**45 minutes : appels parallèles et délais.**

1. Exécutez les appels d'un même tour en parallèle, sans changer l'ordre des résultats.
2. Ajoutez le délai. Vérifiez avec `ps` qu'aucun enfant de la sonde ne survit.
3. Affaiblissez une description dans une copie de `outils.json`. Mesurez avec `mesures/choix.py`, corrigez, mesurez encore.

# Critères de réussite

- Les 23 tests communs passent.
- Aucun appel ne passe par un shell.
- La clé d'API n'est visible ni dans la sonde, ni dans les messages.
- Vous savez dire quelle ligne de votre code donne chaque droit.

# Commande de test

```bash
python3 scripts/tester_exemples.py --chapitre 08 --langage python3
```

# Durée par étape

| Étape | Durée |
|--------------------|------|
| Découverte | 45 min |
| Application, boucle | 45 min |
| Application, outils | 45 min |
| Approfondissement | 45 min |

# Indices

::: {.indice titre="1, le délai est dépassé mais mon programme attend encore"}
Votre sonde a lancé un autre programme, qui garde le tuyau de sortie ouvert. Placez la sonde dans son propre groupe de processus, puis arrêtez le groupe entier.
:::

::: {.indice titre="2, un nom refusé par le motif est pourtant accepté"}
Le motif doit couvrir *toute* la chaîne. Certaines fonctions acceptent un retour à la ligne final, d'autres cherchent le motif n'importe où. En C, un caractère nul termine le texte avant la vraie fin.
:::

::: {.indice titre="3, les résultats arrivent dans le désordre"}
Préparez une case par appel avant de lancer les tâches. Chaque tâche remplit la sienne. Ajoutez les cases à l'historique une fois toutes les tâches finies.
:::
