# Le problème

## « Où travaillais-je en avril ? »

- Janvier : Alice est à Lyon
- Juin : elle déménage à Nantes
- Décembre, réponse : « À Nantes. »
- Il avait **tout** sous les yeux

::: notes
**À dire** : Vérifié avec un vrai modèle, conversation complète et datée.

**Question à poser** : Où est la faute : lecture, écriture, rappel ?

**Durée** : 5 minutes.
:::

## Quatre pannes, une cause

- Il se trompe sur le passé
- Il recommence une réparation faite
- Il montre à Bob le dossier d'Alice
- Il « efface », et 138 traces restent

::: notes
**À dire** : Personne n'avait décidé ce que l'on garde, pour qui, jusqu'à quand.

**Durée** : 3 minutes.
:::

# Trois choses distinctes

## L'établi, le carnet, la feuille

![](diagrams/trois.dot){width=100%}

::: notes
**À dire** : Le modèle est un fournisseur qui oublie tout en raccrochant.

**Question à poser** : Qui écrit dans le carnet ?

**Durée** : 7 minutes.
:::

## La même minute, trois fois

```text
état       98 octets   le temps de la mission
mémoire   274 octets   des mois
contexte  232 octets   un seul appel
```

- Trois souvenirs en base, un seul envoyé

::: notes
**À dire** : 01_trois_choses.py.

**Question à poser** : Où rangez-vous les 200 lignes d'un journal ?

**Durée** : 5 minutes.
:::

## Tout renvoyer coûte un carré

| 60 échanges | Au dernier | Somme |
|---|---|---|
| tout | 9 000 | **274 500** |
| fenêtre | 900 | 51 750 |
| résumé + fenêtre | 1 100 | 62 550 |

::: notes
**À dire** : 02_fenetre.py, calcul sans modèle. Écrire les résumés : 11 700 jetons de plus.

**Question à poser** : Que perd chaque ligne ?

**Durée** : 6 minutes.
:::

## Mini-lab 1 : résumer sans perdre

- Le modèle résume, et oublie
- Le programme compare et redemande **une** fois
- « 48 » est-il dans « 4812 » ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Retenir

## Trois mémoires, trois questions

![](diagrams/types.dot){width=95%}

::: notes
**À dire** : Épisodique, sémantique, procédurale. La troisième se traite comme du code.

**Question à poser** : Un agent peut-il réécrire ses propres règles ?

**Durée** : 6 minutes.
:::

## Un fait a une date

```text
qui écrase : Brest
qui date   : Lyon    10 janv. → 2 mai
             Nantes  2 mai → 20 sept.
             Brest   20 sept. → …
```

- On **ferme** l'ancien, on ne le détruit pas

::: notes
**À dire** : 04_faits_dates.py.

**Question à poser** : Et si une vieille nouvelle arrive en retard ?

**Durée** : 5 minutes.
:::

## Le graphe temporel

![](diagrams/temporel.dot){height=80%}

::: notes
**À dire** : Trait plein : vrai aujourd'hui. Pointillé : l'a été. Graphiti, Zep.

**Question à poser** : Quelle question demande deux sauts ?

**Durée** : 5 minutes.
:::

## Notre premier désastre

```text
chez Kerbois       → alice = exploitation…
depuis Lyon        → alice = Lyon       (remplace)
un inode ?         → alice = inode      (remplace)
```

- Format parfait, mémoire détruite
- Remède : **entité, attribut, valeur**

::: notes
**À dire** : Ce n'est pas le modèle qu'il fallait changer, c'est la forme.

**Erreur fréquente** : croire qu'un schéma valide donne un fait valide.

**Durée** : 6 minutes.
:::

## L'écriture est le moment fragile

- 35 faits durables dans nos deux conversations
- **25** écrits par le modèle
- Entreprise, budget, congé : perdus
- Aucune erreur affichée

::: notes
**À dire** : Un fait non noté n'existera jamais. Garder les messages bruts permet de recommencer.

**Question à poser** : Que faire d'un fait manqué ?

**Durée** : 5 minutes.
:::

## Lequel rappeler ?

```text
fraîcheur  import.  pertin.  total
     0.22     0.60     0.67   1.49  sauvegarde
     0.00     0.90     0.33   1.23  données perdues
     0.99     0.10     0.00   1.09  un café
```

- La fraîcheur seule fait remonter du bruit

::: notes
**À dire** : 05_rappel.py, d'après Park et al., 2023.

**Question à poser** : Comment écarter le café ?

**Durée** : 6 minutes.
:::

## Le calendrier, au programme

- « en avril 2026 » → 15 avril 2026
- Filtrer les faits **vrais ce jour-là**
- N'envoyer que ceux-là
- Une date ne se cherche pas avec un vecteur

::: notes
**À dire** : Fonction dater, une dizaine de lignes.

**Durée** : 4 minutes.
:::

## Huit mémoires, trente questions

| Le modèle reçoit | Présent /12 | Passé /10 | Jetons |
|---|---|---|---|
| 12 derniers messages | 2 | 1 | 380 |
| résumé + 12 messages | 9 | **0** | 493 |
| messages retrouvés | 8 | 3 | 183 |
| faits datés, à la date | 8 | **7** | 425 |
| toute la conversation | **11** | 5 | 1 268 |

::: notes
**À dire** : Tout envoyer gagne tant que cela tient. Nos réglages, faits sur Alice, n'ont rien apporté à Bruno : le dire.

