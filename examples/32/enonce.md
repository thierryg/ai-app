# Contexte

Le parking du Port veut un assistant vocal à la borne de sortie. Une personne pose sa question ; l'écran de la borne donne l'état des parkings. Le premier essai a duré une matinée : l'assistant répondait après cinq secondes, parlait par-dessus les gens, et s'interrompait tout seul en entendant sa propre voix.

On vous confie **le meneur** : le programme qui décide à qui est le tour.

# Objectifs

- Décrire une capture d'écran sans inventer.
- Transcrire une question orale, et écarter ce qui n'en est pas une.
- Répondre à voix haute, phrase par phrase.
- Se laisser interrompre, et se souvenir de ce qui a été entendu.
- Mesurer la latence, étape par étape.

# Prérequis

- Les mini-labs du chapitre 32.
- Python 3. Pour un autre langage : `make images`.
- Pour les étapes avec modèles : `make image-voix`, et un modèle qui voit (`examples/32/README.md`).

# Architecture de départ

| Élément | Contenu |
|---|------|
| `donnees/conversation.json` | tous les réglages ; aucun nombre ne doit être écrit dans votre programme |
| `donnees/exemple.jsonl` | une conversation enregistrée, avec une interruption |
| `workflows/vision/` | `interroger.py` et `captures.py`, fournis |
| `workflows/assistant/` | l'oreille, la voix, le micro simulé, fournis ; il importe `solution/python3`, à remplacer par le vôtre |
| le meneur | **à vous de l'écrire** |

# Contrat d'entrée et de sortie

L'entrée standard donne un événement JSON par ligne. La sortie donne un ordre JSON par ligne, **aussitôt**. Le chemin des réglages est dans `CONVERSATION`. Les champs sont dans la « Référence technique » du cours. Points à respecter à la lettre :

| Point | Attendu |
|-----|------------|
| Temps | en millisecondes ; un temps plus petit que le précédent est une erreur |
| Début de parole | `debut_ms` de voix d'affilée ; `coupure_ms`, au seuil `seuil_coupure`, quand l'assistant parle |
| Fin de parole | `silence_ms` de silence d'affilée ; la parole finit à la **dernière trame de voix** |
| Phrase | finit par `.`, `!`, `?` ou `…`, à partir de `mots_min` mots, hors abréviations et numéros de liste |
| Phrase longue | coupée à la dernière virgule possible, sinon à la limite |
| Mémoire | les phrases finies, plus la part de la phrase coupée : mots x temps écoulé / durée, arrondi vers le bas |
| Tour dépassé | un événement d'un tour coupé est ignoré, sauf sa transcription, qui rejoint la question suivante |
| Ligne fausse | `{"erreur": "ligne 3 : …"}`, et l'on continue |
| Réglage dangereux | `coupure_ms` plus petit que `parole_min_ms` : code de sortie 2 |

# Travail demandé

## Découverte

**45 minutes : décrire une capture d'écran.** Avec `workflows/vision`, posez au modèle cinq questions sur le tableau de bord, dont deux dont l'image ne contient **pas** la réponse. Calculez d'abord le nombre de jetons, puis comparez. Réduisez l'image jusqu'à la première erreur. Écrivez la taille de caractère à ce moment-là.

## Application

**45 minutes : transcrire la question orale.** Écrivez la première moitié du meneur : début et fin de parole, ordre `transcrire`, filtres sur la transcription, ordre `demander`.

**45 minutes : répondre à voix haute.** Ajoutez le découpage en phrases, les ordres `dire`, la fin de la réponse, la panne. Quand les tests passent, lancez `workflows/assistant` avec de vrais modèles.

## Approfondissement

**45 minutes : réduire la latence et gérer l'interruption.** Ajoutez l'ordre `taire`, la mémoire de ce qui a été entendu, et `latence`. Notez les cinq durées d'une vraie conversation. Choisissez **un** réglage à changer, prédisez l'effet, mesurez. Qu'avez-vous perdu en échange ?

# Critères de réussite

| Critère | Seuil |
|---|---|
| Tests communs | 51 sur 51 |
| Transcription inventée | jamais envoyée au modèle |
| Interruption | la mémoire ne contient que ce qui a été entendu |
| Panne du modèle | la personne entend une phrase, jamais un silence |
| Mesure | cinq durées notées, et une prédiction écrite avant |

# Commande de test

```bash
SOLUTION=examples/32/solution/python3 python3 -m unittest discover -s examples/32/tests
python3 scripts/tester_exemples.py --chapitre 32 --langage rust
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte : décrire une capture d'écran | 45 min |
| Application : transcrire la question orale | 45 min |
| Application : répondre à voix haute | 45 min |
| Approfondissement : réduire la latence et gérer l'interruption | 45 min |

# Indices

::: {.indice titre="Par où commencer ?"}
Dessinez trois états : personne ne parle, la personne parle, l'assistant répond. Écrivez sur chaque flèche l'événement qui la fait suivre. Il n'y a pas d'autre structure dans le programme.
:::

::: {.indice titre="Le même mot arrive en deux morceaux"}
Les jetons ne respectent pas les mots : `par`, puis `king `. Gardez le reste tant qu'un blanc n'est pas arrivé.
:::

::: {.indice titre="L'assistant s'interrompt tout seul"}
Quel seuil appliquez-vous pendant qu'il parle ? Et combien de millisecondes exigez-vous avant de le couper ?
:::
