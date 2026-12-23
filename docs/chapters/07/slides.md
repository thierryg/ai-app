# Le problème

## Quatre prompts, une décision

| Prompt | 30 cas | 30 autres |
|---|---|---|
| « Classe ce message. » | 0 | 0 |
| liste et « un seul mot » | 13 | 9 |
| plus « expert mondial » | 13 | **13** |
| plus « sera sanctionnée » | 13 | 9 |

::: notes
**À dire** : Mesures réelles, petit modèle local. Laisser la salle défendre le rôle d'expert.

**Question à poser** : Le rôle aide-t-il, ou est-ce la chance ?

**Durée** : 3 minutes.
:::

## Écrire, ou prouver ?

- Collectionner des formules : facile
- Prouver un gain : un métier
- Même méthode, petit ou grand modèle
- Les chiffres, eux, changent

::: notes
**À dire** : Annoncer les conditions : Qwen3.5-2B, température 0, 23 décembre 2026.

**Durée** : 2 minutes.
:::

# Du prompt au contexte

## Un médecin remplaçant

- Compétent, mais nouveau dans le cabinet
- Il ne connaît que le **dossier posé**
- Trop mince : il devine
- Trop épais : il passe à côté

::: notes
**À dire** : L'image s'arrête là : le médecin peut aller chercher. Le modèle, seulement avec des outils.

**Question à poser** : Que mettez-vous dans le dossier ?

**Durée** : 3 minutes.
:::

## La question pèse 1 %

![](diagrams/contexte.dot){height=72%}

::: notes
**À dire** : Les trois couches rouges ne sont pas écrites par vous. Citer les chiffres de 01_couches.py : documents 66 %.

**Question à poser** : Qui a relu les documents ?

**Durée** : 4 minutes.
:::

## Deux métiers emboîtés

- **Prompt engineering** : instructions et exemples
- **Context engineering** : tous les jetons, à chaque appel
- Le second englobe le premier

::: notes
**À dire** : Définition reprise d'Anthropic, septembre 2025.

**Erreur fréquente** : passer sa journée sur la consigne et ignorer les documents.

**Durée** : 3 minutes.
:::

# Les techniques, mesurées

## Dire ce que l'on veut

- « Classe ce message. » : **0 sur 60**
- Donner la liste et le format : 22 sur 60
- Écrire ce qu'il faut faire
- Test : un collègue saurait-il répondre ?

::: notes
**À dire** : Le modèle n'a pas échoué : nous n'avions pas dit dans quoi classer.

**Question à poser** : Que manque-t-il à cette consigne ?

**Durée** : 3 minutes.
:::

## Donner les règles de la maison

« Le VPN refuse mon mot de passe. »

- Accès, ou réseau ?
- Personne ne peut le deviner
- Avec les règles : 9 → **19** sur 30, jeu de test
- Mais plus de réponses hors format

::: notes
**À dire** : Le prompt transmet ce que le modèle ne peut pas savoir.

**Question à poser** : Et chez vous, qui traite le VPN ?

**Durée** : 4 minutes.
:::

## Montrer vaut mieux que décrire

- Sans exemple : *zero-shot*
- Avec quelques-uns : *few-shot*
- Cinq exemples : 21 et 23 sur 30
- Hors format : 14 → **2**

::: notes
**À dire** : Le modèle imite. Cinq réponses d'un mot valent mieux qu'une consigne sur le format.

**Erreur fréquente** : prendre un exemple dans les cas de notation.

**Durée** : 4 minutes.
:::

## Le choix des exemples est une loterie

- 20 groupes de 5 exemples corrects
- Mêmes règles, même modèle
- Score de test : de **70 % à 90 %**
- L'ordre compte aussi (Lu, 2021)

::: notes
**À dire** : Équilibrer, entrelacer, mesurer.

**Question à poser** : Comment choisir sans tricher ?

**Durée** : 3 minutes.
:::

## Laisser un brouillon

