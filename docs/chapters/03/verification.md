Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 1 point chacune.

**1.** Quel objet faut-il déployer ? *(objectif : développer)*

- A. l'étiquette `latest`
- B. l'empreinte de l'image testée
- C. une image reconstruite pour la production
- D. le dernier commit de la branche

**2.** Lequel de ces cas relève d'AIOps ? *(objectif : expliquer)*

- A. un agent envoie un courriel à la mauvaise personne
- B. un fournisseur change la version d'un modèle
- C. un modèle regroupe 200 alertes en une cause probable
- D. un modèle de ventes se dégrade

**3.** Un pipeline a trois tâches : A dure 4 minutes, B dure 3 minutes, C dure 2 minutes et attend A et B. Quelle est la durée minimale ? *(objectif : développer)*

- A. 5 minutes
- B. 6 minutes
- C. 7 minutes
- D. 9 minutes

**4.** Objectif : 99,9 % de réussite. Le service reçoit 2 000 000 de demandes par mois. Combien d'échecs sont permis ? *(objectif : connaître)*

- A. 200
- B. 2 000
- C. 20 000
- D. aucun

**5.** Dans quel cycle faut-il parfois *annuler des actions*, en plus de remettre la version d'avant ? *(objectif : connaître)*

- A. DevOps
- B. MLOps
- C. LLMOps
- D. AgentOps

**6.** Un canari de 20 requêtes ne montre aucun échec. Que peut-on conclure ? *(objectif : concevoir)*

- A. la version est saine
- B. moins de 1 % des demandes échouent
- C. un défaut fréquent est peu probable, un défaut rare reste possible
- D. rien du tout

# Questions ouvertes

**7.** Expliquez la différence entre livraison continue et déploiement continu, puis donnez un cas où la première est préférable. *(2 points, objectif : connaître)*

**8.** Pourquoi signe-t-on l'image *après* les tests d'intégration ? Que prouverait une signature posée juste après la construction ? *(2 points, objectif : expliquer)*

# Exercice de code

**9.** Écrivez `ordre(taches)`. Le paramètre associe chaque tâche à la liste de celles qu'elle attend. La fonction renvoie une liste de *vagues* : chaque vague contient, triées, les tâches qui peuvent partir ensemble. Elle signale une erreur en présence d'un cycle. *(4 points, objectif : développer)*

```text
ordre({"a": [], "b": [], "c": ["a", "b"], "d": ["c"]})
→ [["a", "b"], ["c"], ["d"]]
```

# Diagnostic

**10.** Le pipeline est rouge. Sur le poste de l'auteur, le test passe. Relancé trois fois sur le serveur, il échoue trois fois. *(3 points, objectif : diagnostiquer)*

```text
FAIL: test_echeance
AssertionError: '31/03/2026' != '01/04/2026'
```

Le test vérifie une échéance fixée au 31 mars à 23 h, temps universel. Où se situe le défaut : code, test ou environnement ? Proposez une expérience d'une ligne pour le prouver, puis une correction durable.

# Conception

**11.** Une équipe veut livrer une version qui renomme la colonne `texte` en `question`. La base est partagée par les deux versions pendant le canari. Proposez la suite des livraisons et, pour chacune, dites si le retour arrière reste possible. *(3 points, objectif : concevoir)*
