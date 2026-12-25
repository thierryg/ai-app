# Le problème

## Le modèle de Sofia

- Il prévoit les disques pleins, et il est bon
- Huit mois plus tard, il se tait
- Aucun octet n'a changé. Aucun voyant rouge
- `modele_final_v2_OK.pkl` : fait avec quoi ?

::: notes
**À dire** : Un programme ne s'use pas, un modèle si. C'est le monde qui bouge.

**Question à poser** : Sauriez-vous refaire votre dernier modèle ?

**Durée** : 6 minutes.
:::

## Le cycle

![](diagrams/cycle.dot){width=100%}

::: notes
**À dire** : Faire redessiner de mémoire en fin de séance. Les flèches rouges sont l'essentiel. Chaque étape laisse une trace.

**Durée** : 6 minutes.
:::

## Une question, un horizon, un coût

- « Ce disque dépassera-t-il **90 %** dans les **7 jours** ? »
- Manquer : 240 minutes. Déranger : 15 minutes
- Qui fixe ces nombres ?

::: notes
**À dire** : Pas les data scientists : ceux qui se lèvent la nuit.

**Question à poser** : Et dans votre métier, combien coûte chaque erreur ?

**Durée** : 5 minutes.
:::

## Ne rien faire : 89 % de réponses justes

```text
                    justes  rappel  précision  coût (h)
ne jamais alerter    89.0%    0.00       0.00      4912
alerter à 85 %       92.9%    0.73       0.66      1428
alerter à 75 %       77.7%    0.93       0.32       925
règle de trois       93.7%    0.89       0.65       676
```

- Le score à battre est la dernière ligne

::: notes
**À dire** : 01_probleme.py. Règle 1 de Google : ne craignez pas de lancer sans apprentissage.

**Question à poser** : « Notre modèle est juste à 89 % » : que répondre ?

**Durée** : 8 minutes.
:::

# Données, versions et fuites

## Trois parents

- Le **code** : Git
- Les **réglages** : Git
- Les **données** : leur empreinte dans Git, le fichier ailleurs

::: notes
**À dire** : Un octet change, l'empreinte change. DVC, repris par lakeFS en novembre 2025.

**Durée** : 4 minutes.
:::

## Ne refaire que ce qui a changé

```text
une ligne en double de plus
   nettoyer   exécuté    20a7353b
   entraîner  inchangé
```

- Les données ont changé, le résultat du nettoyage non
- On compare des **contenus**, jamais des dates

::: notes
**À dire** : 03_versionner.py, quarante lignes. Faire prédire avant de montrer.

**Question à poser** : L'entraînement doit-il repartir ?

**Durée** : 6 minutes.
:::

## Mini-lab 1 : versionner

- Une empreinte pour un dossier
- Le départ utilise la date : copiez, regardez

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Trois lignes mentent

```text
tirage au hasard des lignes          0.899
hasard, et la moyenne lissée         0.962
passé puis futur, mais lissée        0.920
passé, un trou, puis futur           0.820
```

- Même algorithme, mêmes disques

::: notes
**À dire** : 02_fuite.py, précision moyenne. Mardi dans l'entraînement, mercredi dans le test : des jumeaux.

**Question à poser** : Laquelle annoncez-vous à votre direction ?

**Durée** : 8 minutes.
:::

## Apprendre avant, juger après

![](diagrams/coupe.dot){width=100%}

::: notes
**À dire** : Le trou a la longueur de la question. Sans lui, l'étiquette de lundi connaît lundi prochain.

**Question à poser** : Pourquoi sept jours ?

**Durée** : 6 minutes.
:::

## La question à poser

> « À 6 h, le jour de la prédiction, est-ce que je connais vraiment ce nombre ? »

- Moyenne centrée, médiane générale, ticket ouvert après

::: notes
**À dire** : fit jamais sur le test. Pipeline de scikit-learn. Magasin de variables : la valeur telle que connue ce jour-là.

**Durée** : 5 minutes.
:::

## Mini-lab 3 : trois fuites

- Quinze lignes de préparation
- Les tests changent le futur, et regardent le passé

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Entraîner et mesurer

## Régler sans tricher

- Vingt essais, le meilleur **sur le test** : de la chance
- On règle en validation, en marchant dans le temps
- Le test s'ouvre **une fois**

::: notes
**À dire** : Validation croisée temporelle. Gradient boosting : des petits arbres qui se corrigent. 37 Ko.

**Durée** : 6 minutes.
:::

## Pourquoi 0,04 ?

- Manquer coûte **16 fois** plus que déranger
- On alerte donc dès 1 chance sur 17 : 0,06
- La validation a choisi 0,04
- 0,5 serait une opinion