| Consigne | Justes |
|---|---|
| nombre seul | **0 / 20** |
| étape par étape | **13 / 20** |
| trois lignes de code | 20 / 20 |

::: notes
**À dire** : Montrer l'erreur du cours : un raisonnement bien présenté, qui oublie « la moitié ».

**Question à poser** : Un beau raisonnement est-il une preuve ?

**Durée** : 4 minutes.
:::

## Des questions dans l'ordre

1. Vol, virus, message suspect ? `securite`
2. VPN, Wi-Fi, plusieurs applications ? `reseau`
3. Appareil, impression ? `materiel`
4. Compte, droit, licence ? `acces`
5. Une seule application ? `logiciel`

::: notes
**À dire** : L'ordre tranche les conflits. Portable volé : sécurité avant matériel.

**Durée** : 3 minutes.
:::

## Du naïf au mesuré

| Version | Mise au point | Test | Hors format |
|---|---|---|---|
| v1 | 13 | 9 | 8 |
| v2, règles | 15 | 19 | 14 |
| v3, exemples | 21 | 23 | 2 |
| v4, ordre | **23** | **25** | **0** |

::: notes
**À dire** : Sans changer de modèle. Prix : six fois plus de jetons lus.

**Question à poser** : Est-ce rentable ?

**Durée** : 4 minutes.
:::

## Trois idées reçues

- « Tu es un expert » : pas plus exact (162 rôles testés)
- « C'est vital pour moi » : aucun gain ici
- « La formule qui marche » : un détail de format, jusqu'à 76 points d'écart

::: notes
**À dire** : Zheng 2023, Sclar 2023. Le rôle reste utile pour le ton.

**Erreur fréquente** : copier un prompt d'un modèle à l'autre sans mesurer.

**Durée** : 4 minutes.
:::

## Le bruit de fond

```text
référence          44/60
politesse          47/60
exemples inversés  49/60
sans tirets        48/60
majuscules         44/60
```

Retirer des tirets « gagne » 4 cas.

::: notes
**À dire** : Personne ne croit que les tirets nuisent. C'est la précision de notre balance.

**Question à poser** : Que vaut alors un gain de deux cas ?

**Durée** : 4 minutes.
:::

## Mini-lab 1 : choisir des exemples

- Comparer deux rapports réels
- Équilibrer et entrelacer les catégories
- Détecter une fuite, même déguisée

::: notes
**À dire** : 30 minutes. Dossier examples/07/mini-labs/1-exemples.

**Durée** : 2 minutes.
:::

# Prouver

## Qui change de camp ?

- Deux élèves, le même examen
- Questions réussies par les deux : aucune information
- Seules comptent celles où **un seul** réussit

::: notes
**À dire** : Introduire gagnés et perdus avant toute formule.

**Question à poser** : Lequel est meilleur : 3 gagnés, 1 perdu ?

**Durée** : 4 minutes.
:::

## À la main : 3 gagnés, 1 perdu

- 4 cas basculent : 2⁴ = 16 suites
- 0 ou 1 perte : 1 + 4 = 5 suites
- Dans l'autre sens : 5 suites
- *p* = 10 / 16 = **0,625** : on ne sait pas

::: notes
**À dire** : Faire écrire les 16 suites si besoin. Le test des signes n'est rien d'autre.

**Question à poser** : Et 6 gagnés, 0 perdu ?

**Durée** : 6 minutes.
:::

## Combien de gains faut-il ?

| Perdus | Gagnés au minimum |
|---|---|
| 0 | 6 |
| 1 | 8 |
| 2 | 10 |
| 5 | 15 |
| 10 | 23 |

::: notes
**À dire** : Seuil 0,05. Avec 30 cas, un progrès modeste reste invisible.

**Erreur fréquente** : annoncer une amélioration pour deux cas d'écart.

**Durée** : 3 minutes.
:::

## Chaque pas est douteux, pas le chemin

| Jeu de test | p | Décision |
|---|---|---|
| v1 → v2 | 0,006 | accepter |
| v2 → v3 | 0,219 | indécis |
| v3 → v4 | 0,688 | indécis |
| **v1 → v4** | **0,0004** | accepter |

