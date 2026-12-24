Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quelle variante cherche dans des résumés de plus en plus généraux ? *(objectif : connaître)*

- A. CRAG
- B. RAPTOR
- C. parent-enfant
- D. RAG hybride

**2.** Que fait un RAG correctif (CRAG) avant de répondre ? *(objectif : connaître)*

- A. il corrige l'orthographe de la question
- B. il entraîne à nouveau le modèle
- C. il juge les passages trouvés
- D. il traduit les documents

**3.** Le bon passage est transmis, mais la réponse est fausse. Où est la panne ? *(objectif : expliquer)*

- A. dans la génération
- B. dans l'index
- C. dans le découpage
- D. dans le corpus

**4.** Pourquoi une question double réussit-elle mal avec une seule recherche dense ? *(objectif : expliquer)*

- A. elle dépasse la longueur permise
- B. les vecteurs ne savent pas lire « et »
- C. le modèle refuse les questions doubles
- D. son vecteur tombe entre les deux sujets

**5.** Un programme vérifie qu'un extrait cité figure mot pour mot dans le passage. Que garantit-il ? *(objectif : développer)*

- A. que la réponse est juste
- B. que l'extrait existe à cet endroit
- C. que le document est à jour
- D. que la question est comprise

**6.** « Et on les garde longtemps ? » Quelle étape rend cette question cherchable ? *(objectif : développer)*

- A. le reranking
- B. le parent-enfant
- C. la réécriture avec la conversation
- D. la quantification

**7.** Le taux de bonnes réponses baisse après un changement. Quelle mesure regarder en premier ? *(objectif : diagnostiquer)*

- A. la preuve est-elle encore dans les passages transmis ?
- B. la température du modèle
- C. le nombre de jetons écrits
- D. la taille de l'index

**8.** L'assistant répond avec assurance à une question absente du corpus. Premier remède : *(objectif : diagnostiquer)*

- A. augmenter le nombre de passages
- B. exiger un extrait vérifiable, sinon répondre « absent »
- C. passer à un graphe
- D. mettre la température à zéro

**9.** « Combien de claviers sont livrés en moins de quatre jours ? » Meilleure architecture : *(objectif : concevoir)*

- A. un RAG avec cinquante passages
- B. un arbre de résumés
- C. un reranker plus gros
- D. une requête sur le tableau du catalogue

**10.** Quand un graphe de connaissances mérite-t-il son coût ? *(objectif : concevoir)*

- A. dès que l'on dépasse mille documents
- B. quand les questions portent sur une référence exacte
- C. quand les réponses suivent des liens entre plusieurs documents
- D. toujours, il remplace les vecteurs

# Questions ouvertes

**11.** Associez à chaque problème une variante de RAG : une vue d'ensemble de tout le corpus ; un passage trouvé, mais trop court pour être compris ; des passages souvent hors sujet. *(1,5 point, objectif : connaître)*

**12.** Citez les quatre endroits où une erreur de RAG peut naître, dans l'ordre du trajet, avec le test qui innocente chacun. *(2 points, objectif : expliquer)*

**13.** Deux recherches rendent A, B, C et D, A, E. Donnez les trois passages retenus à tour de rôle. Quel passage manquerait avec « la première liste, puis la seconde » ? *(1 point, objectif : développer)*

**14.** Un collègue écrit : « 95 % de nos réponses ont une citation, donc 95 % sont justes. » Donnez deux raisons pour lesquelles c'est faux. *(1,5 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `controler(reponse, passages)`. `reponse` vaut `{"texte": "…", "citations": [{"passage": 1, "extrait": "…"}]}`, et `passages` est une liste de textes, numérotés à partir de 1. La fonction rend le texte et la liste des citations vraies. Une citation est vraie si son extrait, non vide, figure dans le passage annoncé, sans tenir compte de la casse ni des espaces multiples. Si aucune n'est vraie, la fonction rend `("Je n'ai pas trouvé.", [])`. *(4 points, objectif : développer)*

# Diagnostic

**16.** Trois réponses fausses, trois relevés. Pour chacune, nommez l'étape fautive, la preuve, et le premier remède. *(3 points, objectif : diagnostiquer)*

```text
a) « Délai du SW-4632-C ? »         réponse : 2 jours (attendu : 3)
   passage 1 : « … SW-4631-C … 2 jours. Commutateur 48 ports, référence SW-4632-C. Ce modèle relie les »
b) « Et la P3 ? »                   réponse : absent (attendu : 2 jours)
   recherche envoyée : « Et la P3 ? »     conversation : « Quel est le délai d'une alerte P1 ? »
c) « Prime de télétravail ? »       réponse : 280 euros (attendu : absent)
   passage 1 : « Chaque semaine d'astreinte donne droit à une prime de 280 euros. »
```

# Conception

**17.** Une mutuelle veut un assistant pour ses 200 conseillers : 4 000 pages de contrats, mises à jour chaque mois, un tableau des remboursements par acte, et des contrats réservés à certaines agences. Une réponse fausse peut coûter cher. Proposez : l'architecture, ce qui ne passe pas par le RAG, les contrôles avant d'afficher une réponse, les mesures avant la mise en service, et ce que voit le conseiller quand l'information manque. *(3 points, objectif : concevoir)*