::: notes
**À dire** : p × 240 > (1 − p) × 15, donc p > 1/17.

**Question à poser** : Et si déranger coûtait plus cher que manquer ?

**Durée** : 5 minutes.
:::

## Le même F1, deux coûts

```text
seuil  précision  rappel   F1    coût (min)
 0.85       1.00    0.50  0.67       480
 0.50       0.60    0.75  0.67       270
 0.25       0.57    1.00  0.73        45
```

- AUC : 20 paires bien rangées sur 24

::: notes
**À dire** : 04_mesures.py. Refaire l'AUC au tableau : dix disques, 24 paires.

**Durée** : 7 minutes.
:::

## Faut-il jeter ce modèle ?

```text
modele  rappel 0.979  F1 0.698  coût 21435
regle   rappel 0.892  F1 0.755  coût 40590
```

- F1 **plus bas**, coût **deux fois moindre**

::: notes
**À dire** : Laisser débattre. Une mesure choisie par habitude aurait éliminé le bon modèle.

**Question à poser** : Que dit votre barrière de qualité ?

**Durée** : 6 minutes.
:::

## Mini-lab 2 : comparer deux essais

- « 305 contre 298 » : est-ce mieux ?
- Même examen ? Combien de tirages ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Le monde bouge

## Deux mondes changent au jour 300

![](images/courbes.png){width=100%}

::: notes
**À dire** : Orange : une équipe vide les disques à 78 %. Bleu : la purge des journaux a disparu. Masquer la moitié droite, demander qui est en danger.

**Question à poser** : Lequel est grave ?

**Durée** : 8 minutes.
:::

## Deux dérives

- **Des données** : d'autres questions
- **Du concept** : mêmes questions, autres réponses
- La première se voit sans les résultats. La seconde, **non**

::: notes
**À dire** : Un disque de journaux à 80 % : hier il allait être purgé, aujourd'hui il va déborder.

**Durée** : 5 minutes.
:::

## Mesurer un déplacement

```text
décalage    n       PSI    p-valeur
  1 pt    50000    0.006     3.6e-22
 10 pts     500    0.588     9.7e-23
 10 pts      30    1.469     4.4e-04
```

- 20 variables, 30 jours calmes : **27 alertes**

::: notes
**À dire** : 05_derive.py. Une p-valeur dit « réel », jamais « grave ». 0,25 est une habitude, pas une loi.

**Question à poser** : Qui lira la 28e alerte ?

**Durée** : 7 minutes.
:::

## Le même modèle, un autre calcul

```text
               alertes  perdues  en trop
fraction             0      570        0
octets             585        1       16
six_heures         550       44       24
role_absent       1155        0      585
```

- 570 alertes attendues. **Aucune erreur** affichée

::: notes
**À dire** : 06_decalage.py. Deux remèdes : un seul calcul, un contrat qui refuse.

**Question à poser** : Lequel trouveriez-vous le plus vite ?

**Durée** : 7 minutes.
:::

# Architecture et workflow

## Un modèle est un programme

- `pickle` **exécute** ce qu'il contient
- `skops` a refusé notre propre arbre
- « Allez au nœud 900 000 » : lecture hors mémoire
- Chez nous : JSON, vérifié au démarrage

::: notes
**À dire** : Un renvoi va toujours plus loin : ni débordement, ni boucle sans fin.

**Durée** : 5 minutes.
:::

## Promouvoir le modèle, ou le code

![](diagrams/environnements.dot){width=100%}

::: notes
**À dire** : Le code, si seule la production peut lire les vraies données. Les stages de MLflow sont dépréciés : alias.

**Durée** : 6 minutes.
:::

## Le pipeline

![](diagrams/pipeline.dot){height=66%}

::: notes
**À dire** : Commenter chaque nœud. La machine prépare, une personne décide.

**Durée** : 8 minutes.
:::

## Évaluer ce que l'on livre

- Le fichier **livré**, par le programme du **service**
- Rappel, précision, coût, export fidèle
- Et le rappel **de chaque rôle**
- Un piège : scikit-learn compare sur 32 bits

::: notes
**À dire** : 33,3 devient 33,29999923. Le bon calcul est celui de l'entraînement.

**Durée** : 5 minutes.
:::

## Le registre

![](images/registre.png){height=66%}

::: notes
**À dire** : Quelle version, née de quoi, servie où, décidée par qui. Refus si un fichier n'est pas dans Git.

**Durée** : 5 minutes.
:::

## Refait à l'identique ?

- Un clone, **sans données**, puis `dvc repro`
- Même modèle : `39b76ee18f`
- Mais le fichier `skops` diffère : il contient l'heure
- Que promettez-vous : le modèle, ou le fichier ?

