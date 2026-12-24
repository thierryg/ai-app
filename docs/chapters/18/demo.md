# Objectif de la démonstration

Suivre un accord depuis l'écran jusqu'à l'action, puis essayer de le contourner. Voir ensuite ce qu'une interface prête à l'emploi apporte, et ce qu'elle ajoute sans le dire.

# Préparation

- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- Dossiers `examples/18/workflows/console` et `interface-prete` : `docker compose up -d --build`.
- Trois onglets : deux sur `http://127.0.0.1:8120`, jeton `ana`, un sur `http://127.0.0.1:8121`.
- Un terminal dans `workflows/console`. Posez une première question avant le cours, pour charger le modèle.

# Déroulé

**Partie 1, 30 minutes : une approbation suivie de l'interface à l'action.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | exemple `01` | 21 s de silence, puis 0,2 s | l'agent ne va pas plus vite |
| 5 min | « Relancez le cache » | fait, sans question | la règle a signé dans le registre |
| 8 min | « Purgez les journaux de la base, gardez 30 jours » | l'encadré rouge | qui a écrit chaque phrase ? |
| 5 min | accepter dans les deux onglets | une seule action | deux clics, une décision |
| 4 min | nouvelle demande, `restart console`, accepter | l'accord fonctionne | l'attente dort sur le disque |
| 3 min | lire `audit.jsonl` | décision, puis résultat | l'ordre des deux lignes |

**Partie 2, 30 minutes : une interface prête à l'emploi branchée sur la gateway.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | poser une question dans Open WebUI | une réponse en flux | trois variables ont suffi |
| 5 min | journal de la gateway | équipe, jetons, coût | la gateway voit tout |
| 8 min | `builtin_tools` à `true`, volume effacé, même question | la requête est refusée : trop de jetons | ce que l'interface ajoute |
| 5 min | revenir au réglage du cours | une question courte, une facture courte | toujours mesurer |
| 7 min | débat : valider un redémarrage ici ? | une discussion n'est pas une console | choisir son interface |

# Commandes

```bash
python3 examples/18/exemples-cours/01_attendre_sans_rien_voir.py
cd examples/18/workflows/console
docker compose restart console
docker compose exec console cat /donnees/audit.jsonl
docker compose down -v
cd ../interface-prete
docker compose logs gateway
docker compose down -v
```

# Solution de repli

Les exemples, les mini-labs et l'incident n'ont besoin ni de modèle ni de réseau. Sans moteur, montrez les deux captures, puis `python3 examples/18/incident/double.py`. L'image d'Open WebUI pèse environ 250 Mo compressée : téléchargez-la avant le cours.
