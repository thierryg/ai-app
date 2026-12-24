# Objectif de la démonstration

Suivre une question de la page jusqu'à la preuve, disséquer une réponse fausse, puis comparer les vecteurs et le graphe sur une question dispersée.

# Préparation

- Image `cursus-ia/recherche:1`, modèles du volume `cursus-modeles`.
- Modèle 4B téléchargé la veille par `examples/12/mesures/modele-4b.sh`.
- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- Workflow démarré, `essai.py` passé une fois.
- La page ouverte sur `http://127.0.0.1:8113/#JETON`, avec la valeur de `JETON_MESURE`. Une seconde fenêtre avec `JETON_SUPPORT`.
- Exercice seulement : en production, le jeton vient d'une connexion, jamais de l'adresse.

# Déroulé

**Partie 1, 45 minutes : une question suivie de bout en bout.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | poser « Combien de temps un compte reste-t-il verrouillé ? » | 15 minutes, extrait, étiquette verte | la preuve avant la confiance |
| 10 min | appeler `/chercher` à la main | cinq passages, avec leur note | la recherche ignore le modèle |
| 10 min | poser une question double, puis lire `recherches` | deux ou trois recherches | la décomposition |
| 10 min | poser « Et les internes ? » après une question sur les certificats | question réécrite | l'historique |
| 10 min | prime d'astreinte, dans les deux fenêtres | 280 euros, puis « pas trouvé » | les droits suivent le jeton |

```bash
cd examples/12/workflows/assistant && . ./.env
curl -s http://127.0.0.1:8112/chercher -H "Authorization: Bearer $JETON_MESURE" \
  -d '{"question": "compte verrouillé", "reclasser": true, "k": 5}' | python3 -m json.tool --no-ensure-ascii
```

**Partie 2, 45 minutes : une réponse fausse, disséquée étape par étape.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lire au tableau : « SW-4632-C, 2 jours » | tout le monde accuse le modèle | ne pas répondre |
| 10 min | exemple `01` | la coupure, sous les yeux | l'erreur précède la question |
| 15 min | exemple `02` | le tableau des coupables, étape par étape | recherche ou génération |
| 15 min | demander le prix de l'onduleur AX-4411-A | « absent » ou « partiel » | source vraie, réponse fausse |

**Partie 3, 30 minutes : vecteurs contre graphe.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | demander « Quand l'astreinte est-elle appelée ? » | une réponse incomplète | cinq documents, cinq passages |
| 15 min | exemple `05` | les voisins de l'astreinte | suivre les liens |
| 10 min | lire les relations inutiles ou fausses | bruit de l'extraction | le prix du graphe |

```bash
for n in 01_decoupage_naif 02_ou_est_l_erreur 05_graphe; do python3 examples/12/exemples-cours/$n.py; done
```

# Solution de repli

Sans carte graphique, les exemples `01` à `06` fonctionnent avec Python seul : ils relisent les réponses enregistrées pendant nos mesures. La capture du cours remplace la page.
