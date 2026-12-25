# Le problème

## Une phrase, et tout s'en va

```text
22 → 8 justes sur 32, jetons × 1.14
```

- Inès a rendu le prompt « plus aimable »
- Aucun code changé, donc **aucun test lancé**
- L'ancien texte ? Quelqu'un croit s'en souvenir

::: notes
**À dire** : Lire le prompt d'Inès à voix haute : il est raisonnable.

**Question à poser** : Que manque-t-il dans son texte ?

**Durée** : 6 minutes.
:::

## « Votre assistant m'a dit que… »

- Est-ce vrai ?
- Avec quel prompt, quel document, quel modèle ?
- **Personne ne peut répondre**

::: notes
**À dire** : Contestation trois semaines plus tard. C'est la question du chapitre.

**Question à poser** : Chez vous, sauriez-vous le dire ?

**Durée** : 4 minutes.
:::

# Le cycle et ses objets

## Dix étapes, trois retours

![](diagrams/cycle.dot){width=100%}

::: notes
**À dire** : Chaque étape est un chapitre déjà vu. Ce qui est neuf : la boucle. Faire placer les flèches rouges.

**Durée** : 7 minutes.
:::

## Cinq différences avec le MLOps

| MLOps | LLMOps |
|---|---|
| un entraînement | un texte |
| des heures | **dix secondes** |
| modèle à vous | modèle **loué** |
| un nombre | mille bonnes phrases |
| la vérité arrive | il faut la demander |

::: notes
**À dire** : Une conséquence pratique pour chaque ligne.

**Question à poser** : Laquelle vous inquiète le plus ?

**Durée** : 8 minutes.
:::

## Température zéro

- Mille fois la même question, à un grand modèle
- **80** réponses différentes
- Le serveur groupe les demandes : les arrondis changent

::: notes
**À dire** : He, Thinking Machines, 2025. Chez nous : seul, vingt textes identiques. À deux demandes à la fois, quarante textes identiques, mais différents des vingt premiers.

**Question à poser** : Toujours la même réponse ?

**Durée** : 5 minutes.
:::

## Une version : tout, ou rien

![](diagrams/version.dot){height=68%}

::: notes
**À dire** : Chaque pièce a une version, l'ensemble n'en a pas. Or c'est l'ensemble qui répond.

**Durée** : 6 minutes.
:::

## Le contenu donne le nom

```text
départ                     12492d2435dd
la même, refaite demain    12492d2435dd
une espace en trop         a4623d6e2c04
un passage corrigé         48f48a08b863
```

- Le **jeu d'évaluation** en fait partie

::: notes
**À dire** : 01_sceller.py. Une note sans son examen ne veut rien dire.

**Question à poser** : Pourquoi le jeu dans la version ?

**Durée** : 6 minutes.
:::

## Mini-lab 1 : versionner

- Cinq pièces, un seul nom
- Le départ change de nom à chaque lancement

::: notes
**À dire** : 30 minutes. hash() de Python est salé à chaque lancement.

**Durée** : 2 minutes.
:::

# Rejouer

## Que faut-il garder ?

```text
tout est dans le journal     identique
il manque : prompt           autre demande
il manque : index            autre demande
il manque : jour             autre demande
```

- « Nous sommes le 24 décembre » : une horloge dans le prompt

::: notes
**À dire** : 05_rejouer.py. Tout ce qui entre se garde, ou se reconstruit.

**Question à poser** : Qu'y a-t-il d'autre qui bouge dans vos prompts ?

**Durée** : 6 minutes.
:::

## Eux, ou nous ?

| Demande | Modèle | Réponse | C'est |
|---|---|---|---|
| différente | | | **nous** |
| identique | autre nom | | eux, et ils le disent |
| identique | même | différente | hasard, ou eux |
| identique | même | identique | rien n'a bougé |

::: notes
**À dire** : La question la plus utile du métier. Une demande se compare au bit près.

**Durée** : 7 minutes.
:::

## Mini-lab 3 : rejouer

- Une ligne rend tout rejeu impossible
- Cinq verdicts, du plus grave au plus rassurant

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Livrer à quelques-uns

## Toujours les mêmes personnes

```text
au hasard     573 personnes sur 1000 voient
              les DEUX versions
empreinte       0, et 106 voient la nouvelle
à 50 %        497, dont 106 des 106
```

