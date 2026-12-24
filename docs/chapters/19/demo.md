# Objectif de la démonstration

Construire un workflow n8n devant la salle, puis le casser. Suivre le même flux dans Node-RED, message par message. Montrer enfin qu'un workflow visuel se versionne et se déploie comme un programme.

# Préparation

- Réseau : `docker network create --subnet 10.214.4.0/28 cursus-inference`.
- `examples/19/workflows/n8n` : `docker compose up -d --build`, puis créez le compte local sur `http://127.0.0.1:8123`.
- Une plateforme à la fois. Construisez aussi l'image de Node-RED la veille.
- Terminal dans `examples/19/workflows`. Une copie de `n8n/documents.json` sous la main.

# Déroulé

**Partie 1, 45 minutes : construire un workflow n8n en direct.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | workflow neuf : Webhook, Répondre | une réponse vide | adresse d'essai, adresse de production |
| 10 min | ajouter Code « Contrôler », HTTP « Extraire » | quatre champs en JSON | ouvrir l'entrée et la sortie de chaque nœud |
| 8 min | ajouter IF, HTTP « Classer » | un dossier dans `/etat` | le chemin heureux tient en cinq cases |
| 7 min | `POST /remise` : deux pannes, puis renvoyer | échec, workflow rouge | l'expéditeur voit 500 |
| 8 min | activer *Retry On Fail*, puis la sortie d'erreur | la troisième tentative réussit | qui réessaie, combien de fois |
| 7 min | ouvrir le workflow complet, lancer les quinze tests | OK | de cinq cases à seize : le vrai métier |

**Partie 2, 45 minutes : le même flux dans Node-RED, message par message.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | arrêter n8n, démarrer Node-RED, `http://127.0.0.1:8124` | l'éditeur, **sans mot de passe** | pourquoi 127.0.0.1 |
| 10 min | poser des nœuds *debug* après chaque étape | les messages défilent à droite | un message par document |
| 10 min | envoyer cinq documents à la suite | cinq messages indépendants | comparer avec la liste de n8n |
| 10 min | panne du bureau, suivre `msg.essai` | 1, 2, 3, puis corbeille | la boucle est dessinée |
| 10 min | retirer le fil vers « Répondre » | la requête attend sans fin | aucun nœud ne répond : personne ne répond |

**Partie 3, 30 minutes : versionner et déployer un workflow visuel.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | déplacer trois cases, changer le seuil, exporter | un nouveau fichier | tout est dans l'export |
| 5 min | `diff` des deux fichiers | des dizaines de lignes | illisible |
| 5 min | exemple `06` | un nœud, une ligne | relire ce qui compte |
| 7 min | exemple `05` | essais et issue de chaque appel | la corbeille doit pouvoir échouer |
| 8 min | `docker compose down -v`, `up -d`, tests | OK, sur une base neuve | un déploiement se refait |

# Commandes

```bash
cd examples/19/workflows/n8n
docker compose up -d --build
curl -s http://127.0.0.1:8130/remise -d '{"pannes": {"dossiers": 2}}'
curl -s http://127.0.0.1:8123/webhook/documents -H "Content-Type: application/json" \
  -d '{"id": "d-1", "texte": "FACTURE. Fournisseur : Morel\nMontant : 84,50 €"}'
curl -s http://127.0.0.1:8130/etat
docker compose exec n8n n8n export:workflow --id=documents000001 --output=/tmp/export.json
cd ../../../..
python3 examples/19/exemples-cours/06_ce_qui_a_change.py
python3 examples/19/exemples-cours/05_auditer_un_export.py
```

# Solution de repli

Sans Docker, tout reste montrable : les six exemples, les mini-labs et l'incident ne demandent que Python. Projetez les deux captures de l'éditeur, puis lancez `python3 examples/19/incident/double.py`. Les images de n8n et de Node-RED pèsent 1,1 Go et 0,4 Go : téléchargez-les avant le cours.
