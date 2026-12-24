# Objectif de la démonstration

Se promener dans un espace d'embeddings, puis voir le rappel et la latence bouger quand on règle un index.

# Préparation

- Image `cursus-ia/recherche:1` et modèles du volume `cursus-modeles` (4,8 Go), téléchargés avant la séance.
- Pour la partie 2 : les 100 000 vecteurs, calculés par `examples/11/mesures/phrases.py`. Comptez neuf minutes, la veille.
- Le workflow démarré, et l'indexation faite une fois avec `essai.py`.
- La clé `CLE_QDRANT` du fichier `.env` sous la main.

# Déroulé

**Partie 1, 30 minutes : naviguer dans un espace d'embeddings.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | ouvrir le tableau de bord de Qdrant, port 6333 | 108 points, deux vecteurs chacun | dense et creux côte à côte |
| 10 min | onglet Visualize, coloré par `equipe` | quatre îlots et un nuage | personne n'a donné les gammes |
| 5 min | cliquer sur deux références voisines | textes presque identiques | pourquoi le modèle les confond |
| 5 min | chercher « on m'a dérobé mon ordinateur » | le fragment « Vol » | aucun mot commun |
| 5 min | chercher une référence, avec chaque jeton | trouvée, puis absente | le filtre vient du jeton |

Requête à saisir dans l'onglet Visualize :

```json
{"limit": 108, "using": "sens", "color_by": "equipe"}
```

**Partie 2, 30 minutes : rappel et latence quand l'index change.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | `03_hnsw.py`, au tableau en même temps | H avec ef = 1, B avec ef = 2 | le cul-de-sac |
| 5 min | faire parier sur le temps de l'exact | 6 ms pour 100 000 vecteurs | l'exact suffit souvent |
| 10 min | `mesures/index.py` | de 0,68 à 0,997 de rappel | les derniers points coûtent cher |
| 5 min | montrer le tableau des filtres | 0,1 réponse sur 10 | filtrer pendant, pas après |

```bash
python3 examples/11/exemples-cours/03_hnsw.py
examples/11/mesures/lancer.sh - python3 11/mesures/index.py
```

# Solution de repli

Sans Docker, `03_hnsw.py`, `04_ivf.py` et `07_quantifier.py` fonctionnent avec Python seul, sur les vrais vecteurs fournis dans `examples/11/donnees`. Le cours contient la carte et tous les tableaux de mesures.