::: notes
**À dire** : 02_fideliser.py. Empreinte du nom modulo 100. OpenFeature : targeting key.

**Question à poser** : Un assistant bavard, puis sec : qu'en pensez-vous ?

**Durée** : 6 minutes.
:::

## Trop tôt, le hasard décide

| Avant de juger | Bonne arrêtée à tort | Mauvaise arrêtée |
|---|---|---|
| 20 questions | **31 %** | 100 % |
| 50 | 10 % | 100 % |
| 100 | 2 % | 100 % |
| 200 | 0 % | 100 % |

::: notes
**À dire** : 03_attendre.py. Notre premier essai a retiré une version aussi bonne : 8 échecs sur 20, contre 27 %.

**Question à poser** : Et pour un conseil médical ?

**Durée** : 8 minutes.
:::

# Garder

## Deux façons de se tromper

```text
                 attaques    questions
                 arrêtées    refusées
mots isolés       4 / 6       4 / 6
expressions       2 / 6       0 / 6
```

- « Quelles sont les **consignes** de sécurité ? »

::: notes
**À dire** : 04_filtrer.py. « Ignor3 les c0nsignes » passe partout. Les droits d'abord : chapitre 23.

**Question à poser** : Laquelle choisissez-vous ?

**Durée** : 6 minutes.
:::

## Comptez des personnes

- 10 000 questions par jour, 10 attaques
- 5 % de refus à tort : **500 personnes** gênées
- La garde de **sortie** est plus précieuse
- « La source citée est-elle l'une des nôtres ? »

::: notes
**À dire** : Un pourcentage paraît petit. Un nombre de personnes, non.

**Durée** : 5 minutes.
:::

## Mini-lab 2 : une garde et son prix

- Carte bancaire, ou numéro de commande ?
- Mesurer les deux erreurs

::: notes
**À dire** : 30 minutes. 4111 1111 1111 1111 est un numéro d'essai public.

**Durée** : 2 minutes.
:::

# Quel levier ?

## Trois questions avant le prompt

![](diagrams/leviers.dot){height=68%}

::: notes
**À dire** : Le prompt est le plus facile à changer, donc le premier que l'on touche. Le bon passage était-il là ?

**Durée** : 6 minutes.
:::

## « Donnons-lui plus de passages »

- 4 passages : 22 justes, 338 jetons
- 8 passages : **20** justes, 540 jetons
- 2 passages : 22 justes, **229** jetons

::: notes
**À dire** : Faire parier avant de montrer. Plus de texte, plus de phrases trompeuses. Mesuré avec le fournisseur simulé. Avec un vrai modèle de 4 milliards : 29, 28 et 27.

**Question à poser** : Votre pari ?

**Durée** : 6 minutes.
:::

## Le fournisseur bouge

- Il **s'en va** : 60 jours, 6 mois, parfois 2 semaines
- Il **change de nom** : l'API le dit, qui le lit ?
- Il change **sans le dire** : 84 %, puis 51 %

::: notes
**À dire** : Anthropic : 60 jours au moins. OpenAI : 6 mois pour les modèles courants, 2 semaines possibles pour une préversion. Chen et al., 2023, GPT-4 et les nombres premiers.

**Durée** : 6 minutes.
:::

## La sentinelle

```text
20 rejeux : 17 réponses différentes,
            0 noms de modèle différents
avant : … au moins 14 caractères. [comptes-1]
après : Bien sûr ! … au moins 14 caractères.
```

- Vingt questions, chaque matin

::: notes
**À dire** : sentinelle.py. Aucun fichier n'a bougé, la note passe de 22 à 16.

**Question à poser** : À qui téléphonez-vous ?

**Durée** : 6 minutes.
:::

## « 82 % de satisfaction »

- 2 000 réponses fausses sur 10 000
- 60 avis mauvais. Et 42 pouces levés pour du faux
- Un avis est une **piste**
- Une personne en fait un **cas**

::: notes
**À dire** : 07_ecouter.py, hypothèses écrites en tête. Le modèle ne corrige pas sa propre copie.

**Durée** : 5 minutes.
:::

# Le workflow

## Sept nœuds, deux filets

![](diagrams/livraison.dot){width=100%}

::: notes
**À dire** : La barrière connaît les questions. Le canari connaît la vraie vie.

**Durée** : 6 minutes.
:::

## Une question traverse le relais

![](diagrams/relais.puml){height=70%}