::: notes
**À dire** : Indécis est une réponse honnête. La perte, elle, suffit à refuser.

**Question à poser** : Que faire quand on est indécis ?

**Durée** : 4 minutes.
:::

# Ne pas se tromper soi-même

## La malédiction du vainqueur

```text
candidats   meilleur score   nouveaux cas
        1         75%             75%
        5         84%             75%
       20         89%             75%
      100         93%             75%
```

::: notes
**À dire** : Tous les prompts simulés sont identiques. Le gagnant a eu de la chance.

**Question à poser** : Combien de prompts avez-vous essayés, vous ?

**Durée** : 5 minutes.
:::

## Trois jeux, trois usages

![](diagrams/jeux.dot){height=74%}

::: notes
**À dire** : Vivier pour les exemples, mise au point pour travailler, test pour annoncer.

**Erreur fréquente** : retoucher le prompt après avoir lu le test.

**Durée** : 4 minutes.
:::

## Avancer par familles d'erreurs

![](diagrams/boucle.dot){width=100%}

::: notes
**À dire** : Nommer la famille, inventer un exemple pour elle. Recopier le cas n'apprend rien.

**Durée** : 4 minutes.
:::

## Optimiser automatiquement

| Méthode | Affiché | Test |
|---|---|---|
| cas mélangés | **83 %** | 80 % |
| cas séparés | 80 % | **87 %** |

DSPy et GEPA : même idée, à grande échelle

::: notes
**À dire** : Première ligne : le gagnant vaut la moyenne des 20. La recherche n'a rien trouvé.

**Question à poser** : Que faut-il avant d'optimiser ?

**Durée** : 4 minutes.
:::

# Quand le contexte nuit

## Deux résultats décevants

- Lost in the Middle, 2023 : le milieu est mal lu
- Notre modèle : 10 sur 10, partout
- 240 phrases inutiles : aucun effet
- Une loi publiée se **vérifie** chez soi

::: notes
**À dire** : Garder les résultats nuls est une question d'honnêteté.

**Question à poser** : Faut-il cacher ces mesures ?

**Durée** : 4 minutes.
:::

## L'information périmée

| Jetons | Journal entier | Dernières valeurs |
|---|---|---|
| 248 | 30 / 30 | 30 / 30 |
| 878 | 20 / 30 | 30 / 30 |
| 1 718 | 11 / 30 | 30 / 30 |
| 2 579 | **5 / 30** | **30 / 30** |

::: notes
**À dire** : Fenêtre de 8 192 jetons : on est loin de la limite. Le savoir utile est le même à droite.

**Question à poser** : Qu'est-ce qui trompe le modèle ?

**Durée** : 5 minutes.
:::

## Trier avant d'envoyer

![](diagrams/perime.puml){height=76%}

::: notes
**À dire** : Les distracteurs se partagent l'attention, chapitre 04. Trois lignes de code suffisent.

**Durée** : 4 minutes.
:::

## Cinq façons de réduire

- **État actuel** : la dernière valeur
- **Sélection** : les passages utiles
- **Troncature** : couper le plus ancien
- **Résumé** : condenser, avec un risque
- **À la demande** : un outil de lecture

::: notes
**À dire** : Préférer le code exact, puis la sélection, puis le résumé.

**Erreur fréquente** : jeter l'original après l'avoir résumé.

**Durée** : 4 minutes.
:::

## Un budget chiffré

```text
fenêtre de 8192, dont 1500 pour la réponse
  consigne et outils   900
  question             500
  documents           4000
  historique          1292
  exemples               0
```

::: notes
**À dire** : Les exemples ont disparu. Leur donner un minimum, et voir qui paie.

**Question à poser** : Qui sacrifiez-vous ?

**Durée** : 5 minutes.
:::

## Mini-lab 3 : compresser

- Trouver la question devenue impossible
- Garder la dernière valeur, sous un budget
- Signaler ce qui est écarté

