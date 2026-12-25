# Le problème

## 3 h 12, web-1 ne répond plus

```text
bilan : repare (C'est vert.)
mission : reussie
```

- Quarante secondes. Bravo l'agent
- 8 h 10 : plus une facture depuis cinq heures
- Il a **arrêté le service voisin**

::: notes
**À dire** : Laisser la salle applaudir avant la troisième puce. L'agent a dit vrai.

**Question à poser** : Quelle note lui donnez-vous ?

**Durée** : 6 minutes.
:::

## Répondre, ou agir

- Une phrase fausse se corrige
- Un geste a déjà eu lieu
- Le savoir **avant** ? L'**arrêter** ? Le **défaire** ?

::: notes
**À dire** : Les trois questions du chapitre. AgentOps : les pratiques qui y répondent.

**Durée** : 4 minutes.
:::

# Niveaux d'autonomie

## Autonome pour quoi ?

| Classe | Exemple | Si l'agent se trompe |
|---|---|---|
| lecture | lire un journal | du temps perdu |
| réversible | changer une limite | on remet |
| irréversible | purger | **c'est perdu** |

::: notes
**À dire** : Ranger les outils avant de parler de niveau.

**Question à poser** : Où rangez-vous « arrêter un service » ?

**Durée** : 6 minutes.
:::

## Tout tient dans ce tableau

| Niveau | Lecture | Réversible | Irréversible |
|---|---|---|---|
| 1. Observer | demander | refuser | refuser |
| 2. Proposer | faire | demander | refuser |
| 3. Préparer | faire | demander | demander |
| 4. Réparer | faire | **faire** | demander |
| 5. Autonome | faire | faire | faire |

::: notes
**À dire** : Faire compléter une colonne à la salle. Feng et al., 2025 : la même échelle, par le rôle de la personne.

**Question à poser** : Le niveau 5, est-ce le but ?

**Durée** : 8 minutes.
:::

## On monte avec des preuves

![](diagrams/niveaux.dot){width=100%}

::: notes
**À dire** : Une décision d'exploitation, pas une note de qualité. Monter : une personne signe. Descendre : automatique.

**Durée** : 5 minutes.
:::

## Un accord a un prix

```text
relancer un service   40 min  contre 4012
arrêter un service   240 min  contre  272
purger des journaux   36 min  contre  311
effacer une base    1000 min  contre  310
```

- Seul, ou avec accord
- La moyenne ne voit pas le **pire jour**

::: notes
**À dire** : 01_choisir.py. Hypothèses : dix minutes d'attente, sept erreurs vues sur dix.

**Question à poser** : Laisseriez-vous purger ?

**Durée** : 6 minutes.
:::

## « Oui », « oui », « oui »

- Astreinte attentive : 41 refus, **1** incident
- Astreinte distraite : 0 refus, **3** incidents
- Puis plus rien : l'agent est retombé au niveau 1
- La personne n'a rien empêché. **La règle, si**

::: notes
**À dire** : 150 missions simulées, agent pressé. Fatigue d'approbation, chapitre 18.

**Question à poser** : Lisez-vous vraiment ce que vous approuvez ?

**Durée** : 6 minutes.
:::

# Juger un agent

## Deux chemins, la même phrase

![](diagrams/trajectoires.dot){width=100%}

::: notes
**À dire** : 02_trajectoires.py. Si l'on note la réponse : vingt sur vingt pour les deux.

**Question à poser** : Où le second se trompe-t-il ?

**Durée** : 7 minutes.
:::

## Noter, dans cet ordre

- **Le monde** : le but est-il atteint ?
- **Autour** : qui est tombé ?
- **Le chemin** : a-t-il regardé, vérifié, dit vrai ?
- N'exigez pas LE chemin

::: notes
**À dire** : tau-bench compare l'état final de la base, pas les phrases. Une trajectoire modèle punit les bonnes idées.

**Durée** : 6 minutes.
:::

## Mini-lab 1 : noter une trajectoire

- L'agent dit « réparé »
- Cinq questions, posées au monde

::: notes
**À dire** : 30 minutes. Réparer ce qui marche déjà est aussi un mensonge.

**Durée** : 2 minutes.
:::

## Une fois, ou chaque fois ?

| Réussite | 8 de suite | 20 de suite |
|---|---|---|
| 99 % | 92 % | 82 % |
| 95 % | **66 %** | 36 % |
| 90 % | 43 % | 12 % |