**Question à poser** : Pourquoi « tout » échoue-t-il sur le passé ?

**Durée** : 8 minutes.
:::

## Notre correcteur se trompait

- Il cherchait « vega »
- Il le trouvait dans « sau**vega**rde »
- Des échecs notés justes, des justes notés faux
- **Testez l'instrument de mesure**

::: notes
**À dire** : Vrai incident de préparation du cours. test_correcteur.py.

**Question à poser** : Quand avez-vous relu vos réponses à la main ?

**Durée** : 4 minutes.
:::

# Reprendre

## Tué à quatre endroits

| Tué… | Résultat seul | Intention seule | Intention et clé |
|---|---|---|---|
| avant l'intention | 1 | 1 | 1 |
| après l'intention | 1 | **0** | 1 |
| après l'effet | **2** | 1 | 1 |
| après le résultat | 1 | 1 | 1 |

::: notes
**À dire** : 03_tue.py, avec SIGKILL. Nombre de débits.

**Question à poser** : Quelle ligne vous fait peur ?

**Durée** : 7 minutes.
:::

## L'étape douteuse

![](diagrams/reprise.puml){height=80%}

::: notes
**À dire** : Seul l'outil sait. On lui repose la question, avec la même clé.

**Question à poser** : Et si l'outil n'accepte pas de clé ?

**Durée** : 6 minutes.
:::

## Mini-lab 2 : le point de reprise

- Un fichier JSON qui survit à sa propre écriture
- À côté, `fsync`, puis renommer

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Oublier, effacer

## Deux gestes différents

- **Oublier** : une règle, pour tous
- **Effacer** : une demande, pour une personne
- RGPD, article 17 : un mois, trois si c'est complexe
- Une facture se garde quand même dix ans

::: notes
**À dire** : Source : CNIL. Le droit est au chapitre 24.

**Durée** : 4 minutes.
:::

## « DELETE » efface-t-il ?

```text
DELETE                  138 traces
VACUUM                  aucune
secure_delete           aucune
secure_delete + WAL   4 331 traces
… journal vidé          aucune
```

- SQL répond « zéro ligne » **cinq fois**

::: notes
**À dire** : 06_effacer.py. On ne prouve pas un effacement avec l'outil qui a effacé.

**Erreur fréquente** : montrer un SELECT vide comme preuve.

**Durée** : 6 minutes.
:::

## Sept endroits à visiter

![](diagrams/effacer.dot){height=80%}

::: notes
**À dire** : Sauvegardes : les laisser expirer, rejouer la liste des effacements.

**Question à poser** : Lequel votre projet oublierait-il ?

**Durée** : 5 minutes.
:::

## Mini-lab 3 : toutes les traces

- Cinq endroits, dont un résumé partagé
- Le journal reste, sans la personne
- La preuve cherche partout

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Incident : le dossier du voisin

- Seul : 0 mélange sur 60
- À douze : **56 sur 60**
- Tous les tests étaient verts
- Quelle variable est partagée ?

::: notes
**À dire** : 30 minutes, dossier incident.

**Durée** : 3 minutes.
:::

## Cela arrive aux plus grands

- ChatGPT, 20 mars 2023
- Connexions partagées vers un cache
- Une demande annulée laisse sa réponse à la suivante
- Correctif : la donnée est-elle bien au demandeur ?

::: notes
**À dire** : OpenAI, compte rendu public. Données de paiement de 1,2 % des abonnés actifs pendant neuf heures, potentiellement visibles.

**Question à poser** : Où est cette seconde barrière chez vous ?

**Durée** : 5 minutes.
:::

# En vrai

## Six nœuds, une base

![](diagrams/souvenirs.dot){width=100%}

::: notes
**À dire** : Trois nœuds appellent le modèle. On n'extrait que de la personne, jamais de la réponse.

**Question à poser** : Pourquoi pas de la réponse ?

**Durée** : 5 minutes.
:::

## Voir ce qu'il a retenu

![](images/souvenirs.png){height=78%}

::: notes
**À dire** : Démonstration : dire, contredire, demander le passé, changer de personne, effacer.

**Durée** : 7 minutes.
:::

## Un souvenir est une consigne différée

- Une page web dicte un faux souvenir
- L'agent obéit pendant des semaines
- SpAIware, septembre 2024, ChatGPT macOS
- Provenance, affichage, et un droit de refus

::: notes
**À dire** : Johann Rehberger. OpenAI a corrigé la voie d'envoi.

**Question à poser** : Un document peut-il corriger une personne ?

**Durée** : 5 minutes.
:::

## Étude de cas : LinkedIn

- La mémoire est un **arbre** : client, recruteur, projet
- L'isolation vient de la forme
- Mise à jour : 7 jours → 12 heures
- Aucune mesure publiée de l'effacement

::: notes
**À dire** : Xu et al., KDD 2026. Les auteurs évaluent leur propre système.

**Question à poser** : Quel arbre pour votre application ?

**Durée** : 7 minutes.
:::

## À retenir

- Le modèle ne retient rien
- Dates, identités, clés : au programme
- Un fait non noté n'existera jamais
- Intention, action, résultat
- Effacer se prouve dans les octets

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Une mémoire en un fichier
- 18 tests, dont un qui vous tue
- Python, Node.js ou C++23
- Puis mesurer sur Alice, et **vérifier sur Bruno**

::: notes
**À dire** : 2 heures.

**Durée** : 2 minutes.
:::
