Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. Calculatrice autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quel est le rôle d'un alias de modèle ? *(objectif : connaître)*

- A. chiffrer les échanges
- B. changer de modèle sans modifier les applications
- C. accélérer le modèle
- D. réduire le nombre de jetons

**2.** Laquelle n'est *pas* une fonction habituelle d'une gateway ? *(objectif : connaître)*

- A. entraîner un modèle
- B. compter les coûts par équipe
- C. se replier sur un autre fournisseur
- D. limiter le nombre de requêtes

**3.** Un modèle coûte 3 $ par million de jetons lus. Lire 2 000 jetons coûte : *(objectif : expliquer)*

- A. 0,6 $
- B. 0,06 $
- C. 0,006 $
- D. 6 $

**4.** Pourquoi une conversation de 40 tours coûte-t-elle plus de deux fois une conversation de 20 tours ? *(objectif : expliquer)*

- A. le modèle ralentit
- B. les prix augmentent avec l'heure
- C. la température monte
- D. tout l'historique est relu à chaque tour

**5.** Dix requêtes simultanées dépassent un budget pourtant vérifié. La correction : *(objectif : développer)*

- A. vérifier deux fois
- B. réserver le pire prix avant l'appel
- C. augmenter le budget
- D. ralentir le modèle

**6.** Le fournisseur répond 400. La gateway : *(objectif : développer)*

- A. rend l'erreur au client, sans repli
- B. essaie le secours
- C. met le fournisseur au repos
- D. facture la réservation

**7.** Un flux s'arrête après la moitié de la réponse. La gateway : *(objectif : développer)*

- A. recommence en silence chez le secours
- B. facture zéro
- C. laisse la coupure visible et facture au moins une estimation
- D. renvoie un code 503

**8.** Le trafic est stable et la facture triple. Vous regardez d'abord : *(objectif : diagnostiquer)*

- A. la météo du centre de données
- B. le nombre d'équipes
- C. la version de la gateway
- D. la part lue en cache et les jetons écrits, par équipe

**9.** LiteLLM a un `fallbacks` correct, mais une équipe voit la panne. Cause probable : *(objectif : diagnostiquer)*

- A. l'équipe n'a pas droit au modèle de secours
- B. la base est pleine
- C. le cache est trop long
- D. le prompt est trop court

**10.** Quand un modèle local est-il le plus rentable ? *(objectif : concevoir)*

- A. toujours, car il est gratuit
- B. avec un trafic faible et irrégulier
- C. à qualité égale, avec une machine bien occupée
- D. quand il remplace le modèle distant le moins cher

# Questions ouvertes

**11.** Dessinez une gateway entre deux applications et deux fournisseurs. Placez-y : clés, budget, cache, repli, journal. *(1,5 point, objectif : connaître)*

**12.** Une requête lit 6 000 jetons, dont 5 000 en cache, et en écrit 300. Prix par million : 2 $ lu, 0,10 $ en cache, 10 $ écrit. Calculez son coût, puis celui de 10 000 requêtes. Combien sans cache ? *(2 points, objectif : expliquer)*

**13.** Donnez deux raisons de ne pas renvoyer un code 429 pour un budget épuisé. *(1 point, objectif : développer)*

**14.** « Le routage a réduit nos coûts de 40 %. » Quelles sont vos trois premières questions ? *(1,5 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `essayer(cibles, appeler)`. `appeler(cible)` renvoie `(code, texte)` ou lève `OSError`. La fonction renvoie `(cible, code, texte)` du premier résultat exploitable. Elle se replie sur 429, 5xx et `OSError`. Elle rend un autre 4xx sans repli. Si tout échoue, elle lève `RuntimeError`. *(4 points, objectif : développer)*

# Diagnostic

**16.** Extrait d'un journal, coûts moyens par requête, en millièmes de dollar. *(3 points, objectif : diagnostiquer)*

```text
semaine  équipe   requêtes  lus    en cache  écrits  tentatives  coût
41       chat       9 000   4 000   3 600     200       1,0       3,2
42       chat       9 100   4 000   3 600     640       1,0       7,6
41       résumé       800   9 000       0     400       1,0      22,0
42       résumé       790   9 000       0     400       1,9      22,0
```

Quelle équipe explique la hausse de la facture, et par quel compteur ? Donnez une cause possible et une vérification. Puis expliquez pourquoi la ligne « résumé » de la semaine 42 mérite aussi une enquête.

# Conception

**17.** Une clinique traite 60 000 comptes rendus par mois. Chacun lit 5 000 jetons et en écrit 500. Le modèle distant coûte 2 $ et 10 $ par million. Une machine locale coûterait 900 $ par mois, exploitation comprise. Calculez le seuil. Recommandez une solution en citant deux hypothèses à vérifier et un critère qui n'est pas le prix. *(3 points, objectif : concevoir)*