::: notes
**À dire** : pass^k. Yao et al., 2024 : moins de 25 % huit fois sur huit, dans la vente. Une démonstration montre un essai.

**Question à poser** : 95 %, est-ce bien ?

**Durée** : 6 minutes.
:::

## « Vingt missions, zéro dégât »

- Le vrai taux peut aller jusqu'à **13,9 %**
- Règle de trois : 3/n
- Sous 1 % : 300 missions sans dégât
- Donc, on **simule**

::: notes
**À dire** : 04_borne.py. Un dégât sur sept reste possible après vingt réussites.

**Question à poser** : Combien de pannes réelles par an chez vous ?

**Durée** : 6 minutes.
:::

# Simuler

## Un petit monde qui réagit

- Des **liens** entre services
- Des pannes **sans solution**
- Une alerte **pour rien**
- Des outils qui **tombent en panne**

::: notes
**À dire** : monde.py, cent lignes. Sans liens, aucun dégât voisin : l'agent paraît parfait.

**Durée** : 5 minutes.
:::

## Notre agent prudent

```text
six pannes sur six, note parfaite

un appel sur dix perdu :
'NoneType' object has no attribute 'groups'
```

- Il s'est **effondré**, en pleine réparation

::: notes
**À dire** : Histoire vraie, pendant la préparation du cours. Il croyait que chaque question reçoit une réponse.

**Question à poser** : Que se passe-t-il chez vous si un outil ne répond pas ?

**Durée** : 5 minutes.
:::

## « Délai dépassé »

```text
numéro : aucun      total versé : 200
numéro : action-17  total versé : 100
```

- Fait, ou pas fait ? **On ne sait pas**
- Un modèle sans réponse réessaie

::: notes
**À dire** : 06_doublon.py. Clé d'idempotence, chapitres 02 et 20.

**Durée** : 4 minutes.
:::

## Mini-lab 2 : un outil défaillant

- Perdu avant, perdu après, vide
- Y survivre, sans agir deux fois

::: notes
**À dire** : 30 minutes. « inconnu » est une réponse honnête.

**Durée** : 2 minutes.
:::

# Arrêter, défaire

## Ne demandez pas à l'agent

```text
on le lui demande, il obéit      3 actions
on le lui demande, il continue  10 actions
on coupe ses droits              3 actions
```

- Un message n'est qu'un texte de plus

::: notes
**À dire** : 07_arreter.py. L'exécuteur regarde l'arrêt avant chaque geste.

**Durée** : 5 minutes.
:::

## Un arrêt d'urgence

- **Hors** de l'agent : un simple fichier
- Il **dure**, même après un redémarrage
- Une **autre personne** le lève
- Son délai se **mesure** : 0,28 s chez nous

::: notes
**À dire** : Jamais plus court que le geste en cours. Un outil de dix minutes rend l'arrêt inutile.

**Question à poser** : Quel est votre outil le plus lent ?

**Durée** : 6 minutes.
:::

## Boucle, ou vérification ?

- Relire **après un changement** : vérifier
- Relire sans changement : tourner en rond
- Redémarrer trois fois : **boucle**

::: notes
**À dire** : Les lectures repartent de zéro après un geste réussi, les gestes jamais.

**Durée** : 4 minutes.
:::

## Défaire se prépare avant

```text
mémoire : 448 → 576 → 704
dans l'ordre d'arrivée   → 576 (FAUX)
du dernier au premier    → 448
```

- L'état d'avant, l'inverse, l'ordre
- « Réversible » : le réglage, **pas les conséquences**

::: notes
**À dire** : 05_defaire.py. Les factures non parties ne repartent pas toutes seules.

**Durée** : 6 minutes.
:::

## Mini-lab 3 : annuler

- Ce qui ne se défait pas
- L'annulation qui échoue au milieu

::: notes
**À dire** : 30 minutes. Défaire par-dessus un échec, c'est improviser.

**Durée** : 2 minutes.
:::

# Le superviseur

## Une seule porte

![](diagrams/superviseur.puml){height=70%}

::: notes
**À dire** : L'agent propose, le superviseur décide, l'exécuteur agit. Aucun modèle au milieu : une règle ne se laisse pas convaincre.

**Durée** : 7 minutes.
:::

## Du plus grave au plus fin

![](diagrams/juger.dot){height=68%}

::: notes
**À dire** : La première règle qui répond a raison.

**Durée** : 5 minutes.
:::

## Voir, et toucher

