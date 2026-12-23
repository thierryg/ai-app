# Workflow : livraison continue du fil rouge

Le pipeline complet est dans `fil-rouge/livraison`. Il est expliqué tâche par tâche dans `docs/chapters/03/cours.md`, section « Workflow complet ».

```bash
cd examples/03/workflows/usine
./usine.sh demarrer
R=../../../../fil-rouge
./usine.sh pousser "Première livraison" $R/api $R/livraison ../../../../outils/faux-llm/faux_llm.py
./usine.sh etat
```

La commande `pousser` affiche le numéro du commit, à donner à `./usine.sh attendre`. L'application répond ensuite sur <http://127.0.0.1:8003>, et la forge sur <http://127.0.0.1:3003>.

## Changements à éprouver

Ajoutez un fichier à la fin de la commande `pousser` :

| Fichier | Ce qu'il change | Résultat attendu |
|---|---|---|
| `changements/1-sain.patch` | un champ de plus dans `/sante` | promotion après trois paliers |
| `changements/2-test-rouge.patch` | la question n'est plus nettoyée | arrêt à la tâche `controler` |
| `changements/3-delai-court.patch` | 0,25 s accordée au modèle | tests verts, puis retour arrière au palier 10 % |

`depart` contient le pipeline minimal de l'atelier.

Arrêtez l'usine après l'atelier : `./usine.sh arreter`, ou `./usine.sh detruire` pour tout effacer.
