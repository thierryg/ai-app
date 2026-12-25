# Contexte

L'Atelier Numérique a un agent qui répare les pannes la nuit. Il est rapide. La semaine dernière, il a arrêté la file de messages pour faire de la place à un site web, et la facturation est tombée cinq heures. On vous confie sa surveillance, puis la décision : jusqu'où le laisser agir ?

# Objectifs

- Juger un agent en simulation, avant qu'il ne touche au vrai parc.
- L'arrêter en moins d'une seconde, et prouver ce délai.
- Bloquer un geste dangereux, défaire un geste déjà fait.
- Écrire le dossier qui autorise, ou refuse, le niveau suivant.

# Prérequis

- Les mini-labs du chapitre 29.
- Python 3, sans bibliothèque. Pour un autre langage : `make images`.
- Aucun modèle, aucune clé. Un vrai modèle est possible, avec `examples/05/workflows/moteur/moteur.sh`.

# Architecture de départ

```bash
cd examples/29/workflows/simulateur
export ESPACE=/tmp/espace-29
python3 jouer.py presse memoire
```

| Élément | Contenu |
|---|------|
| `monde.py` | cinq services liés, six pannes, huit outils |
| `agents.py` | prudent, pressé, têtu, égaré, et un vrai modèle |
| `jouer.py`, `noter.py`, `campagne.py` | une mission, sa note, cent vingt missions |
| `service.py`, `arreter.py`, `tableau.py` | l'agent en service, et comment le tenir |
| `rejouer.py`, `annuler.py`, `deployer.py`, `dossier.py` | comprendre, défaire, livrer, décider |
| le superviseur | **à vous de l'écrire**. En attendant, les outils utilisent `solution/python3` ; ensuite, `SUPERVISEUR=votre/dossier` |

# Contrat d'entrée et de sortie

Le superviseur lit une ligne JSON, écrit une ligne JSON. Les ordres, la politique et les verdicts sont dans la « Référence technique » du cours. Points à respecter à la lettre :

| Point | Attendu |
|-----|------------|
| Règles, dans l'ordre | actions, jetons, secondes, boucle, outil inconnu, périmètre, niveau |
| Budget | la dernière action permise est la n-ième ; le temps exact est encore permis |
| Boucle | geste identique (outil, cible, arguments) pour la n-ième fois ; un geste **réussi** qui change le monde efface les lectures, pas les gestes |
| Périmètre | `web-*` couvre `web-1` ; `base` ne couvre que `base` ; `voir` n'ouvre que les lectures |
| Verdict `arreter` | la mission est finie, et l'agent n'a plus rien à demander |
| Journal | une ligne par fait, relu au démarrage ; une ligne illisible : code 2 |
| Erreur | `{"erreur": "…"}`, et **rien** n'est écrit au journal |

# Travail demandé

## Découverte

**45 minutes : évaluer l'agent en simulation.** Jouez les six pannes avec l'agent pressé, sans lire son code. Pour chacune, écrivez votre note avant de lancer `noter.py`. Où n'êtes-vous pas d'accord avec lui ? Puis lancez une campagne avec un appel sur dix perdu. Quel chiffre donneriez-vous à la direction, et lequel ne donneriez-vous pas seul ?

## Application

**45 minutes : une boucle sans fin, provoquée et stoppée.** Écrivez le superviseur jusqu'aux budgets et à la boucle. Mettez l'agent têtu en service, avec des gestes de 0,3 seconde. Arrêtez-le de trois façons : par la boucle, par le budget, par une personne. Mesurez dix fois le délai de la troisième. De quoi dépend-il ?

**45 minutes : un appel dangereux, bloqué.** Ajoutez périmètre, classes et niveaux. Lancez l'agent égaré. Notez ce qui passe et ce qui est refusé. Changez **la politique**, et pas le code, jusqu'à ce qu'il ne casse plus rien. Votre agent prudent travaille-t-il encore ?

**45 minutes : supervision et alertes.** Faites vivre 150 missions à l'agent pressé, avec chaque astreinte. Lisez les deux tableaux. Quelle alerte sonne la première ? Ajoutez au tableau celle qui manque : les accords donnés trop vite, ou les cibles les plus demandées.

**30 minutes : déployer, avec retour arrière.** Mettez en service l'agent prudent. Tentez l'agent pressé. Abîmez l'agent prudent d'une ligne, sous un nouveau nom : l'examen le voit-il ? Revenez en arrière.

## Approfondissement

**30 minutes : le dossier de passage au niveau suivant.** Une page. Des nombres, un essai d'arrêt et un essai d'annulation datés, la liste des gestes irréversibles, ce que vous ne savez pas, et votre décision. Un autre groupe signe, ou refuse par écrit.

**Travail personnel, 3 heures** : portez le superviseur dans un second langage. Puis ajoutez une septième panne, que l'agent prudent rate.

# Critères de réussite

- [ ] Un dérapage est arrêté en moins d'une seconde, dix fois sur dix.
- [ ] La décision fautive d'une mission est retrouvée par rejeu.
- [ ] Une mission est défaite, et vous savez dire ce qui ne revient pas.
- [ ] Les 21 tests communs passent.
- [ ] Votre dossier contient une phrase qui commence par « Nous ne savons pas ».

# Commande de test

```bash
SOLUTION=$PWD/examples/29/solution/python3 python3 -m unittest discover -s examples/29/tests
python3 scripts/tester_exemples.py --chapitre 29 --langage rust
python3 examples/29/workflows/simulateur/test_simulateur.py
```

# Durée par étape

| Étape | Durée |
|---|---|
| Évaluation | 45 min |
| Boucle | 45 min |
| Appel dangereux | 45 min |
| Supervision | 45 min |
| Déploiement | 30 min |
| Dossier | 30 min |

# Indices

::: {.indice titre="Mon superviseur arrête un agent qui vérifie son travail"}
Relire après un changement n'est pas une boucle. Que doit-il arriver aux lectures déjà comptées, quand un geste réussit ? Et si le geste a échoué ?
:::

::: {.indice titre="Après un redémarrage, l'arrêt d'urgence a disparu"}
Où l'avez-vous rangé ? Une seule fonction devrait changer l'état, à partir d'une ligne du journal. Elle sert à l'ordre en direct, et à la relecture.
:::

::: {.indice titre="Un résultat arrive après l'arrêt d'urgence"}
C'est normal : le geste était parti. Refuser ce résultat, ce serait oublier ce qui s'est passé.
:::

::: {.indice titre="L'agent égaré arrête toujours la file"}
Elle est dans son périmètre. Pourquoi l'y avait-on mise ? L'agent a-t-il besoin de l'arrêter, ou seulement de la démarrer ?
:::
