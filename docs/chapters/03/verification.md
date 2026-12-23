Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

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

**7.** À quoi sert l'inventaire des composants (SBOM) d'une image ? *(objectif : expliquer)*

- A. à accélérer la construction
- B. à chercher vite quelles images contiennent une bibliothèque vulnérable
- C. à chiffrer l'image
- D. à remplacer la signature

**8.** Laquelle de ces mesures DORA parle d'instabilité ? *(objectif : connaître)*

- A. le délai de livraison
- B. la fréquence de déploiement
- C. le taux d'échec des changements
- D. le nombre de lignes modifiées

**9.** La production refuse une image : `no signatures found`. La bonne réaction est : *(objectif : diagnostiquer)*

- A. chercher comment l'image est arrivée là sans passer par le pipeline
- B. désactiver la vérification le temps de livrer
- C. signer l'image à la main sur son poste
- D. relancer jusqu'à réussir

**10.** Le budget d'erreurs du mois est épuisé le 12. L'équipe devrait : *(objectif : concevoir)*

- A. changer l'objectif en silence
- B. arrêter le service
- C. ne rien changer
- D. ralentir les nouveautés et travailler la fiabilité

# Questions ouvertes

**11.** Expliquez la différence entre livraison continue et déploiement continu, puis donnez un cas où la première est préférable. *(2 points, objectif : connaître)*

**12.** Pourquoi signe-t-on l'image *après* les tests d'intégration ? Que prouverait une signature posée juste après la construction ? *(2 points, objectif : expliquer)*

**13.** Pourquoi une équipe qui livre plus souvent peut-elle avoir *moins* de pannes ? *(1 point, objectif : expliquer)*

**14.** Donnez un changement que le retour à l'image précédente ne répare pas, et une précaution. *(1 point, objectif : concevoir)*

# Exercice de code

**15.** Écrivez `ordre(taches)`. Le paramètre associe chaque tâche à la liste de celles qu'elle attend. La fonction renvoie une liste de *vagues* : chaque vague contient, triées, les tâches qui peuvent partir ensemble. Elle signale une erreur en présence d'un cycle. *(4 points, objectif : développer)*

```text
ordre({"a": [], "b": [], "c": ["a", "b"], "d": ["c"]})
→ [["a", "b"], ["c"], ["d"]]
```

# Diagnostic

**16.** Le pipeline est rouge. Sur le poste de l'auteur, le test passe. Relancé trois fois sur le serveur, il échoue trois fois. *(3 points, objectif : diagnostiquer)*

```text
FAIL: test_echeance
AssertionError: '31/03/2026' != '01/04/2026'
```

Le test vérifie une échéance fixée au 31 mars à 23 h, temps universel. Où se situe le défaut : code, test ou environnement ? Proposez une expérience d'une ligne pour le prouver, puis une correction durable.

# Conception

**17.** Une équipe veut livrer une version qui renomme la colonne `texte` en `question`. La base est partagée par les deux versions pendant le canari. Proposez la suite des livraisons et, pour chacune, dites si le retour arrière reste possible. *(3 points, objectif : concevoir)*
