# Objectif de la démonstration

Rendre visible ce que les bibliothèques cachent : les événements d'un flux, l'annulation, et un service « compatible » qui ignore une demande sans le dire.

# Préparation

- Moteur du chapitre 05 préparé (`./moteur.sh preparer`), carte graphique libre.
- Deux terminaux côte à côte : le client à gauche, le journal du serveur à droite.
- Le navigateur ouvert sur `http://127.0.0.1:11700/`.

```bash
examples/05/workflows/moteur/moteur.sh servir q8_0 -c 8192 -np 2 --reasoning-budget 0
export LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0
docker logs -f cursus-llamacpp      # terminal de droite
```

# Déroulé

**Partie 1, 30 minutes : observer un flux sur le réseau.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | poser une question dans le navigateur | le texte s'écrit, un carré permet d'arrêter | faire juger la réponse |
| 8 min | `curl -N` avec `"stream": true` | des lignes `data:`, puis `[DONE]` | rôle, deltas, fin, consommation |
| 5 min | la même requête sans flux | rien, puis tout | même durée totale |
| 5 min | flux de 3 000 jetons, puis Ctrl+C | `cancel task` à droite | l'annulation remonte |
| 7 min | `incident/reproduire.py` | des mots disparaissent | paquet et message |

**Partie 2, 30 minutes : un même appel, deux formats.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `client.py discuter` | texte, puis `fin=complet` | les deux nombres de jetons |
| 5 min | la même, avec `LLM_API=anthropic` | texte équivalent | une variable a suffi |
| 5 min | `client.py extraire` avec le schéma | une fiche JSON | validation |
| 8 min | la même, avec `LLM_API=anthropic` | `sortie invalide`, code 4 | schéma ignoré, code 200 |
| 7 min | `LLM_MAX_JETONS=12` | `fin=longueur`, code 4 | ne jamais réparer |

**Appel à un modèle distant.** Le programme est prêt : il suffit de changer l'adresse, la clé et le nom du modèle. Cet appel est **payant** et envoie le texte à l'extérieur. Il reste facultatif et n'a pas été exécuté pour préparer ce cours. N'affichez jamais la clé à l'écran.

# Solution de repli

- **Pas de carte graphique** : `GPU=non` devant la commande `servir`.
- **Pas de modèle** : `exemples-cours/01_flux.py` relit un flux, et les tests communs démarrent un serveur simulé.
- **Le navigateur n'affiche rien au fil de l'eau** : un proxy garde les données. Montrer `curl -N`.
