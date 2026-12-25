# Contexte

L'astreinte est réveillée la nuit par des disques pleins. L'équipe a 293 jours de mesures sur 200 disques, et une demande : « Préviens-nous une semaine avant, et ne nous réveille pas pour rien. » Un premier modèle existe dans un carnet. Personne ne sait le refaire.

# Objectifs

- Construire un pipeline que l'on peut refaire depuis un commit.
- Régler et juger sans tricher avec le temps.
- Faire passer un modèle de développement en production, avec un nom et un retour.
- Servir le modèle derrière un contrat.
- Reconnaître quatre changements du monde, et choisir le bon geste pour chacun.

# Prérequis

- Les mini-labs du chapitre 26.
- Docker, et l'image `mlops` : `make images`, ou `docker build -t cursus-ia/mlops:1 docker/mlops`. Comptez 1,4 Go.
- Aucun compte en ligne, aucune carte graphique.

# Architecture de départ

```bash
A=examples/26/workflows/pipeline/atelier.sh
$A demarrer && $A ouvrir      # un espace vide, avec le pipeline du cours
$A interface                  # MLflow sur http://127.0.0.1:8160
```

- `parc.py` : le parc simulé et ses quatre mondes. **Ne lisez pas sa docstring avant l'étape « dérive ».**
- `params.yaml` : les réglages. `dvc.yaml` : les étapes.
- `prevoir.py` : le service en Python. Vous écrirez le vôtre.

Pour l'atelier, supprimez `preparer.py`, `entrainer.py` et `evaluer.py`, et écrivez les vôtres. Gardez-les de côté pour comparer.

# Contrat d'entrée et de sortie

| Élément | Attendu |
|-----|------------|
| `dvc repro` | reconstruit tout, puis ne refait rien au second lancement |
| `sorties/modele.json` | le format décrit dans la « Référence technique » du cours |
| `sorties/mesures.json` | mesures globales, par rôle, comparées à la règle de trois, et un verdict |
| Registre | `dev_`, `preprod_` et `prod_saturation` ; alias `candidat`, `champion`, `precedent` |
| Le service `prevoir` | une réponse par ligne, puis un bilan ; code 2 si le modèle est refusé |
| Compte rendu | pour chaque monde : le signal, la décision, la raison |

# Travail demandé

## Découverte

**45 minutes : les données et la règle de trois.**

1. Regardez dix disques, un par rôle au moins. Dessinez leur niveau. Que fait un disque de journaux ?
2. Écrivez la question en une phrase, avec un seuil et un horizon. Fixez le coût de chaque erreur, à deux, et défendez-le.
3. Mesurez « ne jamais alerter », puis la règle de trois. Quel est le score à battre ?

## Application

**45 minutes : le pipeline versionné.** Écrivez `preparer.py`. Où coupez-vous ? Quelle longueur pour le trou ? Lancez `dvc repro` deux fois. Changez un commentaire dans `preparer.py` : que refait DVC, et pourquoi ? Validez dans Git.

**45 minutes : réglage et validation temporelle.** Écrivez `entrainer.py` et `evaluer.py`. Quatre essais au moins, notés dans MLflow. Choisissez le seuil par le coût, **sans ouvrir le test**. Ouvrez-le une fois. Le modèle bat-il la règle ? Sur chaque rôle ?

**45 minutes : registre, alias et promotion.** Essayez d'enregistrer avec un fichier hors de Git. Essayez d'aller en production sans passer par la préproduction, puis sans nom. Mettez en production, puis lancez `registre.py etat`. Depuis cette seule ligne, retrouvez les données exactes.

**45 minutes : le service et son contrat.** Dans le langage de votre choix, écrivez `prevoir`. Commencez par le calcul, contrôlé par `test_comme_scikit_learn`. Puis les refus. Puis le bilan.

**45 minutes : la dérive.** Demandez à votre binôme de choisir un monde sans vous le dire. Lancez `surveiller.py`. Dites ce qui a changé, et le geste à faire. Échangez les rôles. Ouvrez ensuite le rapport d'Evidently : aurait-il suffi ?

## Approfondissement

**30 minutes : réentraîner sous contrôle.** Dans le monde `sans_purge`, lancez `reentrainer.py` au jour 335, puis promouvez, puis revenez en arrière. Repartez de zéro au jour 312 : la surveillance voit-elle déjà la panne ? Le réentraînement la répare-t-il ? Expliquez. Écrivez votre politique de réentraînement en sept lignes.

**Travail personnel, 3 heures** : terminez le service, dans un second langage. Même modèle, mêmes réponses à 10^−12^ près.

# Critères de réussite

- [ ] Un collègue refait votre modèle depuis un clone de Git, et obtient la même version.
- [ ] Le jeu de test n'a servi qu'une fois. Vous pouvez dire quand.
- [ ] Votre modèle coûte moins que la règle de trois. Sinon, vous proposez de garder la règle.
- [ ] Rien n'arrive en production sans un nom.
- [ ] Les 27 tests communs passent.
- [ ] Vous savez dire pourquoi le PSI reste calme quand la purge disparaît.

# Commande de test

```bash
SOLUTION=examples/26/solution/python3 python3 -m unittest discover -s examples/26/tests
python3 scripts/tester_exemples.py --chapitre 26 --langage rust
python3 scripts/tester_exemples.py --chapitre 26          # tout, dont le cycle entier : environ trois minutes
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte | 45 min |
| Pipeline | 45 min |
| Réglage | 45 min |
| Registre | 45 min |
| Service | 45 min |
| Dérive | 45 min |
| Réentraînement | 30 min |

# Indices

::: {.indice titre="La coupe"}
L'étiquette du jour J regarde jusqu'au jour J+7. Le dernier jour d'entraînement doit donc précéder le premier jour de test de plus de sept jours.
:::

::: {.indice titre="Mon service donne presque le bon résultat"}
« Presque » veut dire « à côté d'un seuil ». Arrondissez les variables sur 32 bits avant de les comparer. Et vérifiez : à gauche si inférieur **ou égal**.
:::

::: {.indice titre="La moyenne des écritures"}
Huit jours font sept écarts. Ce qui a été écrit le premier jour est déjà compris dans la première mesure.
:::

::: {.indice titre="DVC refait tout"}
`dvc status` dit pourquoi. DVC compare des contenus : un commentaire change le contenu.
:::
