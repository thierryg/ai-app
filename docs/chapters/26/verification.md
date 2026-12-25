Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. La documentation est autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Que faut-il garder pour refaire un modèle ? *(objectif : connaître)*

- A. Le fichier du modèle suffit
- B. Le code et le fichier du modèle
- C. Le code, les données et les réglages
- D. Le carnet, tel qu'il est

**2.** À quoi sert un registre de modèles ? *(objectif : connaître)*

- A. À dire quelle version sert, d'où elle vient et qui l'a décidé
- B. À entraîner plus vite
- C. À stocker les données d'entraînement
- D. À remplacer Git

**3.** Les entrées se ressemblent, les réponses sont devenues fausses. *(objectif : expliquer)*

- A. Dérive des données
- B. Dérive du concept
- C. Fuite de données
- D. Décalage entre entraînement et service

**4.** Vingt variables, un test par jour à 5 %, rien ne change. *(objectif : expliquer)*

- A. Aucune alerte
- B. Une alerte par an environ
- C. Vingt alertes par jour
- D. Une alerte par jour environ

**5.** 1 % des transactions sont frauduleuses. Un modèle a « 99 % de réponses justes ». *(objectif : expliquer)*

- A. Il est excellent
- B. Il trouve 99 % des fraudes
- C. Ne rien signaler en ferait autant
- D. Il faut plus de données

**6.** L'étiquette regarde 14 jours devant elle. Quel trou entre entraînement et test ? *(objectif : développer)*

- A. Aucun, si l'on coupe dans le temps
- B. 14 jours
- C. Un jour
- D. 14 % des données

**7.** Où choisir le seuil d'alerte ? *(objectif : développer)*

- A. En validation, d'après le coût des erreurs
- B. Sur le test, pour qu'il soit exact
- C. Toujours à 0,5
- D. En production, au ressenti

**8.** La note de validation est de 1,00. Que faites-vous d'abord ? *(objectif : diagnostiquer)*

- A. Mettre en production
- B. Ajouter des arbres
- C. Réduire le jeu de test
- D. Chercher une variable qui connaît la réponse

**9.** Le service refuse soudain toutes les demandes : unité inattendue. *(objectif : concevoir)*

- A. Réentraîner avec la nouvelle unité
- B. Désactiver le contrôle
- C. Réparer la mesure à la source
- D. Baisser le seuil d'alerte

**10.** Pourquoi garder la règle de trois à côté du modèle ? *(objectif : concevoir)*

- A. Par nostalgie
- B. Elle n'a rien appris, donc le changement la trompe moins : c'est un repli
- C. Elle est toujours meilleure
- D. Elle remplace la surveillance

# Questions ouvertes

**11.** (1,5 point) Expliquez à une directrice pourquoi un modèle « s'use », alors que son fichier n'a pas changé. Prenez un exemple de son métier : la vente en magasin.

**12.** (1,5 point) « On compare sur le même jeu de test, et le nouveau gagne : 305 contre 298. » Posez trois questions avant d'applaudir.

**13.** (1,5 point) Votre modèle signale les clients qui vont partir. L'équipe commerciale les appelle, et beaucoup restent. Que va apprendre le prochain modèle ? Que proposez-vous ?

**14.** (1,5 point) Promouvoir le modèle, ou promouvoir le code ? Donnez un cas où la seconde solution est la seule possible, et ce qu'elle exige en plus.

# Exercice de code

**15.** (4 points) Écrivez `decouper(lignes, plis, horizon)`. *(objectif : développer)*

`lignes` est une liste de dictionnaires, dans le désordre, avec au moins la clé `jour`, un entier. Rendez une liste de `plis` couples `(entrainement, jugement)`, deux listes de lignes.

- Les jours distincts, triés, sont partagés en `plis + 1` blocs de même taille. Les jours en trop, s'il y en a, vont dans le **premier** bloc.
- Le pli numéro k est jugé sur le bloc k + 1.
- Il apprend sur **toutes** les lignes antérieures dont l'étiquette, qui regarde `horizon` jours devant elle, était entièrement connue avant le premier jour jugé.
- Un pli dont l'entraînement serait vide, ou trop peu de jours pour faire les blocs : `ValueError`.

# Diagnostic

**16.** (3 points) Un modèle prévoit les retards de livraison. Constat du lundi : *(objectif : diagnostiquer)*

```text
contrat    12 040 acceptées sur 12 051, refus {'champ': 11}
entrées    PSI : distance 0.03, poids 0.04, heure_depart 0.41, transporteur 0.02
résultats  (livraisons d'il y a 3 à 10 jours)
           rappel 0.81    route 0.84 (412)   velo 0.79 (96)   point_relais 0.77 (38)

une même demande, variable par variable
                 servie     recalculée par l'entraînement
distance          12.40              12.40
poids              1.10               1.10
heure_depart       7.00               9.00
transporteur       velo               velo

journal des changements
   samedi : le service passe dans un nouveau conteneur, « image plus petite »
   entraînement : rien
```

1. Dérive des données, dérive du concept, ou autre chose ? Citez la ligne décisive.
2. Quelle est la cause la plus probable ? Proposez un contrôle qui prend une minute.
3. Les résultats sont encore bons : pourquoi ne pas s'y fier ? Faut-il réentraîner ?

# Conception

**17.** (3 points) Une régie de l'eau veut prévoir les fuites de canalisation, pour envoyer ses équipes. 400 fuites connues en dix ans, découvertes en moyenne trois mois après leur début. Trois équipes de terrain. Écrivez la politique de vie du modèle, sur une page : question et coût, premier repère sans apprentissage, découpage, surveillance, déclencheurs, contrôles, décision, repli. Dites ce que la surveillance ne pourra **pas** voir à temps. *(objectif : concevoir)*
