# Objectif de la démonstration

Montrer trois choses que l'on n'oublie pas : un modèle rapide et détruit, un modèle ralenti en silence, un service saturé sans une seule erreur.

# Préparation

- `./moteur.sh preparer` lancé **la veille** : 4,5 Go à télécharger, 10 Go de disque.
- Carte graphique libre : `nvidia-smi` ne montre aucun autre programme de calcul.
- Un terminal pour le serveur, un autre pour `nvidia-smi -l 1`.

```bash
cd examples/05/workflows/moteur
export LLM_BASE_URL=http://127.0.0.1:11700/v1
```

# Déroulé

**Partie 1, 30 minutes : processeur, carte, puis les deux.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `llama-bench` avec `-ngl 0` | environ 25 j/s | tout sur le processeur |
| 5 min | la même, avec `-ngl 99` | environ 65 j/s | la bande passante de la carte |
| 5 min | la même, avec `-ngl 12` | environ 39 j/s | les temps s'ajoutent |
| 5 min | `servir bf16`, puis le banc | environ 16 j/s, sans erreur | la panne silencieuse |
| 10 min | `servir q2_k`, puis `evaluer.py` | 0 sur 30 | faire lire les réponses à voix haute |

**Partie 2, 30 minutes : la charge.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `servir q4_k_m -c 4096 -np 1`, puis `charge.py q4_k_m 1,2,4,8` | TTFT de 7 s à 8 clients | une seule place |
| 10 min | `servir q4_k_m -c 16384 -np 8`, puis `charge.py` | rupture entre 8 et 16 clients | faire parier la salle avant |
| 5 min | tracer les deux courbes au tableau | débit plat, attente qui grimpe | zéro échec |
| 10 min | `incident/reproduire.sh` | refus de 3 221 225 472 octets | retrouver le nombre à la main |

Ajoutez `--reasoning-budget 0` à chaque commande `servir`.

# Solution de repli

- **Pas de carte graphique** : `GPU=non ./moteur.sh servir q4_k_m -c 4096 -np 2`. Tout fonctionne, plus lentement.
- **Modèles absents** : les exemples du dossier `exemples-cours` n'ont besoin que de Python et contiennent les mesures.
- **Carte différente** : garder les mêmes commandes et comparer la *forme* des courbes.
