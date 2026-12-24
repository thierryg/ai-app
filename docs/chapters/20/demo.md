# Objectif de la démonstration

Tuer un programme au milieu d'une réservation, et montrer que le voyage aboutit, sans chambre en double. Défaire ensuite trois étapes. Laisser enfin un voyage attendre un accord, éteindre tout, et reprendre.

# Préparation

- `cd examples/20/workflows/voyage`, puis `docker compose up -d --build --wait` : à faire la veille, les images se téléchargent.
- Trois fenêtres : l'interface `http://127.0.0.1:8132`, un terminal, `voyage.py` ouvert.
- Un raccourci : `t() { docker compose exec -T temporal temporal workflow "$@"; }`.

# Déroulé

**Partie 1, 45 minutes : on tue le processus, le workflow continue.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 8 min | exemple `02_journal.py` | deux lancements, le train n'est pas refait | le mécanisme, à nu, avant l'outil |
| 7 min | lancer `v-lyon`, ouvrir son histoire | `COMPLETED`, 276 € | serveur, ouvrier, file, histoire |
| 5 min | agence lente de 4 s sur l'hôtel, lancer `v-lyon-2` | le voyage s'arrête sur l'hôtel | *start-to-close* |
| 5 min | `docker compose kill -s KILL ouvrier`, puis `/etat` | un train, **aucun** hôtel, une activité en attente | qui sait encore que ce voyage existe ? |
| 10 min | `docker compose up -d ouvrier` | `réservé`, en quelques secondes | dans `/etat` : deux appels « hotels », **une** réservation |
| 10 min | lire l'histoire, événement par événement | `TIMED_OUT`, puis reprise | trois appels au modèle, pas six |

**Partie 2, 45 minutes : une compensation en trois étapes.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | dessiner la saga au tableau | trois actions, trois contraires | pourquoi l'ordre inverse |
| 10 min | carte refusée (402), lancer `v-lille` | `annulé`, plus rien de réservé | un seul appel au paiement : refus définitif |
| 10 min | banque muette, lancer `v-lille-2` | quatre paiements tentés, puis trois annulations | l'argent est parti, nous ne le savions pas |
| 10 min | exemple `04_saga.py` | il reste un paiement si l'on note après | déplacer une ligne change tout |
| 5 min | montrer `COMPLETED` sur un voyage annulé | vert | échec du métier, succès du workflow |

**Partie 3, 30 minutes : un workflow qui attend un humain trois jours.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lancer `v-rome`, demander `ou_en_est` | `attend l'accord` | 1 080 €, au-dessus du seuil |
| 8 min | arrêter les ouvriers, redémarrer le serveur | rien n'est perdu | l'attente est une ligne dans une base |
| 7 min | redémarrer, envoyer `decider` | `réservé` | le code reprend à la bonne ligne |
| 10 min | lancer `test_trois_jours.py` | trois jours en moins d'une seconde | une horloge que l'on avance : tester l'attente |

# Commandes

```bash
cd examples/20/workflows/voyage
docker compose up -d --build --wait
t() { docker compose exec -T temporal temporal workflow "$@"; }

curl -s http://127.0.0.1:8131/remise -d '{"lenteurs": {"hotels": 4}}'
t start --type Voyage --task-queue voyages --workflow-id v-lyon-2 --input '{"texte": "Réunion à Lyon, 2 nuits."}'
docker compose kill -s KILL ouvrier
curl -s http://127.0.0.1:8131/etat
docker compose up -d ouvrier
t result --workflow-id v-lyon-2

curl -s http://127.0.0.1:8131/remise -d '{"refus": {"paiements": 402}}'
curl -s http://127.0.0.1:8131/remise -d '{"muets": {"paiements": 9}}'

curl -s http://127.0.0.1:8131/remise -d '{}'
t start --type Voyage --task-queue voyages --workflow-id v-rome --input '{"texte": "Congrès à Rome, 4 nuits."}'
t query --workflow-id v-rome --name ou_en_est
docker compose stop ouvrier && docker compose restart temporal && docker compose up -d --wait
t signal --workflow-id v-rome --name decider --input '{"accord": true, "par": "ana"}'
docker compose down -v
```

`/remise` vide aussi le carnet de l'agence : appelez-la **avant** de lancer un voyage, jamais pendant.

# Solution de repli

Sans Docker, les exemples `01` à `06`, les mini-labs et l'incident ne demandent que Python. Le petit moteur de `moteur.py` montre l'arrêt et la reprise. Projetez la capture de l'interface pour la compensation.
