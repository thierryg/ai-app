# Objectif de la démonstration

Rendre visibles deux mécanismes que l'on ne voit jamais : les octets d'un flux SSE, puis l'ouverture et la fermeture d'un disjoncteur.

# Préparation

- Images construites, workflow `examples/02/workflows/api` déjà lancé une fois.
- Ports 8000 et 8099 libres.
- Deux terminaux côte à côte, police agrandie.

# Déroulé

**Partie 1, 30 minutes : un flux SSE octet par octet.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lancer `02_flux_sse.py` | quatre arrivées espacées de 100 ms | la réponse HTTP reste ouverte |
| 5 min | repérer `\n\n` à l'écran | fin de chaque événement | la ligne vide est le seul séparateur |
| 10 min | dans un terminal, lancer le faux serveur ; dans l'autre, `curl -N` avec `"stream": true` | les morceaux du modèle | `-N` désactive le tampon de curl |
| 10 min | lancer les tests du mini-lab 2 sur `depart.py` | trois échecs | un morceau réseau n'est pas un événement |

**Partie 2, 30 minutes : le disjoncteur.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | dessiner les trois états | | faire nommer les transitions |
| 10 min | lancer `07_disjoncteur.py` ligne par ligne | ouverture à la seconde 4 | faire prédire chaque ligne suivante |
| 10 min | client Python : `ESSAIS=1 SEUIL=3`, sur un port fermé, 10 requêtes | `echouees=3 refusees=7` | sept appels évités |
| 5 min | lancer `05_tempete.py` | deux « jamais », un 19 | le hasard sauve le service |

# Solution de repli

- **Docker indisponible** : tous les exemples de cette démonstration fonctionnent avec Python seul.
- **Temps réduit** : garder `02_flux_sse.py` et `07_disjoncteur.py`, qui durent quelques secondes.
