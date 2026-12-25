# Contexte

À l'Atelier Numérique, les relectures prennent du retard. Tom approuve en quarante secondes, et deux défauts sont partis chez les clients ce mois-ci. On vous demande un relecteur automatique. Il lit une modification, signale les défauts probables, et laisse la décision à une personne. S'il parle trop, l'équipe le débranchera avant vendredi.

# Objectifs

- Lire une modification sans se tromper de ligne.
- Obtenir d'un modèle des remarques vérifiables, et écarter les autres.
- Ne jamais confondre « rien trouvé » et « pas pu lire ».
- Mesurer la précision et le rappel sur dix défauts connus.

# Prérequis

- Les mini-labs du chapitre 31.
- Python 3. Pour un autre langage : `make images`.
- Pour la mesure : un modèle local (chapitre 05) et Docker.

# Architecture de départ

```bash
cd examples/31/workflows/revue
python3 corpus.py                          # vingt modifications, dont la vérité est prouvée
python3 corpus.py d02-pagination           # une modification, prête à être lue
```

| Élément | Contenu |
|---|------|
| `../../donnees/corpus/` | dix modifications fautives (`d…`), dix saines (`s…`) |
| `../../donnees/relecture.json` | la consigne, le schéma de réponse, les réglages |
| `preuve.py` | le bac à sable, et le jugement d'un test |
| `mesurer.py` | quatre relecteurs comparés ; il appelle `solution/python3`, à remplacer par le vôtre |
| le relecteur | **à vous de l'écrire** |

# Contrat d'entrée et de sortie

L'entrée standard est une modification au format `git diff`. La sortie est une ligne de JSON. Les champs et les raisons sont dans la « Référence technique » du cours. Points à respecter à la lettre :

| Point | Attendu |
|-----|------------|
| Compteurs | les nombres de l'en-tête `@@` décident, pas l'apparence des lignes |
| Modification coupée | code de sortie 2, aucun appel au modèle |
| Ligne montrée au modèle | le signe, une espace, le numéro sur quatre colonnes, `\| `, le texte ; numéro vide pour une ligne retirée |
| Citation | cherchée dans les lignes de la **nouvelle** version, changées ou non |
| Nouvel essai | un seul, et seulement pour 429, 5xx ou un serveur injoignable |
| Secret | huit caractères au moins, entre guillemets, après `=` ou `:` ; masqué avant l'envoi, signalé si la ligne est ajoutée |
| Ordre | gravité, puis fichier, puis ligne |
| Limite | un défaut bloquant n'est jamais écarté par `maximum` |

# Travail demandé

## Découverte

**45 minutes : revue d'une modification simple.** Sans programme, relisez `d02-pagination`, `d08-centimes` et `s07-tri`. Pour chacune, écrivez votre avis, puis **un test** qui le prouve. Ensuite, écrivez la lecture de `git diff`, et affichez chaque ligne avec son numéro. Vérifiez-la sur une ligne retirée qui commence par `-- `.

## Application

**45 minutes : détecter dix défauts connus.** Ajoutez la demande au modèle, puis les contrôles : forme, scénario, citation. Passez les tests communs. Lancez `mesurer.py` sur quatre cas, puis sur les vingt. Notez la précision et le rappel, avec leur intervalle.

## Approfondissement

**30 minutes : réduire les fausses alertes.** Regardez les remarques fausses sur les modifications saines. Choisissez **un** changement : la consigne, un contrôle, le seuil de gravité, ou la preuve par un test. Prédisez son effet par écrit, puis mesurez. Combien de vrais défauts avez-vous perdus au passage ?

# Critères de réussite

| Critère | Seuil |
|---|---|
| Tests communs | 30 sur 30 |
| Un serveur en panne | verdict `incomplet`, jamais `rien` |
| Un secret ajouté | signalé, et absent de la demande envoyée |
| Mesure | précision et rappel donnés avec leur intervalle |
| Approfondissement | une prédiction écrite **avant** la mesure |

# Commande de test

```bash
SOLUTION=examples/31/solution/python3 python3 -m unittest discover -s examples/31/tests
python3 scripts/tester_exemples.py --chapitre 31 --langage golang
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte : revue d'une modification simple | 45 min |
| Application : détecter dix défauts connus | 45 min |
| Approfondissement : réduire les fausses alertes | 30 min |

# Indices

::: {.indice titre="Mes numéros de ligne se décalent"}
Seules les lignes ajoutées et inchangées font avancer le numéro. Une ligne retirée n'a plus de place dans la nouvelle version. Et `\ No newline at end of file` n'est pas une ligne.
:::

::: {.indice titre="Le modèle cite une ligne qui n'existe pas"}
Coupez les espaces au début et à la fin de la citation, puis cherchez-la **dans** la ligne. S'il cite une ligne retirée, écartez : elle n'est plus là.
:::

::: {.indice titre="Il ne trouve plus rien"}
Regardez `ecartees` avant de changer la consigne. Le défaut y est peut-être, avec la raison `sous le seuil`.
:::