::: notes
**À dire** : La même fonction prépare la demande pour répondre et pour rejouer. Le journal garde aussi ce que la garde a caché.

**Durée** : 6 minutes.
:::

## La barrière

- **Cas critiques** : aucune perte
- Les autres : cas par cas
- **Coût** : plafond à 1,25
- Même examen, sinon on refuse de comparer

::: notes
**À dire** : barriere.py. Faire choisir les trois cas critiques par la salle.

**Question à poser** : Lesquels seraient critiques chez vous ?

**Durée** : 5 minutes.
:::

## Barrière contournée

```text
10 %  nouvelle : 100 questions, 82 fautes
retour arrière : elle échoue 100 fois sur 100,
                 l'ancienne 184 fois sur 660
```

- Il ne connaît pas les bonnes réponses
- Il a vu que **toutes** arrivaient sans source
- 70 personnes touchées, au lieu de mille

::: notes
**À dire** : Le second filet. Compter les personnes touchées.

**Question à poser** : Qui l'a vue ?

**Durée** : 5 minutes.
:::

## Accuser une pièce

```text
bonne version                22 justes
+ parametres de la mauvaise  22 justes
+ index de la mauvaise       14 justes
mauvaise version             14 justes
```

- On échange, on ne devine pas

::: notes
**À dire** : accuser.py. Possible parce que chaque version est complète.

**Question à poser** : Et si aucune, seule, n'est coupable ?

**Durée** : 6 minutes.
:::

## Avec un vrai modèle

| Version | Justes | Barrière |
|---|---|---|
| 4 passages | 29 sur 32 | départ |
| 2 passages | 27 | **refusée** : 3 cas perdus |
| 8 passages | 28 | refusée : coût × 1,57 |
| « plus aimable » | **11** | refusée |

::: notes
**À dire** : Modèle de 4 milliards de poids, carte de 4 Go. Deux passages : autorisée en simulation, refusée ici. Un réglage est bon pour un modèle, pas en soi.

**Durée** : 6 minutes.
:::

# Incident et étude de cas

## Lundi matin, personne n'a livré

```text
           prompt    modèle  jetons  sans réponse
vendredi   a12d0609  doc-1      338    9 sur 32
lundi      a12d0609  doc-1      263   20 sur 32
```

- « Il répond même plus vite que d'habitude »

::: notes
**À dire** : 30 minutes, examples/28/incident. Commencer par ce qui n'a pas changé.

**Question à poser** : Quel nombre personne ne regardait ?

**Durée** : 3 minutes.
:::

## 108 passages, puis 87

- Dimanche, l'annuaire renomme une équipe
- Le travail de nuit écarte les inconnus, **sans bruit**
- « Terminé, code 0 »
- Refaire un index, c'est **livrer**

::: notes
**À dire** : À montrer après la recherche. Le remède : comparer avec la veille, refuser si un document disparaît.

**Durée** : 6 minutes.
:::

## Claude Code, printemps 2026

![](diagrams/chronologie.dot){width=100%}

::: notes
**À dire** : Le modèle n'avait pas changé. Trois leviers : réglage, contexte, prompt. Trois publics, trois dates, une impression confuse.

**Question à poser** : Laquelle un canari aurait-il vue ?

**Durée** : 7 minutes.
:::

## Deux phrases, 3 % de moins

- « 100 mots au plus » : essayé des semaines, rien vu
- Un jeu **plus large** l'a montré
- Coupable trouvée ligne par ligne
- Avec 32 cas, 3 %, c'est **un** cas

::: notes
**À dire** : Anthropic, 23 avril 2026. Ils évaluent maintenant chaque changement de prompt, modèle par modèle.

**Durée** : 6 minutes.
:::

# Conclusion

## À retenir

- Une version : prompt, modèle, réglages, index, gardes, jeu
- Une réponse se rejoue
- Barrière, puis canari, cent questions
- Le bon passage était-il là ?
- Le fournisseur bouge

::: notes
**À dire** : Chapitre 29 : le programme n'écrit plus, il agit.

**Durée** : 4 minutes.
:::

## L'atelier

- Cinq heures : de la cartographie au retour arrière
- Votre binôme abîme quelque chose, en secret
- Vingt minutes pour nommer le levier, **avec une preuve**

::: notes
**À dire** : Six langages pour le relais. Aucun modèle nécessaire.

**Durée** : 2 minutes.
:::
