Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quel ordre est correct ? *(objectif : connaître)*

- A. découper, extraire, nettoyer, écrire
- B. extraire, nettoyer, contrôler, découper
- C. nettoyer, extraire, découper, contrôler
- D. contrôler, découper, extraire, nettoyer

**2.** Que garde la quarantaine ? *(objectif : connaître)*

- A. les documents les plus consultés
- B. les documents chiffrés
- C. les documents refusés, avec un motif
- D. les anciennes sauvegardes

**3.** Des fragments de 20 mots coupent 7 réponses sur 30. Un meilleur modèle : *(objectif : expliquer)*

- A. retrouvera ces réponses
- B. n'y changera rien
- C. recollera les fragments
- D. ignorera les coupures

**4.** À quoi sert le recouvrement entre fragments ? *(objectif : expliquer)*

- A. à garder entière une information placée à la limite
- B. à réduire la taille de la base
- C. à supprimer les doublons
- D. à corriger l'encodage

**5.** Un ouvrier doit écrire en base et acquitter un message. Il faut : *(objectif : développer)*

- A. acquitter, puis écrire
- B. écrire, puis acquitter, avec une écriture répétable
- C. ne jamais acquitter
- D. écrire deux fois

**6.** Pourquoi garder une trace d'un document supprimé ? *(objectif : développer)*

- A. pour accélérer la recherche
- B. pour économiser du disque
- C. pour pouvoir le relire
- D. pour refuser un vieux message arrivé en retard

**7.** Quel identifiant de fragment reste stable quand on ajoute une section au début ? *(objectif : développer)*

- A. le numéro d'ordre
- B. le numéro de ligne
- C. une empreinte de la source, du titre et du texte
- D. la date d'ingestion

**8.** Un texte affiche « prÃ©sence ». La cause : *(objectif : diagnostiquer)*

- A. de l'UTF-8 lu avec la table Windows-1252
- B. une erreur d'OCR
- C. deux colonnes mélangées
- D. un fichier tronqué

**9.** `pdftotext` rend zéro mot sans erreur. Le plus probable : *(objectif : diagnostiquer)*

- A. le PDF est chiffré
- B. la page est une image
- C. la langue est inconnue
- D. le disque est plein

**10.** Pourquoi inscrire la version de la chaîne dans chaque fragment ? *(objectif : concevoir)*

- A. pour l'afficher à l'utilisateur
- B. pour compresser les données
- C. pour trier les fragments par taille
- D. pour savoir lesquels refaire quand une règle change

# Questions ouvertes

**11.** Citez dans l'ordre les sept étapes d'une ingestion, avec un exemple de défaut arrêté par trois d'entre elles. *(1,5 point, objectif : connaître)*

**12.** Un tableau est coupé tous les 40 mots. Expliquez avec un exemple pourquoi la réponse devient introuvable, puis proposez deux remèdes différents. *(1,5 point, objectif : expliquer)*

**13.** A contient les bardeaux {a, b, c, d, e}, B contient {b, c, d, e, f}. Calculez l'indice de Jaccard. Avec un seuil de 0,8, sont-ils des quasi-doublons ? *(1,5 point, objectif : expliquer)*

**14.** Un outil d'OCR affiche 99 % de mots justes. Donnez deux raisons de ne pas s'en contenter. *(1,5 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `appliquer(base, message)`. `base` est un dictionnaire `{source: (version, texte)}`. Le message contient `source`, `version` et `texte`, qui vaut `None` pour une suppression. La fonction renvoie `True` si la base a changé. Un message rejoué ou ancien n'a aucun effet, même après une suppression. *(4 points, objectif : développer)*

# Diagnostic

**16.** Un utilisateur signale trois fragments. Pour chacun, nommez l'étape en cause (parsing, OCR ou nettoyage), un indice, et la réparation. *(3 points, objectif : diagnostiquer)*

```text
a) source contrat.pdf, extracteur ocr    « Le dé1ai est de l5 jours. »
b) source note.pdf, extracteur pdf       « Le budget Les équipes est voté sont réunies en mars. lundi. »
c) source guide.md, extracteur texte     « La procÃ©dure a changÃ©. »
```

# Conception

**17.** Une mairie veut rendre interrogeables 40 000 délibérations : un quart est numérisé, le reste est en PDF avec texte. Chaque semaine, 50 s'ajoutent et quelques-unes sont annulées. Proposez un pipeline : étapes, choix entre lot et flux, contrôles, lignage. Dites comment un citoyen peut vérifier une réponse, et comment une annulation se propage. *(3 points, objectif : concevoir)*
