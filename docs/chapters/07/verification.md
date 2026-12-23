Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Vous voulez une réponse d'un seul mot, toujours pris dans une liste. La technique la plus adaptée est : *(objectif : connaître)*

- A. demander un raisonnement étape par étape
- B. donner un rôle d'expert
- C. montrer quelques exemples au format voulu
- D. augmenter la température

**2.** Pour additionner 40 montants de façon fiable, vous choisissez : *(objectif : connaître)*

- A. un prompt plus insistant
- B. un outil de calcul
- C. des exemples d'additions
- D. un résumé des montants

**3.** Le *context engineering* consiste à : *(objectif : connaître)*

- A. choisir tous les jetons présentés au modèle à chaque appel
- B. entraîner le modèle sur vos documents
- C. agrandir la fenêtre du modèle
- D. traduire le prompt en anglais

**4.** Dans les mesures du chapitre, quel ajout a fait chuter le plus nettement les bonnes réponses ? *(objectif : expliquer)*

- A. des phrases sans rapport avec la question
- B. une liste de lignes semblables, avec une seule réponse possible
- C. un document placé au milieu
- D. d'anciennes valeurs, devenues fausses

**5.** Un distracteur nuit parce que : *(objectif : expliquer)*

- A. il dépasse toujours la fenêtre
- B. il ressemble à la bonne information et reçoit une part de l'attention
- C. il efface la consigne
- D. il augmente la température

**6.** Un cas de notation figure aussi dans les exemples du prompt. Le score : *(objectif : développer)*

- A. reste juste si l'exemple est bien étiqueté
- B. devient trop sévère
- C. est calculé plus lentement
- D. devient trop flatteur

**7.** Après cent essais, vous gardez le prompt le mieux noté. Son vrai score est probablement : *(objectif : développer)*

- A. plus bas que le score affiché
- B. égal au score affiché
- C. plus haut que le score affiché
- D. égal à 100 %

**8.** Un changement gagne 4 cas et en perd 0. Au seuil de 0,05 : *(objectif : développer)*

- A. le progrès est prouvé
- B. la perte est prouvée
- C. on ne peut pas conclure
- D. le jeu de cas est faux

**9.** Trois retouches ont été livrées ensemble, et la qualité baisse. Vous commencez par : *(objectif : diagnostiquer)*

- A. écrire une quatrième retouche
- B. changer de modèle
- C. demander à l'équipe de voter
- D. revenir en arrière, puis annuler une retouche à la fois

**10.** Quelle part de la fenêtre faut-il réserver en premier ? *(objectif : concevoir)*

- A. l'historique complet
- B. la réponse et les parties obligatoires
- C. tous les documents disponibles
- D. les exemples facultatifs

# Questions ouvertes

**11.** Une version gagne 7 cas et en perd 1. Calculez $p$ avec le test des signes. Concluez au seuil de 0,05. *(2 points, objectif : développer)*

**12.** Un assistant reçoit à chaque tour tout l'historique d'un ticket : quinze changements d'état, du plus ancien au plus récent. Il annonce parfois un ancien état. Expliquez pourquoi, puis proposez une correction sans modèle supplémentaire. *(2 points, objectif : expliquer)*

**13.** Citez une utilité réelle d'un rôle (« Tu es… ») et une promesse qu'il ne tient pas. *(1 point, objectif : connaître)*

**14.** Un modèle change de version, mais pas votre prompt. Que faites-vous avant de le mettre en service ? *(1 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `remplir(gabarit, valeurs)`. Elle remplace chaque `{{nom}}` par `valeurs["nom"]`. Une valeur insérée n'est jamais relue. Une variable absente de `valeurs` lève `KeyError`. *(4 points, objectif : développer)*

```text
remplir("{{a}} et {{b}}", {"a": "{{b}}", "b": "2"})  →  "{{b}} et 2"
```

# Diagnostic

**16.** Un prompt de tri a reçu deux modifications : `ton` (consigne plus polie) et `court` (deux exemples retirés). Voici quatre rapports sur les mêmes 60 cas : *(3 points, objectif : diagnostiquer)*

```text
aucune modification   51/60   hors format  1
ton                   50/60   hors format  2
court                 40/60   hors format 12
ton + court           39/60   hors format 13
```

Désignez la modification responsable et justifiez avec les chiffres. Dites pourquoi l'écart dû à `ton` ne permet pas de conclure. Proposez une règle qui aurait évité la mise en service.

# Conception

**17.** Un assistant dispose d'une fenêtre de 16 000 jetons. La réponse peut atteindre 2 000 jetons. Consigne et outils : 1 500. Question : 500 au plus. Il reste à répartir documents, historique et exemples. Proposez un budget chiffré, justifiez l'ordre de priorité, et dites ce que fait le programme quand l'historique dépasse sa part. *(3 points, objectif : concevoir)*
