Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Quelle question distingue un framework d'une bibliothèque ? *(objectif : connaître)*

- A. est-il gratuit ?
- B. qui tient la boucle principale ?
- C. dans quel langage est-il écrit ?
- D. combien de modèles connaît-il ?

**2.** Dans LangGraph, que rend un nœud ? *(objectif : connaître)*

- A. le nom du nœud suivant
- B. une requête HTTP
- C. les changements à apporter à l'état
- D. tout l'état, obligatoirement

**3.** Dans Pydantic AI, à quoi sert `output_validator` ? *(objectif : connaître)*

- A. à vérifier un fait que le type ne peut pas exprimer
- B. à choisir le modèle
- C. à compter les jetons
- D. à écrire la consigne

**4.** Dans une équipe CrewAI séquentielle, comment le second agent connaît-il le travail du premier ? *(objectif : expliquer)*

- A. ils partagent un modèle, donc une mémoire
- B. il lui pose une question
- C. il lit la base de données du framework
- D. le texte du premier est copié dans sa requête

**5.** Où voit-on à coup sûr ce qu'un framework ajoute ? *(objectif : expliquer)*

- A. dans sa documentation
- B. dans la requête envoyée au modèle
- C. dans la réponse du modèle
- D. dans votre code

**6.** Un champ `messages: list`, sans réducteur, dans l'état. Que se passe-t-il ? *(objectif : diagnostiquer)*

- A. chaque nœud remplace les messages précédents
- B. LangGraph lève une erreur
- C. les messages sont ajoutés en double
- D. rien de particulier

**7.** Un programme LangGraph tombe au milieu d'un nœud. À la reprise : *(objectif : diagnostiquer)*

- A. il continue à la ligne suivante
- B. tout le graphe recommence
- C. ce nœud est rejoué en entier
- D. le nœud est sauté

**8.** Votre garde-fou lève une exception, mais les appels continuent. Cause la plus probable ? *(objectif : diagnostiquer)*

- A. le modèle ignore l'exception
- B. le budget est trop grand
- C. la température est trop haute
- D. le framework l'attrape et l'ignore

**9.** Où placer les règles du métier, pour pouvoir changer de framework ? *(objectif : développer)*

- A. dans la consigne
- B. dans un module qui n'importe aucun framework
- C. dans les décorateurs du framework
- D. dans les tests

**10.** Quand fixe-t-on les poids d'une grille de choix ? *(objectif : concevoir)*

- A. avant de donner les notes
- B. après, pour départager les ex æquo
- C. jamais, une moyenne suffit
- D. quand un favori se dégage

# Questions ouvertes

**11.** Donnez l'équivalent, dans deux frameworks de votre choix, de ces trois pièces du chapitre 13 : la boucle, le contrôle de fin, le budget de tours. *(1,5 point, objectif : connaître)*

**12.** Un agent CrewAI voit sa fin refusée, puis répare deux fois le même service. Expliquez pourquoi, en deux phrases. Quel risque pour un outil de paiement ? *(1,5 point, objectif : expliquer)*

**13.** « La sortie est validée par Pydantic, donc elle est juste. » Répondez, avec un exemple. *(1,5 point, objectif : expliquer)*

**14.** Citez trois mesures à prendre avant et après une mise à jour mineure d'un framework. *(1,5 point, objectif : diagnostiquer)*

# Exercice de code

**15.** Écrivez le cœur d'un petit moteur de graphe, sans framework : `executer(noeuds, aretes, etat, depart, maximum)`. `noeuds` associe un nom à une fonction, qui reçoit l'état et rend un dictionnaire de changements. `aretes` associe un nom au nom suivant, ou à une fonction de l'état qui le rend. Le nom `"fin"` arrête. Une liste est **ajoutée** à l'ancienne ; toute autre valeur la remplace. La fonction rend `(etat, chemin)`, où `chemin` est la liste des nœuds traversés. Au-delà de `maximum` nœuds, elle lève `RuntimeError`. L'état reçu n'est pas modifié. *(4 points, objectif : développer)*

# Diagnostic

**16.** Une équipe met à jour son framework le lundi. Le mardi, elle relève ceci. *(3 points, objectif : diagnostiquer)*

```text
                          vendredi            mardi
caractères, requête 1     1 240               3 910
champ « tools »           absent              présent, 4 outils
appels par mission        6                   1
outils exécutés           4                   0
erreurs dans le journal   0                   0
réponse finale            « C'est réparé. »   « Action: lire_etat … »
```

Que s'est-il passé ? Citez les deux lignes qui le prouvent. Pourquoi aucune alerte n'a-t-elle sonné ? Quelle alerte auriez-vous posée ?

# Conception

**17.** Un cabinet d'assurance veut un agent qui prépare des remboursements. Chaque paiement attend l'accord d'un gestionnaire, parfois deux jours. Le dossier final est un objet à douze champs. L'équipe compte deux développeurs. Proposez un choix, framework ou non, avec trois critères pondérés. Dites où placer l'accord humain, comment éviter un double paiement, et ce qui rendrait votre choix réversible. *(3 points, objectif : concevoir)*
