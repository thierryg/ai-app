# Le problème

## 3 h 20, le téléphone

```text
boutique latence, boutique erreurs,
facturation latence, api latence,
base latence, base connexions…
```

- **192 alertes**, six services sur onze
- Inès coupe le son
- Il n'y a qu'**une** panne

::: notes
**À dire** : À 3 h 06, quelqu'un a réduit la limite de connexions de la base.

**Question à poser** : Que feriez-vous à sa place ?

**Durée** : 5 minutes.
:::

## Avec l'IA, pas de l'IA

- MLOps, LLMOps, AgentOps : exploiter **de l'IA**
- AIOps : exploiter **avec** l'IA
- Détecter, regrouper, expliquer, proposer
- Et laisser quoi à Inès ?

::: notes
**À dire** : La question du chapitre. Tout est simulé : le parc et le veilleur viennent de la même main.

**Durée** : 4 minutes.
:::

# Détecter

## Un seuil fixe : commencer par là

| Seuil | Fausse alerte | Panne à 3 h | Panne à 11 h |
|---|---|---|---|
| 120 | 12 h par jour | vue | vue |
| 150 | 9 h par jour | **manquée** | vue |
| 230 | aucune | **manquée** | vue |

::: notes
**À dire** : 01_seuil.py. Disque plein, service muet : un seuil fixe suffit.

**Question à poser** : Quel nombre choisissez-vous ?

**Durée** : 6 minutes.
:::

## « Normal » est une habitude

![](images/habitude.png){width=100%}

::: notes
**À dire** : La panne de 3 h 10 reste sous 200, mais sort de la bande grise. 168 heures dans la semaine, une habitude pour chacune.

**Question à poser** : Pourquoi la bande est-elle plus large à 9 h ?

**Durée** : 7 minutes.
:::

## Mini-lab 1 : poser un seuil

- Précision : quand il sonne, a-t-il raison ?
- Rappel : quand il y a une panne, sonne-t-il ?

::: notes
**À dire** : 30 minutes. Parfois, aucun seuil ne convient.

**Durée** : 2 minutes.
:::

## Quatre lundis, dont un jour de panne

```text
100, 104, 98, 480
moyenne 196, écart-type 164
médiane 102, écart habituel 4,4
```

- Mesure 300 : banale pour la moyenne (**0,6**)
- Énorme pour la médiane (**44,5**)

::: notes
**À dire** : 02_mediane.py. La moyenne a appris la panne. MAD : médiane des écarts à la médiane, fois 1,4826.

**Durée** : 6 minutes.
:::

## Mini-lab 2 : une anomalie saisonnière

- 500 le dimanche à 3 h : la sauvegarde
- 500 le lundi à 11 h : une panne

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## « Juste à 99 % »

```text
7 200 relevés par jour, 7 anormaux

72 fausses alertes
 9 % des alertes disent vrai
```

- Plus la panne est rare, plus l'alerte est fausse

::: notes
**À dire** : 03_rares.py. Le détecteur n'a pas menti.

**Question à poser** : Liriez-vous encore ses messages dans un mois ?

**Durée** : 6 minutes.
:::

## Le silence se paie en minutes

| De suite | Fausses alertes par mois | Panne vue après |
|---|---|---|
| 1 | 2 175 | 0 à 5 min |
| 2 | 25 | 5 à 10 min |
| 3 | 0 | 10 à 15 min |

::: notes
**À dire** : 04_suite.py, 25 mesures. Nous avons choisi trois.

**Durée** : 4 minutes.
:::

# Regrouper, accuser

## La carte, pas l'horloge

![](diagrams/carte.dot){height=66%}

::: notes
**À dire** : 05_regrouper.py. Par le temps, l'entrepôt disparaîtrait dans le bruit de la base. Tirer la carte des traces, pas d'un schéma ancien.

**Question à poser** : Qui met votre carte à jour ?

**Durée** : 7 minutes.
:::

## Le premier qui crie

```text
premier à crier :
base 34 %, api 33 %, boutique 32 %
```

- Un tirage au sort
- Quel service **expliquerait** tous les autres ?

::: notes
**À dire** : 06_premier.py. Chacun est relevé toutes les cinq minutes, à son rythme.

**Durée** : 5 minutes.
:::

## Pour, contre, écartée

```text
base, 170 points
  + explique 6 services sur 6
  + en alerte : connexions, latence
  + changement 840 s avant
écartée : stockage, 100 points
  + explique 6 services sur 6
  - aucune alerte sur ce service
```

::: notes
**À dire** : Les points classent, ils ne prouvent rien. Un score nu ne se conteste pas.

**Question à poser** : Que répondriez-vous à ce programme ?

**Durée** : 7 minutes.
:::

## Un changement après la panne

- Ne l'a pas causée
- Évident à midi, moins à 3 h 30
- Branchez vos livraisons **et** vos réglages

::: notes
**À dire** : La troisième source, la plus souvent oubliée.

**Durée** : 3 minutes.
:::

# Proposer

## Une phrase du wiki devient un programme

- S'applique-t-elle **encore** ?
- Qui accepte ?
- **Un** geste, une fois
- La **mesure** dit-elle que cela a marché ?
- Sinon, qui appeler ?

::: notes
**À dire** : Pas de runbook ? Le programme ne propose rien, et dit pourquoi.

**Durée** : 6 minutes.
:::

## Mini-lab 3 : un runbook exécutable

- Une ligne dans le wiki
- Vingt lignes de programme. Pourquoi ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Notre propre piège

- Le runbook demandait : « plus de 200 connexions ? »
- À 3 h, la base en panne en compte 160
- Réponse : « inutile », et rien de réparé
- Bonne question : est-ce **encore anormal** ?

