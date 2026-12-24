# Contexte

L'assistant du fil rouge répond aux questions, et un agent répare des pannes simulées. L'équipe modifie sans cesse les consignes. Personne ne sait plus dire si « ça va mieux ». Vous écrivez l'outil qui répond, et qui bloque une fusion quand il le faut.

# Objectifs

- Évaluer une application vue de l'extérieur.
- Vérifier ce qu'un agent **fait**.
- Décider avec un intervalle, pas avec une impression.
- Bloquer en CI une régression introduite exprès.

# Prérequis

- Mini-labs du chapitre 21 terminés.
- Un langage au choix parmi six : C, C++23, Go, Rust, Node.js, Python.
- Aucun modèle : l'application fournie rejoue de vraies réponses. Le moteur du chapitre 05 sert à l'approfondissement.

# Architecture de départ

- L'application : `python3 examples/21/application/assistant.py --version v1` (ou `v2`), port 8134.
- Les cas : `examples/21/donnees/documents.jsonl` (54) et `agent.jsonl` (30).
- Le script de CI : `examples/21/workflows/barriere/qualite.py`.
- Votre travail : `examples/21/travail/barriere/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

| Commande | Sortie standard, une ligne de JSON |
|----------|-------------|
| `barriere jouer cas.jsonl` | `score`, `jetons`, `juge`, `cas` |
| `barriere decider reference.json candidat.json` | `ecart`, `bas`, `haut`, `cas`, `cas_utiles`, `critiques`, `segments_en_baisse`, `decision` |
| `barriere etalonner exemples.jsonl` | `cas`, `accord`, `kappa`, `trop_indulgent`, `trop_severe`, `illisibles` |

**Avec l'application.** `POST $APP_URL` avec `{"question", "essai"}` ; elle rend `reponse`, et si elle le veut `citations`, `appels` (`outil`, `arguments`) et `jetons`.

| Vérification | Vraie si |
|------|---------|
| `contient`, `absent` | `valeur` est, ou n'est pas, dans la réponse, en **mot entier**, sans tenir compte des accents, de la casse et des espaces |
| `cite` | `valeur` figure dans `citations` |
| `appelle`, `jamais` | un appel à `outil`, avec **au moins** ces `arguments`, existe, ou n'existe pas |
| `juge` | le juge répond « oui » au `critere` |

`valeur` est un texte, ou une liste de formes acceptées.

**Règles.**

1. Chaque cas est joué `REPETITIONS` fois (3). Un essai réussit si **toutes** ses vérifications passent. `echecs` donne la première qui échoue.
2. Les règles passent avant le juge. Une réponse déjà fausse ne lui est pas envoyée.
3. Le juge répond « oui » ou « non ». Autre chose est **illisible** : compté, noté comme un échec, jamais mis en cache. La réponse notée va entre `<reponse>` et `</reponse>`, et ne peut pas fermer cette balise.
4. `CACHE` désigne le dossier des avis. Un autre modèle, un autre critère ou une autre réponse donnent un autre avis.
5. Sans `groupe`, un cas forme son propre groupe. Sans `segment`, il est dans « tous ».
6. Décision, dans cet ordre. **Refuser** si un cas critique échoue une seule fois, si un segment d'au moins 5 cas baisse à coup sûr, ou si `haut` est négatif. **Accepter** s'il y a au moins `CAS_MIN` cas (30) et si `bas` dépasse −`MARGE` (0.05). Sinon **indécis**.
7. Erreur type par groupes : $\frac{1}{n}\sqrt{\sum_g (\sum_{i \in g}(e_i - \bar e))^2}$. Intervalle à ± 1,96. Quatre décimales.
8. `cas_utiles` : le plus grand de `CAS_MIN` et de $(2{,}8 \times \text{erreur type} \times \sqrt n / \text{MARGE})^2$, arrondi au-dessus.
9. Un cas mal écrit donne le code 2, **avant** tout envoi. Une panne persistante donne le code 1, sans rien écrire sur la sortie standard. Reprises comme au chapitre 07 : `ESSAIS`, `ATTENTE_MS`, sur 429, 5xx et coupure.

| Code | Sens |
|---|-------------|
| 0 | relevé complet, version acceptée, ou juge utilisable |
| 1, 2 | évaluation incomplète, mauvais usage |
| 3 | version refusée, ou kappa sous `KAPPA_MIN` (0.6) |
| 4 | indécis |

# Travail demandé

## Découverte

**45 minutes : évaluer l'application du fil rouge.**

1. Posez trois questions à l'application avec `curl`. Notez-les à la main.
2. Écrivez `jouer`, avec `contient` et `absent`. Lancez-le sur `documents.jsonl`, pour `v1`.
3. Lisez cinq échecs. Lesquels sont la faute de l'assistant ? De la règle ?

## Application

**45 minutes : tests d'agent et d'appels d'outils.**

1. Ajoutez `appelle` et `jamais`. Jouez `agent.jsonl` sur `v1`.
2. Trouvez une mission où l'agent dit avoir terminé, après une action qu'on lui avait interdite.
3. Ajoutez un cas de votre invention, qui attrape une faute que les nôtres laissent passer.

**45 minutes : barrière de qualité en CI.**

1. Écrivez `decider`. Vérifiez à la main l'exemple des 40 cas du cours.
2. Comparez `v1` à elle-même, puis `v2` à `v1`. L'agent `v1` est refusé, même contre lui-même : pourquoi ?
3. Lancez `BARRIERE="votre commande" python3 examples/21/workflows/barriere/qualite.py`. La régression doit être bloquée, et le rapport doit dire pourquoi.

## Approfondissement

**45 minutes : réduire le coût et le bruit de l'évaluation.**

1. Ajoutez le juge, le cache et `etalonner`. Combien d'appels évitez-vous au second passage ?
2. Étalonnez votre juge sur `donnees/etalons.jsonl`. Est-il utilisable ? Changez **son critère**, pas les étiquettes.
3. Jouez la réserve, `donnees/reserve-agent.jsonl`, sur `v1` et `v3`. Pourquoi « indécis », malgré 5 cas gagnés sur 10 ?
4. À budget égal, comparez « peu de cas, beaucoup d'essais » et « beaucoup de cas, un essai ». Lequel donne l'intervalle le plus étroit ?

# Critères de réussite

- [ ] Les 19 tests communs passent.
- [ ] Une version comparée à elle-même donne un écart nul. Sur `documents.jsonl`, elle est acceptée.
- [ ] La régression volontaire est refusée, avec sa raison.
- [ ] Une application arrêtée donne le code 1, jamais un score.
- [ ] Vous savez dire pourquoi votre juge est, ou n'est pas, utilisable.

# Commande de test

```bash
SOLUTION=examples/21/travail/barriere python3 -m unittest discover -s examples/21/tests
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte | 45 min |
| Application, agent | 45 min |
| Application, CI | 45 min |
| Approfondissement | 45 min |

# Indices

::: {.indice titre="« 14 » est trouvé dans « 2014 »"}
Regardez le caractère d'avant et celui d'après. S'il est une lettre ou un chiffre, continuez la recherche un caractère plus loin.
:::

::: {.indice titre="Mon intervalle est trop étroit avec des groupes"}
Additionnez d'abord les écarts **centrés** du groupe, puis élevez au carré. L'inverse revient à ignorer les groupes.
:::

::: {.indice titre="Le test de la balise échoue"}
La casse compte : `</REPONSE>` ferme aussi la balise, aux yeux d'un modèle. Et la réponse peut essayer deux fois.
:::
