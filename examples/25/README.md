# Chapitre 25 : déploiement, CI/CD, Kubernetes et GPU

Un vrai cluster K3s, dans une machine virtuelle ordinaire. Il faut `/dev/kvm`, QEMU, `genisoimage`, `kubectl`, `git` et Docker, 6 Gio de mémoire libre et 6 Gio de disque. **Aucun droit d'administrateur**, aucun conteneur privilégié.

| Dossier | Contenu | Cluster nécessaire |
|---|---|---|
| `exemples-cours/` | la boucle, l'ordonnanceur, les sondes, l'échelle, la reprise, l'essai | non |
| `mini-labs/` | sondes et ressources, paquet Helm, réseau | non |
| `workflows/cluster/` | créer et détruire le cluster, déposer les images, servir le dépôt Git, tout reconstruire | il le crée |
| `workflows/livraison/` | contrôler le paquet, essayer, observer, promouvoir ou retirer | oui, sauf les tests |
| `incident/` | un pod attend, et rien n'est cassé | pour rejouer |
| `solution/` | un petit opérateur GitOps, en six langages | non pour les tests |
| `../../fil-rouge/deploiement/` | le paquet de la plateforme, Argo CD, sauvegarde et restauration | oui |

```bash
examples/25/workflows/cluster/plateforme.sh          # de rien à la plateforme qui répond, chaque étape chronométrée
export KUBECONFIG=~/.cache/cursus-k3s/kubeconfig
kubectl -n plateforme get pods
python3 examples/25/workflows/livraison/promouvoir.py 1.1.0
examples/25/workflows/cluster/cluster.sh detruire && examples/25/workflows/cluster/depot.sh arreter
```

Ports, tous sur `127.0.0.1` : 8150 (SSH), 8151 (API du cluster), 8152 (la plateforme), 8153 (Git).

**Trois choses à savoir.** Le dépôt Git de l'atelier n'a ni chiffrement ni mot de passe : il n'écoute que sur votre poste. La carte graphique de l'incident est déclarée, elle n'existe pas. Et le cluster n'a qu'un nœud : il n'est pas hautement disponible.
