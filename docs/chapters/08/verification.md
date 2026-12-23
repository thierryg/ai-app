Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Que connaît le modèle d'un outil ? *(objectif : connaître)*

- A. son code source
- B. son nom, sa description et le schéma de ses arguments
- C. ses derniers résultats dans d'autres conversations
- D. les droits du compte qui l'exécute

**2.** Dans le format Chat Completions, `arguments` est : *(objectif : connaître)*

- A. un objet JSON déjà vérifié
- B. une liste de valeurs dans l'ordre
- C. une adresse
- D. une chaîne qui devrait contenir du JSON

**3.** Le modèle demande `supprimer_fichier`. Votre programme n'exécute rien. Le fichier : *(objectif : expliquer)*

- A. existe toujours
- B. est supprimé chez le fournisseur
- C. est marqué pour suppression
- D. est supprimé au prochain tour

**4.** La raison de fin vaut `length`, et les arguments sont du JSON valable. Vous : *(objectif : développer)*

- A. exécutez, puisque le JSON est valable
- B. exécutez seulement les lectures
- C. n'exécutez rien : la demande a pu être coupée
- D. ajoutez une accolade

**5.** `../../etc/passwd` respecte le schéma `string`. C'est un défaut : *(objectif : développer)*

- A. du modèle, qu'il faut changer
- B. de sens, à contrôler avec une liste fermée
- C. de JSON
- D. sans importance pour une lecture

**6.** Un agent fait 12 appels au même outil, avec 12 arguments différents. Quelle protection l'arrête ? *(objectif : développer)*

- A. la détection de répétition
- B. la validation du schéma
- C. le délai de l'outil
- D. la limite de tours

**7.** Le modèle choisit `lire_journal` pour savoir si un service tourne. Votre premier geste : *(objectif : diagnostiquer)*

- A. préciser dans chaque description ce que l'outil ne fait pas, puis mesurer
- B. supprimer `lire_journal`
- C. augmenter la température
- D. ajouter dix outils

**8.** Quel message aide le plus le modèle à se corriger ? *(objectif : diagnostiquer)*

- A. la pile d'appels complète
- B. « erreur 22 »
- C. « service inconnu. Services permis : web, base »
- D. une chaîne vide

**9.** Quel outil respecte le mieux le moindre privilège ? *(objectif : concevoir)*

- A. `executer_commande(texte)`
- B. `redemarrer_service(nom)`, avec une liste de trois services
- C. `administrer_serveur(action, cible)`
- D. `requete_sql(texte)`

**10.** Pourquoi enregistrer l'état « en cours » *avant* d'agir ? *(objectif : concevoir)*

- A. pour aller plus vite
- B. pour informer le modèle
- C. pour économiser des jetons
- D. pour qu'une coupure ne provoque pas une seconde action

# Questions ouvertes

**11.** Citez les éléments d'un contrat d'outil, puis écrivez celui de `espace_disque`, qui donne la place libre d'un point de montage. *(2 points, objectif : connaître)*

**12.** Un assistant crée des tickets. Après une coupure réseau, des tickets apparaissent en double. Expliquez la cause et proposez une correction. Qui fabrique la clé, et pourquoi ? *(2 points, objectif : développer)*

**13.** « Notre agent est sûr : le prompt lui interdit de supprimer. » Répondez en trois phrases. *(1 point, objectif : expliquer)*

**14.** Un outil rend une chaîne vide quand il ne trouve rien. Donnez deux conséquences possibles. *(1 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez `lire_arguments(texte)` pour l'outil `lire_journal`. Elle renvoie un dictionnaire valable, ou lève `ValueError`. Champs attendus, et eux seuls : `fichier`, présent dans l'ensemble `JOURNAUX`, et `lignes`, entier de 1 à 200. *(4 points, objectif : développer)*

```text
lire_arguments('{"fichier": "web.log", "lignes": 20}')    →  {"fichier": "web.log", "lignes": 20}
lire_arguments('{"fichier": "web.log", "lignes": true}')  →  ValueError
```

# Diagnostic

**16.** Voici le journal d'un agent. La réponse finale est fausse. *(3 points, objectif : diagnostiquer)*

```text
question : le paiement 881 est-il passé ?
tour 1   chercher_client(nom="881")      → {"erreur": "invalide"}
tour 2   chercher_client(nom="n° 881")   → {"erreur": "invalide"}
tour 3   chercher_commande(numero=881)   → []
réponse  « Le paiement 881 a échoué. »
```

Outils disponibles : `chercher_client` (« Cherche. »), `chercher_commande` (« Cherche. »), `etat_paiement` (« Paiement. »). Donnez trois défauts, et une correction pour chacun.

# Conception

**17.** Un assistant aide un service comptable. Il doit lire les factures, préparer des virements et envoyer des relances. Proposez une matrice d'au moins quatre outils : droit nécessaire, possibilité d'annuler, risque, contrôle. Nommez un outil que vous refusez de créer. *(3 points, objectif : concevoir)*
