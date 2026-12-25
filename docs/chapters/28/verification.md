Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quelle étape vient juste **avant** la livraison par paliers ? *(objectif : connaître)*

- A. Cadrer l'usage
- B. Évaluer, puis poser les gardes
- C. Moissonner les avis
- D. Changer de fournisseur

**2.** Quel objet fait partie de la version scellée ? *(objectif : connaître)*

- A. Le journal
- B. Les avis des utilisateurs
- C. L'index documentaire
- D. La clé d'API

**3.** Quelle différence avec le MLOps est la plus dangereuse au quotidien ? *(objectif : expliquer)*

- A. Les modèles sont plus gros
- B. Un changement de texte prend dix secondes, et ne ressemble pas à une livraison
- C. Il faut des cartes graphiques
- D. On n'a plus besoin de tests

**4.** Température zéro, même demande, deux réponses différentes. *(objectif : expliquer)*

- A. C'est impossible
- B. Le prompt a forcément changé
- C. C'est possible : les arrondis dépendent des demandes traitées ensemble
- D. Le modèle a été réentraîné entre les deux

**5.** Comment répartir les gens entre deux versions ? *(objectif : développer)*

- A. Au hasard, à chaque question
- B. Selon l'heure
- C. Les plus actifs d'abord
- D. Selon une empreinte fixe de la personne

**6.** Le canari passe de 10 % à 50 %. Que deviennent les personnes des 10 % ? *(objectif : développer)*

- A. Elles restent toutes dans la nouvelle version
- B. Elles sont tirées à nouveau
- C. Elles reviennent à l'ancienne
- D. La moitié change

**7.** Rejeu : demande identique, même nom de modèle, 17 réponses sur 20 différentes. *(objectif : diagnostiquer)*

- A. Notre index a changé
- B. Le comportement du fournisseur a changé
- C. Notre prompt a changé
- D. Les gens posent d'autres questions

**8.** Les jetons **lus** par question baissent d'un quart, sans livraison. *(objectif : diagnostiquer)*

- A. Le modèle est plus concis
- B. Le fournisseur a baissé ses prix
- C. Nous envoyons moins de passages : l'index ou la recherche
- D. C'est une bonne nouvelle

**9.** On ajoute dix cas au jeu d'évaluation. Comment comparer avec la version d'hier ? *(objectif : concevoir)*

- A. Repasser les deux versions sur le nouveau jeu
- B. Comparer les pourcentages
- C. Garder la note d'hier
- D. Diviser par le nombre de cas

**10.** Que faut-il garder pour rejouer une réponse d'un prompt qui contient la date du jour ? *(objectif : concevoir)*

- A. La réponse suffit
- B. La version, et la date telle qu'elle était dans la demande
- C. Le prompt, sans la date
- D. Une copie du serveur

# Questions ouvertes

**11.** (1,5 point) Citez trois différences entre MLOps et LLMOps, chacune avec une conséquence pratique.

**12.** (1,5 point) « Notre registre versionne les prompts, nous sommes tranquilles. » Que répondez-vous ?

**13.** (1,5 point) Votre canari retire une version après 20 questions : 8 échecs, contre 27 % d'habitude. Est-ce une bonne décision ? Que changez-vous ?

**14.** (1,5 point) Une garde refuse 2 % des questions normales. L'assistant reçoit 30 000 questions par jour, dont 15 malveillantes. Elle en arrête 12. Chiffrez, puis concluez.

# Exercice de code

**15.** (4 points) Écrivez `isoler(bonne, mauvaise, noter)`. *(objectif : développer)*

`bonne` et `mauvaise` sont deux dictionnaires qui ont les mêmes clés : pièce → contenu. `noter(version)` rend un nombre de réponses justes. Chaque appel coûte cher : n'appelez jamais `noter` deux fois pour la même version.

Rendez un couple `(verdict, pieces)` :

- `("identiques", [])` si aucune pièce ne diffère ;
- `("ailleurs", [])` si la mauvaise ne fait pas moins bien que la bonne ;
- `("coupables", pieces)` : les pièces qui, seules, font baisser la note de la bonne, de la plus grave à la moins grave ; à égalité, dans l'ordre du dictionnaire ;
- `("ensemble", pieces)` si aucune ne fait baisser la note seule : toutes les pièces qui diffèrent.

# Diagnostic

**16.** (3 points) Un assistant de support, un jeudi. *(objectif : diagnostiquer)*

```text
                          mercredi      jeudi
version                 a41c09e2f7d3  a41c09e2f7d3
modèle demandé             aria-pro      aria-pro
modèle qui a répondu  aria-pro-0611  aria-pro-1203
jetons lus / question          1 840         1 838
jetons écrits / question          92           214
réponses sans source             3 %          19 %
avis mauvais              11 sur 900    14 sur 910

rejeu de 20 demandes de mercredi : 20 demandes identiques, 20 réponses différentes
```

1. Quel levier a bougé ? Donnez **deux** preuves, et dites ce que prouvent les jetons lus.
2. Pourquoi les avis n'ont-ils presque rien montré ?
3. Que faites-vous dans l'heure ? Et dans la semaine ?

# Conception

**17.** (3 points) Une mairie ouvre un assistant qui répond aux habitants sur les démarches. Les fiches changent chaque semaine. Une réponse fausse peut faire perdre un droit. Un habitant doit pouvoir contester une réponse pendant un an. *(objectif : concevoir)*

1. Que contient une version ? Que contient le journal ? Combien de temps gardez-vous chacun ?
2. Une fiche est corrigée le lundi à 9 h. Décrivez son chemin jusqu'aux habitants, avec un contrôle à chaque étape.
3. Donnez trois signaux surveillés, leur seuil, et la personne prévenue.
