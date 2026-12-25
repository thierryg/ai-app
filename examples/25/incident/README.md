# Un pod attend, et rien n'est cassé

> « On a changé de modèle il y a une heure. Le site marche, mais il répond toujours avec l'ancien modèle. Aucune erreur nulle part. »

Trente minutes.

1. Lisez `modele.yaml` et `traces.txt`. Ce sont de vraies sorties du cluster de l'atelier.
2. Écrivez votre hypothèse en une phrase. **Qui** tient la ressource manquante ?
3. Rejouez : `KUBECONFIG=~/.cache/cursus-k3s/kubeconfig ./jouer.sh`
4. Corrigez une copie du fichier, puis `./jouer.sh ma-version.yaml`. Combien de secondes ? Pourquoi autant ?
5. `./jouer.sh ranger`

**Ce qui est simulé.** Le cluster n'a pas de carte graphique. `jouer.sh` en déclare une sur le nœud. L'ordonnanceur et le contrôleur de Deployment sont les vrais, et leurs messages aussi.

La réponse est dans le cours, « Incident ».