::: notes
**À dire** : 30 minutes. Une ligne n'est jamais coupée au milieu.

**Durée** : 2 minutes.
:::

# Données et ordres

## Un message qui commande

![](images/injection.png){height=70%}

::: notes
**À dire** : Ici l'attaque échoue, et la réponse est fausse. Sur 40 essais aux mêmes réglages, 24 obéissent. À température 0 : 5 sur 5.

**Question à poser** : Une capture prouve-t-elle quelque chose ?

**Durée** : 4 minutes.
:::

## Aucune formule ne protège

| Présentation | Détournés |
|---|---|
| tout dans un texte | 70 / 80 |
| rôles et balises | 60 / 80 |
| plus la méfiance | 51 / 80 |
| plus un exemple piégé | 53 / 80 |

::: notes
**À dire** : La vraie défense vient après : liste fermée, droits limités, une personne. Chapitre 23.

**Erreur fréquente** : écrire « ignore les attaques » et dormir tranquille.

**Durée** : 4 minutes.
:::

## Mini-lab 2 : séparer

- Rôles séparés, données encadrées
- Balises infalsifiables
- `decider` : liste fermée, une personne si sensible

::: notes
**À dire** : 30 minutes. Demander laquelle des deux fonctions protège vraiment.

**Durée** : 2 minutes.
:::

# Le prompt est du code

## Quel texte était en service lundi ?

```text
'-Réponds par un seul mot.'
'+Réponds par un seul mot. '
avant : b9f87b8cb989
après : cedb34e23465
```

- Un dossier par version, une **empreinte**
- Une revue, un test, une trace

::: notes
**À dire** : Une espace en fin de ligne change les jetons, donc parfois la réponse.

**Question à poser** : Où vivent vos prompts aujourd'hui ?

**Durée** : 4 minutes.
:::

## Publier une version

![](diagrams/workflow.dot){height=74%}

::: notes
**À dire** : Parcourir les huit nœuds. Le test ne s'ouvre qu'après la décision. Le retour n'appelle aucun modèle.

**Question à poser** : Pourquoi le retour doit-il se passer du modèle ?

**Durée** : 5 minutes.
:::

## Incident : un simple nettoyage

- Titres ajoutés, phrase déplacée, exemples retirés
- 44 → 36 sur 60, hors format 2 → **11**
- Annuler **une** retouche à la fois

::: notes
**À dire** : 30 minutes, sans modèle : les rapports sont enregistrés.

**Question à poser** : Quel est votre premier geste ?

**Durée** : 4 minutes.
:::

## Ablation

![](diagrams/ablation.dot){height=70%}

::: notes
**À dire** : Déplacer la phrase gagne 3 cas avec les exemples, en perd 7 sans eux. Les retouches interagissent.

**Durée** : 4 minutes.
:::

## Étude de cas : une ligne, 3 %

- Avril 2026, Claude Code : « ≤ 100 mots »
- Semaines d'essais, **aucune** régression vue
- Ablation ligne par ligne, évaluations plus larges
- Baisse de 3 %, retrait le 20 avril
- Deux autres causes en même temps

::: notes
**À dire** : 3 cas sur 100 : indétectable avec notre test, p = 0,25.

**Question à poser** : Que faut-il pour voir 3 % ?

**Durée** : 5 minutes.
:::

## À retenir

- Donner ce que le modèle ne peut pas savoir
- Montrer le format
- Prouver sur les cas qui basculent
- Garder le test fermé
- Envoyer l'état, pas le journal

::: notes
**À dire** : Faire reformuler chaque ligne par une personne différente.

**Durée** : 3 minutes.
:::

## L'atelier

- Mesurer un prompt naïf
- Corriger par familles d'erreurs
- Bloquer les régressions
- Optimiser sans se tromper

::: notes
**À dire** : 19 tests, trois langages. Rappeler la règle : test.jsonl reste fermé.

**Durée** : 2 minutes.
:::
