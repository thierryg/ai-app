Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quelle méthode apprend à partir de paires « celle-ci plutôt que celle-là » ? *(objectif : connaître)*

- A. SFT
- B. DPO
- C. Distillation
- D. Quantification

**2.** Que fait la distillation ? *(objectif : connaître)*

- A. Elle range les poids sur quatre bits
- B. Elle retire les données personnelles
- C. Un petit modèle apprend des réponses d'un grand
- D. Elle fond un adaptateur dans le modèle

**3.** Une matrice de 1 000 × 1 000. LoRA de rang 4. Combien de nombres appris ? *(objectif : expliquer)*

- A. 4 000
- B. 8 000
- C. 16 000
- D. 1 000 000

**4.** Pourquoi la matrice B commence-t-elle à zéro ? *(objectif : expliquer)*

- A. Pour gagner de la mémoire
- B. Pour que le modèle, au départ, soit exactement celui d'origine
- C. Parce que A est nulle aussi
- D. Pour aller plus vite

**5.** Dans une conversation d'entraînement, sur quoi calcule-t-on la perte ? *(objectif : développer)*

- A. Sur tout le texte
- B. Sur la consigne
- C. Sur la question
- D. Sur la réponse, jeton de fin compris

**6.** 600 lignes, cinq tournures par code. Comment couper en deux jeux ? *(objectif : développer)*

- A. Au hasard, ligne par ligne
- B. Les 500 premières d'un côté
- C. Par tournure : chacune d'un seul côté
- D. Inutile, il y a peu de lignes

**7.** La perte d'entraînement baisse encore, la validation remonte. *(objectif : diagnostiquer)*

- A. Surapprentissage : garder le modèle du minimum
- B. Sous-apprentissage : continuer
- C. Pas d'apprentissage trop petit
- D. Tout va bien

**8.** Le modèle adapté remplit les fiches, mais ne sait plus la capitale du Japon. *(objectif : diagnostiquer)*

- A. Le fichier est abîmé
- B. Il a oublié : rien, à l'entraînement, ne lui rappelait ses autres savoirs
- C. Il faut augmenter le rang
- D. La température est trop haute

**9.** Les prix du catalogue changent chaque jour. *(objectif : concevoir)*

- A. Réentraîner chaque nuit
- B. DPO
- C. Les mettre dans la consigne système, une fois pour toutes
- D. Aller les chercher au moment de la question

**10.** « Urgence haute si le nom de la machine commence par prod- ». *(objectif : concevoir)*

- A. Une ligne de code
- B. Mille exemples
- C. Un RAG
- D. Un modèle plus grand

# Questions ouvertes

**11.** (1,5 point) « Adaptons le modèle sur notre documentation, il connaîtra nos procédures. » Répondez à cette proposition, sans jargon.

**12.** (1,5 point) Calculez les nombres appris par LoRA, de rang 16, sur deux matrices : 2 048 × 2 048 et 2 048 × 8 192. Comparez au total. À quoi sert, ensuite, de « fondre » l'adaptateur ? Que perd-on ?

**13.** (1,5 point) Dans un entraînement DPO, la marge monte. Pourquoi cela ne prouve-t-il pas que la réponse choisie est devenue plus probable ? Que regardez-vous en plus ?

**14.** (1,5 point) Vous faites écrire 5 000 exemples par un grand modèle. Citez trois risques, et un contrôle pour chacun.

# Exercice de code

**15.** (4 points) Écrivez `preparer(exemples, interdits, maximum)`. *(objectif : développer)*

`exemples` est une liste de couples `(question, reponse)`. Rendez `(gardes, refus)` : la liste des couples gardés, dans l'ordre, et un dictionnaire raison → nombre. Pour chaque couple, le premier défaut compte, dans cet ordre :

- `vide` : la question ou la réponse ne contient que des espaces ;
- `fuite` : la question est dans `interdits`, une liste de questions du test ;
- `contradiction` : la même question a déjà été **gardée** avec une autre réponse ;
- `doublon` : le même couple a déjà été gardé ;
- `trop` : `maximum` couples ont déjà été gardés avec cette réponse.

Deux questions sont « la même » si elles ne diffèrent que par les majuscules, et par le nombre d'espaces entre les mots ou autour. Les couples gardés sont rendus tels quels.

# Diagnostic

**16.** (3 points) Un assistant de support a été adapté sur 4 000 tickets. *(objectif : diagnostiquer)*

```text
lot        500    1000    1500    2000
entraînement 0.91   0.42    0.17    0.06
validation   0.93   0.45    0.19    0.07

test (tickets du mois suivant)     22 % de bonnes réponses, contre 41 % avant adaptation
« Bonjour, qui es-tu ? »           → « Bonjour Mme Lenoir, votre colis est parti le 12. »

préparation : 4 000 tickets, tirés au hasard, 90 % entraînement et 10 % validation
              beaucoup de clients écrivent trois ou quatre fois pour la même affaire
```

1. Les deux courbes sont superbes. Pourquoi mentent-elles ?
2. Que révèle la réponse à « qui es-tu ? » ? Citez deux problèmes distincts, dont un ne concerne pas la qualité.
3. Donnez l'ordre de vos trois premières actions.

# Conception

**17.** (3 points) Cinq besoins. Pour chacun, choisissez **code, consigne, RAG ou adaptation**, et justifiez en une phrase. *(objectif : concevoir)*

1. Répondre aux questions sur le règlement intérieur, qui change deux fois par an.
2. Vérifier qu'un IBAN est bien formé.
3. Classer 30 millions de messages par an dans 40 catégories maison, sur des machines sans accès à Internet. 20 000 messages déjà classés.
4. Résumer le compte rendu de la réunion du lundi, pour douze personnes.
5. Faire écrire les réponses dans le ton de la maison ; six exemples placés dans la consigne donnent déjà un bon résultat.

Puis : pour le besoin 3, écrivez les **trois mesures** qui doivent être franchies avant la mise en service.