::: notes
**À dire** : Autre processeur : non essayé, les derniers chiffres peuvent bouger.

**Durée** : 4 minutes.
:::

## Trois preuves, trois délais

![](diagrams/retard.puml){height=68%}

::: notes
**À dire** : Plus la preuve est bonne, plus elle arrive tard.

**Durée** : 4 minutes.
:::

## Quatre mondes, quatre gestes

| Monde | Signal | Décision |
|---|---|---|
| normal | aucun | rien |
| fractions | 2 800 refus | réparer la mesure |
| disques vidés | PSI 1,97 | enquêter |
| purge disparue | journaux **0,01** | réentraîner |

::: notes
**À dire** : PSI de la dernière ligne : 0,09. Rappel moyen : 0,67.

**Question à poser** : Pourquoi ne pas réentraîner dans tous les cas ?

**Durée** : 7 minutes.
:::

## Choisir le geste

![](diagrams/decision.dot){width=100%}

::: notes
**À dire** : Réentraîner sur des mesures fausses fige l'erreur.

**Durée** : 4 minutes.
:::

## Voir n'est pas pouvoir réparer

```text
jour 307   rappel 0.97   journaux 0.00
jour 312   réentraîné : refusé, journaux 0.00
jour 335   réentraîné : accepté, journaux 1.00
```

- Au jour 312, aucun exemple du nouveau monde
- En attendant : la **règle de trois**

::: notes
**À dire** : Gardez un repli qui n'a rien appris. Coût 32 175 pour l'ancien champion, 3 915 pour le nouveau.

**Question à poser** : Que faites-vous pendant ces trois semaines ?

**Durée** : 7 minutes.
:::

## Le modèle qui s'abîme en étant utile

- Alerte, disque vidé, pas de saturation
- Le prochain entraînement dit : « fausse alerte »
- Notez les **interventions**

::: notes
**À dire** : Boucle de retour. Nos données simulées l'ignorent.

**Durée** : 4 minutes.
:::

# Technologies

## Ce que voit Evidently

![](images/evidently.png){height=66%}

::: notes
**À dire** : Normal : 2 colonnes sur 6. Purge disparue : 2 sur 6 aussi. L'outil regarde les entrées, rien d'autre. Avec pandas 3, il s'installe et ne s'importe pas.

**Durée** : 5 minutes.
:::

# Incident et étude de cas

## Tout juste, puis un sur deux

```text
validation   précision moyenne 1.00   rappel 1.00
production   précision moyenne 0.48   rappel 0.41
```

- « Jamais nous n'avons eu un aussi bon modèle »

::: notes
**À dire** : 30 minutes, examples/26/incident. Hypothèse écrite avant d'ouvrir le code.

**Question à poser** : Le modèle a-t-il vieilli ?

**Durée** : 3 minutes.
:::

## La variable fautive

```text
             servie  recalculée   différentes
utilise       62.98       62.98            0%
pic_15j       62.98      100.00           84%
```

- Un pic **centré** : il connaît la semaine suivante
- Réparé : 0,78 en validation, **0,83** en production

::: notes
**À dire** : À montrer après la recherche. L'ancienne note mesurait une tricherie. Notez les variables servies dès le premier jour.

**Durée** : 6 minutes.
:::

## 24 hôpitaux, printemps 2020

| Par jour | Avant | Après |
|---|---|---|
| patients | 10 159 | 6 634 |
| alertes de sepsis | 953 | 1 363 |
| part alertée | 9 % | 21 % |

- Le modèle n'avait **pas changé**

::: notes
**À dire** : Wong et al., JAMA Network Open, 2021. Les auteurs n'ont pas mesuré si les alertes étaient justes : le dire.

**Question à poser** : Quelle dérive est prouvée ?

**Durée** : 7 minutes.
:::

## L'interrupteur

- Des infirmières ont signalé trop d'alertes
- Une université a **suspendu** les alertes
- Où est votre interrupteur ? Qui peut appuyer ?

::: notes
**À dire** : Réentraîner était impossible : trois semaines, une maladie inconnue, aucune étiquette sûre.

**Durée** : 4 minutes.
:::

# Conclusion

## À retenir

- Une question, un horizon, un coût, une règle simple
- Code, données, réglages : trois parents
- Le futur se glisse partout
- Une moyenne cache un oublié
- La machine prépare, une personne décide

::: notes
**À dire** : 

**Durée** : 3 minutes.
:::

## L'atelier

- Cinq heures : du fichier de mesures au service
- Votre binôme change le monde. À vous de dire lequel
- Si le modèle ne bat pas la règle, **gardez la règle**

::: notes
**À dire** : Six langages pour le service, 27 tests communs.

**Durée** : 2 minutes.
:::
