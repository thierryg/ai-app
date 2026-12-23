# Objectif de la démonstration

Montrer un commit qui traverse cinq contrôles, puis une version défectueuse que tous les contrôles acceptent et que la production refuse.

# Préparation

- Usine démarrée et une première livraison déjà faite : `./usine.sh demarrer`, puis `pousser`. La toute première dure environ trois minutes, à cause des téléchargements.
- Forge ouverte dans un navigateur, sur la page des exécutions, connexion faite.
- Un terminal pour les commandes, un second pour la boucle d'appels.
- Port 8003 libre.

# Déroulé

**Partie 1, 30 minutes : un commit traverse le pipeline.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lancer `01_pipeline.py` | 0,6 s, puis deux tâches sautées | le graphe et le chemin critique |
| 5 min | `pousser` avec `1-sain.patch` | cinq tâches s'allument | chacune part d'un conteneur vide |
| 10 min | lire `journal N 1`, puis `journal N 2` | l'empreinte passe de l'une à l'autre | construire une seule fois |
| 10 min | lire `journal N 4` | trois paliers, versions bleu et vert | comparer les p95 |

**Partie 2, 30 minutes : un échec, puis un retour arrière.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `pousser` avec `2-test-rouge.patch` | arrêt en quelques secondes | le contrôle le moins cher d'abord |
| 5 min | lancer dans le second terminal une boucle d'appels à `/sante` | des réponses régulières | elle doit survivre à la suite |
| 10 min | `pousser` avec `3-delai-court.patch` | tout est vert, sauf `deployer` | faire voter la salle avant le résultat |
| 5 min | lire le journal | `RETOUR ARRIÈRE au palier 10 %` | la candidate est plus rapide, car elle abandonne |
| 5 min | `arreter`, puis `docker ps` | plus aucun conteneur de l'usine | le conteneur privilégié ne reste pas allumé |

# Solution de repli

- **Usine indisponible** : commenter `examples/03/donnees/executions.json`, relevé de vraies exécutions, et les journaux du cours.
- **Conteneur privilégié refusé** : `01_pipeline.py`, `03_gitops.py` et `05_echantillon.py` montrent le mécanisme avec Python seul.
- **Machine lente** : baisser la variable `REQUETES` dans la tâche `deployer`.
