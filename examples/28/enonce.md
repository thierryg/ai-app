# Contexte

L'assistant documentaire de l'Atelier Numérique répond au personnel. On change son prompt directement en production. La semaine dernière, un ton « plus aimable » a fait disparaître toutes les sources. Personne n'a retrouvé l'ancien texte. On vous confie la suite.

# Objectifs

- Donner un nom à l'ensemble, et pas seulement au prompt.
- Refuser une version moins bonne, avant les gens.
- Livrer à une petite part des gens, et revenir seul si elle échoue.
- Trouver la pièce coupable, ou prouver que ce n'est pas nous.

# Prérequis

- Les mini-labs du chapitre 28.
- Python 3, sans bibliothèque. Pour un autre langage : `make images`.
- Aucun modèle, aucune clé : `fournisseur.py` joue le fournisseur. Un vrai modèle est possible, avec `examples/05/workflows/moteur/moteur.sh`.

# Architecture de départ

```bash
cd examples/28/workflows/cycle
export ESPACE=/tmp/espace-28 LLM_BASE_URL=http://127.0.0.1:8164/v1
mkdir -p $ESPACE && (PORT=8164 python3 fournisseur.py &)
```

| Élément | Contenu |
|---|------|
| `application/` | les six pièces de l'assistant |
| `sceller.py`, `evaluer.py`, `barriere.py` | avant la livraison |
| `piloter.py`, `tableau.py`, `sentinelle.py` | pendant et après |
| `accuser.py`, `moissonner.py` | comprendre, améliorer |
| le relais | **à vous de l'écrire**. En attendant, les outils utilisent `solution/python3` |

# Contrat d'entrée et de sortie

Le relais lit une ligne JSON, écrit une ligne JSON. Les ordres, les réglages et les gardes sont dans la « Référence technique » du cours. Points à respecter à la lettre :

| Point | Attendu |
|-----|------------|
| Version | l'empreinte est recalculée au démarrage. Fichier modifié, version absente : code 2 |
| Personne | FNV-1a 32 bits du nom, modulo 100, inférieur à `part` : canari |
| Recherche | mots d'au moins quatre octets, minuscules ASCII ; à égalité, l'ordre de l'index |
| Message | `Passages :`, une ligne `[id] texte` par passage, une ligne vide, `Question : …` |
| Journal | une ligne par question, avec la vraie réponse, même retenue |
| Retour arrière | dès `MINIMUM` questions, si le taux d'échec dépasse celui de la version stable de plus de `MARGE` |

# Travail demandé

## Découverte

**45 minutes : cartographier l'application et ses versions.** Pour chaque pièce de `application/`, écrivez qui peut la changer, comment, et ce que l'on verrait. Scellez. Changez une virgule du prompt, scellez à nouveau. Puis cherchez ce que notre version **ne contient pas**, et qui pourrait pourtant changer une réponse.

## Application

**45 minutes : la barrière d'évaluation.** Écrivez trois variantes : un prompt plus aimable, deux passages au lieu de quatre, huit au lieu de quatre. Avant de lancer, pariez sur chacune. Évaluez. Lisez les réponses perdues, pas seulement la note. Le choix des trois cas critiques est-il le bon ?

**45 minutes : les gardes.** Écrivez le relais jusqu'aux gardes d'entrée et de sortie. Trouvez une question honnête que votre garde refuse, et une attaque qu'elle laisse passer.

**45 minutes : le canari.** Ajoutez la répartition et le retour arrière automatique. Contournez la barrière avec la version aimable : combien de personnes l'ont vue ?

**45 minutes : la supervision.** Lancez `tableau.py`. Quelle colonne aurait sonné la première ? Mémorisez la sentinelle. Fixez trois seuils, et écrivez pourquoi ceux-là.

**45 minutes : la dégradation provoquée.** Par deux. L'un abîme quelque chose en secret : une pièce, l'index, ou l'humeur du fournisseur. L'autre a vingt minutes pour nommer le levier, **avec une preuve**, puis revenir en arrière. Échangez les rôles.

## Approfondissement

**30 minutes : la boucle d'amélioration.** Notez cinq réponses. Passez-les à la moissonneuse. Complétez les attendus, ajoutez-les au jeu, scellez. Quelle note a maintenant l'ancienne version ? Pourquoi fallait-il la repasser ?

**Travail personnel, 3 heures** : portez le relais dans un second langage. Puis refaites la barrière avec un vrai modèle : combien de cas changent d'avis d'un lancement à l'autre ?

# Critères de réussite

- [ ] Un changement a été évalué, livré, puis annulé.
- [ ] Une réponse d'hier se refait, avec « même demande ».
- [ ] Vous avez prouvé qu'un changement venait du fournisseur.
- [ ] Les 27 tests communs passent.
- [ ] Vous savez dire ce que votre version ne contient pas.

# Commande de test

```bash
SOLUTION=$PWD/examples/28/solution/python3 python3 -m unittest discover -s examples/28/tests
python3 scripts/tester_exemples.py --chapitre 28 --langage rust
python3 examples/28/workflows/cycle/test_cycle.py
```

# Durée par étape

| Étape | Durée |
|---|---|
| Cartographie | 45 min |
| Barrière | 45 min |
| Gardes | 45 min |
| Canari | 45 min |
| Supervision | 45 min |
| Dégradation | 45 min |
| Amélioration | 30 min |

# Indices

::: {.indice titre="Mon empreinte n'est jamais la bonne"}
Calculez l'empreinte de chaque **texte**, tel quel. N'analysez pas le JSON pour le réécrire. Et n'oubliez pas les fins de ligne : nom, `\n`, empreinte, `\n`.
:::

::: {.indice titre="Mon canari est retiré à tort"}
Comptez-vous les questions refusées à l'entrée ? Elles ne disent rien de la version. Et comparez-vous à la version stable **depuis le début du canari** ?
:::

::: {.indice titre="Le rejeu dit « demande différente »"}
Affichez les deux demandes. Cherchez la date, l'ordre des passages, puis les espaces en fin de ligne.
:::

::: {.indice titre="Quatre octets, ou quatre lettres ?"}
« été » fait trois lettres et cinq octets. Le contrat parle d'octets, pour que tous les langages soient d'accord.
:::
