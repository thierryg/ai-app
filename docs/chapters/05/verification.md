Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points. Calculatrice autorisée.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quel format donner à llama.cpp ou à Ollama ? *(objectif : connaître)*

- A. ONNX
- B. GGUF
- C. pickle
- D. CSV

**2.** Le TTFT passe de 0,1 à 1,1 seconde, le débit ne change pas, un seul client. Quelle cause est la plus probable ? *(objectif : diagnostiquer)*

- A. le prompt est devenu bien plus long
- B. la réponse est devenue plus longue
- C. des couches sont passées en mémoire vive
- D. le modèle a été quantifié

**3.** Une carte lit 100 Gio par seconde. Quel débit maximal attendre d'un modèle dense de 5 Gio, pour un seul client ? *(objectif : expliquer)*

- A. 5 jetons par seconde
- B. 20 jetons par seconde
- C. 100 jetons par seconde
- D. 500 jetons par seconde

**4.** Un serveur démarre avec `-c 32768 -np 8`, et une part égale pour chaque place. Quel contexte pour une conversation ? *(objectif : expliquer)*

- A. 32 768
- B. 8 192
- C. 4 096
- D. 262 144

**5.** Que garantit une quantification réussie sans aucun message d'erreur ? *(objectif : développer)*

- A. la même qualité
- B. une perte inférieure à 5 %
- C. que toutes les couches ont le format annoncé
- D. rien sur la qualité

**6.** Au-delà du point de rupture, que voit-on d'abord ? *(objectif : concevoir)*

- A. des erreurs 500
- B. un débit total qui s'effondre
- C. une attente qui explose, sans aucune erreur
- D. des réponses fausses

**7.** Quel réglage permet à un serveur de traiter plusieurs demandes en même temps sur une carte ? *(objectif : connaître)*

- A. la température
- B. le nombre de places
- C. la taille du vocabulaire
- D. le format du fichier

**8.** Vos mesures valent 4 120, 63, 62, 64 et 390 millisecondes. La médiane est : *(objectif : développer)*

- A. 64 ms
- B. 940 ms
- C. 63 ms
- D. 390 ms

**9.** Un modèle est réparti entre la carte et la mémoire vive. Son débit : *(objectif : expliquer)*

- A. est la moyenne des deux débits
- B. est celui de la carte
- C. chute, car les temps de chaque partie s'ajoutent
- D. ne change pas

**10.** La réponse d'un modèle quantifié est vide, et `finish_reason` vaut `length`. Première vérification : *(objectif : diagnostiquer)*

- A. la température de la carte
- B. le tokeniseur
- C. la version de Python
- D. les jetons consommés par la réflexion

# Questions ouvertes

**11.** Un modèle a 8 milliards de paramètres, 32 couches à cache, 8 têtes de clés et de valeurs, de dimension 128. Il est quantifié à 5 bits en moyenne, et son cache est en 16 bits. Estimez la mémoire pour 4 places de 8 192 jetons, hors tampons. *(2 points, objectif : expliquer)*

**12.** Pourquoi publier une médiane *et* une dispersion ? Donnez un cas où la médiane seule cache un vrai problème. *(2 points, objectif : développer)*

**13.** Un collègue annonce : « Notre serveur fait 285 jetons par seconde. » Quelles deux questions posez-vous avant de comparer ? *(1 point, objectif : développer)*

**14.** Pourquoi place-t-on les consignes fixes au début du prompt, et la question à la fin ? *(1 point, objectif : expliquer)*

# Exercice de code

**15.** Écrivez `mesures(evenements, debut, jetons)`. Le paramètre `evenements` est une liste de couples `(instant en secondes, texte)`, dans l'ordre. Certains textes sont vides. La fonction renvoie le TTFT en millisecondes et le débit, ou `None` à la place d'une valeur qui n'a pas de sens. *(4 points, objectif : développer)*

```text
mesures([(0.1, ""), (0.5, "Le"), (1.0, " serveur"), (1.5, "")], 0.0, 11)  →  (500.0, 20.0)
```

# Diagnostic

**16.** Une équipe remplace sa carte par une plus grande, puis passe le contexte de 8 192 à 131 072 jetons. Le débit tombe de 60 à 22 jetons par seconde. Aucune erreur. La carte affiche 1 Gio libre. *(3 points, objectif : diagnostiquer)*

Donnez l'hypothèse principale, deux vérifications, et une correction durable.

# Conception

**17.** Un service reçoit 3 600 demandes à l'heure de pointe. Chaque réponse fait 150 jetons. Une carte atteint 400 jetons par seconde au total avec 10 places, soit 40 par client. Le TTFT est de 0,25 seconde. Combien de cartes faut-il ? Justifiez par deux calculs, puis nommez un risque que votre note ne couvre pas. *(3 points, objectif : concevoir)*