::: notes
**À dire** : Histoire vraie, pendant la préparation. Un seuil fixe s'était caché dans le remède.

**Durée** : 5 minutes.
:::

# Le workflow

## Neuf étapes

![](diagrams/cycle.dot){width=100%}

::: notes
**À dire** : Un dossier : workflows/nuit.

**Durée** : 5 minutes.
:::

## La nuit, pas à pas

![](diagrams/nuit.puml){height=70%}

::: notes
**À dire** : Vue en 10 minutes, comprise en 15, rétablie en 30. Refusée : 100 minutes.

**Durée** : 6 minutes.
:::

## Il change d'avis

```text
03 h 25  aucun runbook pour cache. On appelle.
03 h 30  cause probable : cache, 170 points
03 h 30  proposé : RB-05 cache froid
```

- Un diagnostic précoce est **provisoire**

::: notes
**À dire** : nuit.py cache. Une preuve est arrivée entre les deux.

**Durée** : 4 minutes.
:::

## Un modèle pour expliquer

| | Bonne cause |
|---|---|
| Nos points | 20 sur 24 |
| Le modèle, avec nos points | 20 sur 24 |
| Quand ils sont d'accord | **16 sur 16** |

- Le désaccord est une information
- « Une baisse drastique des connexions » : inventée

::: notes
**À dire** : expliquer.py, 4 milliards de poids. Il choisit dans une liste et cite des numéros. Les connexions avaient en fait augmenté : on vérifie les numéros, pas le sens de la phrase.

**Durée** : 6 minutes.
:::

## 96 semaines simulées

| Méthode | Bonne cause en tête |
|---|---|
| le premier qui crie | 14 % |
| la carte seule | 75 % |
| la carte et les changements | **84 %** |

- Aucun mauvais geste

::: notes
**À dire** : evaluer.py. Un service muet n'est jamais accusé en premier. Un changement innocent trompe parfois.

**Question à poser** : Feriez-vous aussi bien sur un vrai parc ?

**Durée** : 7 minutes.
:::

## Une anomalie n'est pas une panne

| Semaine sans panne | Seuils fixes | Incidents ouverts |
|---|---|---|
| calme | 280 alertes | 0 |
| jour férié | 271 | **6** |
| promotion | 988 | **9** |

::: notes
**À dire** : Il lui manque le calendrier, que tout le monde connaît sauf lui.

**Durée** : 5 minutes.
:::

# Cinq cycles, un incident

## La même panne, cinq questions

| Cycle | Sa question |
|---|---|
| DevOps | qui a livré ce réglage ? |
| MLOps | la prévision l'a-t-elle vu ? |
| LLMOps | l'explication est-elle fidèle ? |
| AgentOps | le geste était-il permis ? |
| AIOps | pouvait-on le voir plus tôt ? |

::: notes
**À dire** : Matrice complète dans le cours, neuf lignes. Laisser la salle en remplir deux.

**Question à poser** : Lequel l'aurait empêchée ?

**Durée** : 8 minutes.
:::

## Quels cycles pour ce projet ?

![](diagrams/cycles.dot){width=100%}

::: notes
**À dire** : Les quatre premiers s'empilent, le cinquième sert les autres. Un site vitrine : DevOps, et c'est tout.

**Durée** : 6 minutes.
:::

## La boucle du fil rouge

![](diagrams/boucle.dot){width=100%}

::: notes
**À dire** : Le modèle prévoit, la veille propose une purge de la base, le superviseur refuse : hors de son périmètre. Chacun a fait son travail.

**Durée** : 5 minutes.
:::

# Incident et étude de cas

## Dimanche 25 octobre, 4 h

- Sept services, 84 alertes
- Une heure plus tard, tout va bien
- « Une panne éclair »

::: notes
**À dire** : 30 minutes, examples/30/incident. Les pannes n'ont pas de montre.

**Question à poser** : Que s'est-il passé une heure plus tôt ?

**Durée** : 3 minutes.
:::

## Une heure de Paris, deux heures UTC

![](diagrams/incident.dot){width=100%}

::: notes
**À dire** : À montrer après la recherche. Première correction : l'alerte change seulement d'heure, car l'habitude attendait aussi 2 h.

**Question à poser** : Qui d'autre connaissait l'ancienne heure ?

**Durée** : 7 minutes.
:::

## Meta, juin 2024

![](diagrams/meta.dot){width=100%}

::: notes
**À dire** : 42 % : la vraie cause est parmi les cinq propositions, sur des enquêtes rejouées, avec les informations du début.

**Durée** : 5 minutes.
:::

## Trois nombres, trois questions

- Meta : **42 %**, parmi cinq propositions
- RCACopilot : **0,766**, une catégorie
- OpenRCA : **11,34 %**, la cause exacte
- De quoi, parmi combien, avec quoi ?

::: notes
**À dire** : Ils ne se comparent pas. Nos 84 % viennent d'un parc que nous avons construit.

**Question à poser** : Que répondre à un vendeur qui annonce 80 % ?

**Durée** : 7 minutes.
:::

# Conclusion

## À retenir

- Seuil fixe d'abord, habitude ensuite
- La carte, pas l'horloge
- Des preuves, pas un score
- Vérifier avant, agir une fois, vérifier après
- Une anomalie n'est pas une panne

::: notes
**À dire** : La boucle est fermée. Chapitre 33 : l'ensemble est à vous.

**Durée** : 4 minutes.
:::

## L'atelier

- Trois heures : explorer, détecter, expliquer, comparer
- Une semaine calme : **zéro** alerte
- Dire ce que votre veilleur n'expliquera **jamais**

::: notes
**À dire** : Six langages pour le veilleur. Aucun modèle nécessaire.

**Durée** : 2 minutes.
:::
