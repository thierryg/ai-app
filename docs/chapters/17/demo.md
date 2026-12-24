# Objectif de la démonstration

Voir une information se perdre, puis une équipe bien organisée la garder. Voir deux agents de langages différents travailler sans se connaître. Et voir un calcul s'arrêter pour de bon.

# Préparation

- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 6 --kv-unified --reasoning-budget 0`.
- Dossier `examples/17/workflows/equipe` : `docker compose up -d --build`.
- Page ouverte sur `http://127.0.0.1:8119`, et un terminal à la racine du dépôt.
- Une enquête lancée une fois avant le cours : elle dure une à deux minutes.

# Déroulé

**Partie 1, 30 minutes : un superviseur délègue et rassemble.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | exemple `01` | l'agent seul explose, l'équipe non | qui relit quoi |
| 5 min | exemple `03`, en cachant la dernière ligne | la base sera redémarrée | qui est le fautif ? |
| 10 min | page : lancer l'enquête | six tâches, puis une réponse | le plan, les lectures, la synthèse |
| 5 min | ouvrir `donnees/nuits.json`, nuit 4, journal de `courriel` | une panne à 02:21:32 | « aucun autre service » était faux |
| 5 min | la salle propose un remède | croiser les rapports | complet ne veut pas dire juste |

**Partie 2, 30 minutes : deux agents de langages différents dialoguent en A2A.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lire deux cartes, Python et Node.js | mêmes champs | le langage n'apparaît nulle part |
| 5 min | exemple `04` | une question, une réponse, un refus | la vie d'une tâche |
| 10 min | `docker compose stop lecteur-node`, nouvelle enquête | `secours-go` prend le relais | une carte absente n'arrête rien |
| 5 min | lancer, puis « Annuler » avec `nvidia-smi` visible | l'activité tombe | annuler, c'est couper |
| 5 min | `incident/renvois.py` | 40 tâches, 0 échec | tout est vert, et rien n'avance |

Le modèle peut manquer une autre panne sur votre machine. Vérifiez avec `nuits.json` avant de commenter.

# Commandes

```bash
python3 examples/17/exemples-cours/01_la_conversation_grossit.py
python3 examples/17/exemples-cours/03_message_fautif.py
python3 examples/17/exemples-cours/04_une_tache_a2a.py
cd examples/17/workflows/equipe
docker compose exec console python3 -c "import equipe; print(equipe.decouvrir('http://lecteur-node:8000'))"
docker compose stop lecteur-node
docker compose start lecteur-node
docker compose down
```

# Solution de repli

Les exemples et l'incident n'ont besoin ni de modèle ni de réseau. Sans moteur, montrez la capture de la page et le tableau de mesures. Les tests de la console jouent aussi l'enquête et l'annulation, avec un faux modèle.