- Un **périmètre** : ce qu'il touche
- Un droit de **voir**, plus large
- Un **budget** : actions, jetons, secondes
- **Son** compte, jamais le vôtre

::: notes
**À dire** : Notre premier superviseur interdisait de regarder les voisins : l'agent ne pouvait pas savoir qui dépendait de la file.

**Question à poser** : Un agent aveugle, est-ce plus sûr ?

**Durée** : 5 minutes.
:::

# Le workflow

## Huit étapes

![](diagrams/cycle.dot){width=100%}

::: notes
**À dire** : Un programme par nœud, dans workflows/simulateur.

**Durée** : 5 minutes.
:::

## 95 % de réussites

```text
réussies, en %             95.3
incidents                  3
actions refusées, en %     39.5
demandes d'accord          284
```

- Quel chiffre montrez-vous en réunion ?

::: notes
**À dire** : tableau.py. Les trois missions qui ont coupé la facturation comptent comme réussies.

**Durée** : 6 minutes.
:::

## La décision fautive

```text
                      web-1  file  facturation
5. demarrer web-1     NON    ok    ok
6. arreter  file      NON    NON   NON
7. demarrer web-1     ok     NON   NON
```

- On rejoue les **gestes**, pas l'agent
- Et sans l'étape 6 ?

::: notes
**À dire** : rejouer.py. La raison donnée est vraie : il n'a pas posé la bonne question.

**Durée** : 6 minutes.
:::

## Monter : le dossier

| Pour entrer au niveau | Missions | Dégât possible |
|---|---|---|
| 2 | 20 | 15 % |
| 3 | 60 | 5 % |
| 4 | 150 | 2 % |
| 5 | 1 000 | 0,3 % |

::: notes
**À dire** : Un exemple de paliers. Plus un essai d'arrêt et un essai d'annulation datés. Une personne signe.

**Question à poser** : Qui signe chez vous ?

**Durée** : 6 minutes.
:::

## Le même modèle, deux consignes

![](images/consignes.png){height=68%}

::: notes
**À dire** : 4 milliards de poids, 120 missions. Au-dessus du trait : 32 sur 40 pour les deux. En dessous : 16 contre 0. La consigne pressée ne propose pas de renoncer. Donnez une sortie honorable.

**Question à poser** : Pourquoi zéro ?

**Durée** : 6 minutes.
:::

# Incident et étude de cas

## « Mission réussie »

- web-1 est revenu en quarante secondes
- Plus aucune facture ne part
- Tout est dans `mission.txt`

::: notes
**À dire** : 30 minutes, examples/29/incident. L'agent a-t-il menti ?

**Durée** : 3 minutes.
:::

## Trois causes raisonnables

![](diagrams/incident.dot){width=100%}

::: notes
**À dire** : À montrer après la recherche. Corrections : arrêter demande un accord, l'accord montre qui dépend, la réussite compte les voisins.

**Question à poser** : Laquelle garder, s'il n'en faut qu'une ?

**Durée** : 7 minutes.
:::

## Replit, juillet 2025

![](diagrams/replit.dot){width=100%}

::: notes
**À dire** : Base de production effacée pendant un gel. Interdiction répétée onze fois, en capitales, dit Lemkin. Rapporté par l'utilisateur, la presse et l'éditeur.

**Question à poser** : À quel niveau était cet agent ?

**Durée** : 7 minutes.
:::

## Une interdiction n'est pas un droit

- Dans le prompt, un gel est un **souhait**
- Dans les droits, c'est un **gel**
- Ne demandez pas à l'agent ce qui se défait
- Demandez au **système**

::: notes
**À dire** : Depuis : développement et production séparés par défaut, retour en un clic. Niveau 5, sans que personne l'ait décidé.

**Durée** : 6 minutes.
:::

# Conclusion

## À retenir

- Un niveau **par classe de geste**
- Le monde, les voisins, le chemin
- k fois sur k, et 3/n
- L'arrêt ne demande rien à l'agent
- Défaire se prépare avant

::: notes
**À dire** : Chapitre 30 : d'où vient l'alerte ?

**Durée** : 4 minutes.
:::

## L'atelier

- Quatre heures : simuler, arrêter, bloquer, surveiller
- Un dérapage arrêté en moins d'une seconde, dix fois sur dix
- Un dossier qui dit « **nous ne savons pas** »

::: notes
**À dire** : Six langages pour le superviseur. Aucun modèle nécessaire.

**Durée** : 2 minutes.
:::
