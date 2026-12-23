# Usine logicielle locale

Une forge Forgejo, un exécuteur et un Docker séparé, sur votre poste.

**À lire avant de démarrer.** Le service `moteur` est un conteneur **privilégié** : il garde des droits étendus sur le noyau de votre machine. Son démon tourne sans root et n'écoute que sur le réseau de l'atelier, sans chiffrement. Démarrez-le pour l'atelier, puis arrêtez-le.

| Besoin | Valeur |
|---|---|
| Ports sur votre poste | 3003 (forge) et 8003 (application), sur 127.0.0.1 seulement |
| Réseau | 10.214.3.0/28 |
| Disque | environ 2 Go |
| Secrets | `~/.local/state/cursus-usine`, hors du dépôt, lisibles par vous seul |

Le premier démarrage construit l'image des tâches, `docker/ci/Dockerfile` : comptez une à deux minutes. Les suivants prennent une dizaine de secondes.
