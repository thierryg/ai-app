Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Dans une API de discussion, qui conserve l'historique ? *(objectif : connaître)*

- A. le modèle, dans ses poids
- B. votre programme, qui le renvoie à chaque appel
- C. le protocole HTTP
- D. le tokeniseur

**2.** Le rôle `assistant` contient : *(objectif : connaître)*

- A. les consignes de l'application
- B. la question de la personne
- C. les réponses précédentes du modèle
- D. le résultat d'un outil

**3.** Un schéma impose un `enum` de trois valeurs. À chaque étape, le moteur : *(objectif : expliquer)*

- A. relit la réponse finale et la corrige
- B. interdit les jetons qui rendraient le texte non conforme
- C. baisse la température
- D. ajoute les trois valeurs au vocabulaire

**4.** La fiche respecte parfaitement le schéma. On peut affirmer que : *(objectif : expliquer)*

- A. les valeurs sont vraies
- B. les valeurs viennent du message
- C. les champs et les types sont corrects
- D. le modèle était sûr de lui

**5.** `finish_reason` vaut `length` pendant une extraction. Vous : *(objectif : diagnostiquer)*

- A. fermez les accolades manquantes, puis enregistrez
- B. jetez la réponse et revoyez la limite ou le message
- C. enregistrez les champs déjà lisibles
- D. baissez la température

**6.** Des « � » apparaissent de temps en temps dans un flux. La cause probable est : *(objectif : diagnostiquer)*

- A. une police manquante sur le serveur
- B. un modèle mal entraîné
- C. un quota dépassé
- D. un caractère coupé entre deux paquets, décodés séparément

**7.** Le flux se termine sans `[DONE]`, et sans exception. La réponse est : *(objectif : diagnostiquer)*

- A. incomplète, ou au moins suspecte
- B. complète, puisqu'il n'y a pas d'erreur
- C. vide
- D. mise en cache

**8.** Quand peut-on relancer automatiquement un appel en flux coupé ? *(objectif : développer)*

- A. toujours
- B. jamais
- C. tant que rien n'a été montré à la personne
- D. seulement la nuit

**9.** Le serveur répond 429 avec `Retry-After: 8`. Votre attente vaut : *(objectif : développer)*

- A. 8 secondes, plus une durée au hasard
- B. une durée au hasard entre 0 et 8 secondes
- C. 100 millisecondes
- D. exactement 8 secondes, pour tous les clients

**10.** Où traduire `end_turn` en « réponse complète » ? *(objectif : concevoir)*

- A. dans le domaine
- B. dans la page web
- C. dans la base de données
- D. dans l'adaptateur du fournisseur

# Questions ouvertes

**11.** Les valeurs permises sont `"oui"` et `"non"`. Le texte déjà écrit est `"`. Le modèle donne ces notes : `peut` 3, `non` 2, `oui` 1, `n` 0. Quels jetons sont interdits ? Quel jeton est choisi si l'on prend le plus probable, et avec quelle probabilité ? On donne e¹ ≈ 2,72 et e² ≈ 7,39. *(2 points, objectif : expliquer)*

**12.** Un collègue veut rendre le champ `telephone` obligatoire et de type `string`, « pour être sûr de l'avoir ». Que va-t-il se passer ? Que proposez-vous ? *(2 points, objectif : concevoir)*

**13.** Au format Messages, une réponse indique `input_tokens` 12, `cache_read_input_tokens` 900 et `cache_creation_input_tokens` 100. Combien de jetons ont été lus ? Quelle erreur commettrait un tableau de bord naïf ? *(1 point, objectif : connaître)*

**14.** Pourquoi attend-on le premier morceau du modèle avant d'envoyer un code 200 au navigateur ? *(1 point, objectif : développer)*

# Exercice de code

**15.** Écrivez `lignes(paquets)`. Le paramètre est une suite de blocs d'octets. La fonction renvoie la liste des lignes complètes, décodées en UTF-8, sans leur fin de ligne. Un reste sans fin de ligne est abandonné. *(4 points, objectif : développer)*

```text
lignes([b"caf\xc3", b"\xa9\nth", b"\xc3\xa9\r\nfin"])  →  ["café", "thé"]
```

# Diagnostic

**16.** Un service d'extraction a traité 1 000 messages cette nuit, sans une seule erreur dans les journaux. Au matin, 60 fiches ont un numéro de commande trop court. Extrait : *(3 points, objectif : diagnostiquer)*

```text
fin=complet  sortie=41  commande="FR-2026-00817"
fin=longueur sortie=48  commande="FR-2026-0"
fin=complet  sortie=39  commande="FR-2026-00122"
fin=longueur sortie=48  commande="FR-20"
```

Donnez la cause, expliquez pourquoi aucune erreur n'a été signalée, puis proposez deux corrections.

# Conception

**17.** Votre produit utilise un fournisseur A. La direction veut pouvoir passer à un fournisseur B en une journée. Décrivez les éléments à prévoir dans le code et dans les tests. Nommez un élément qui ne sera *pas* portable, même avec une bonne architecture. *(3 points, objectif : concevoir)*
