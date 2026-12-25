# Objectif de la démonstration

Montrer en deux heures qu'une plateforme décrite se répare, se défend et renaît. Trois démonstrations, sur le même cluster.

# Préparation

- La veille : `examples/25/workflows/cluster/plateforme.sh`, pour télécharger les images. Le jour même, le cluster est prêt en deux minutes.
- Trois terminaux : le trafic, `kubectl get pods -w`, et les commandes.
- L'interface d'Argo CD, si l'on veut l'arbre des objets : `kubectl -n argocd port-forward svc/argocd-server 8154:443`.

```bash
export KUBECONFIG=~/.cache/cursus-k3s/kubeconfig
X=examples/25/workflows
```

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 45 min | **Un pod malade est remplacé** | | |
| 5 min | tuer un pod sous trafic | aucune question perdue | le Service ne connaît que les copies prêtes |
| 10 min | redémarrer la base | quelques secondes de 502, aucun redémarrage de l'API | vivant n'est pas prêt |
| 10 min | `03_sondes.py` | jusqu'à sept redémarrages pour rien | la mauvaise sonde |
| 10 min | demander une carte graphique absente | `Pending`, puis l'événement | lire la fin de `describe` |
| 10 min | déclarer la carte sur le nœud | le pod part aussitôt | personne n'a relancé quoi que ce soit |
| 45 min | **Une modification manuelle annulée** | | |
| 5 min | faire voter : cinq copies, qu'arrive-t-il ? | | prédire avant de voir |
| 10 min | `kubectl scale`, puis supprimer un Service | retour en une seconde environ | le cluster est un reflet |
| 10 min | la même chose par un commit | la modification reste | où est la vérité |
| 20 min | `promouvoir.py 1.1.0`, puis `1.2.0`, sous trafic | l'une entre, l'autre ressort | lire `git log` à la fin |
| 30 min | **Une restauration chronométrée** | | |
| 5 min | trafic, sauvegarde, puis `detruire` | tout s'arrête | noter l'heure au tableau |
| 5 min | `plateforme.sh` avec `SAUVEGARDE` | environ deux minutes et demie | commenter chaque ligne |
| 20 min | compter ce qui manque, calculer RPO et RTO | | et si nous n'avions pas prévenu ? |

# Commandes

```bash
python3 $X/cluster/trafic.py --secondes 60
kubectl -n plateforme delete pod "$(kubectl -n plateforme get pod -l app=api -o name | head -1 | cut -d/ -f2)"
kubectl -n plateforme delete pod base-0
kubectl -n plateforme scale deployment api --replicas=5; kubectl -n plateforme get deployment api -w
python3 $X/livraison/promouvoir.py 1.2.0
fil-rouge/deploiement/sauver.sh ~/sauvegardes
$X/cluster/cluster.sh detruire
SAUVEGARDE=$(ls ~/sauvegardes/*.dump | tail -1) $X/cluster/plateforme.sh
```

# Solution de repli

Sans `/dev/kvm`, ou si le réseau de la salle est coupé : les six exemples du cours et les mini-labs marchent sans cluster. Les sorties réelles sont dans le cours, et celles de l'incident dans `examples/25/incident/traces.txt`. Faites **prédire** chaque sortie avant de la montrer : l'exercice garde sa valeur.
