# Objectif de la démonstration

Ouvrir une évaluation de RAG et lire ce que cache le score. Puis tromper un juge, et montrer comment on s'en aperçoit.

# Préparation

- Le moteur du chapitre 05 : `examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- `export LLM_BASE_URL=http://127.0.0.1:11700/v1`, à la racine du dépôt.
- Deux fenêtres : un terminal, et `examples/21/workflows/ragas/exemples.jsonl` ouvert.

# Déroulé

Les commandes complètes sont plus bas.

**Partie 1, 30 minutes : une évaluation RAG lue ligne par ligne.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | faire noter à la main les six réponses du fichier | la salle n'est pas d'accord sur « vraie, mais à côté » | « bonne réponse » a plusieurs sens |
| 5 min | `fidelite.py` | une fidélité par réponse, et chaque affirmation avec son avis | découper, vérifier, diviser |
| 8 min | comparer « à moitié inventée » et « fidèle à un document périmé » | la seconde a une meilleure fidélité | fidèle ne veut pas dire vrai |
| 5 min | comparer les deux premières lignes | même réponse, précision du contexte de 1 puis 0,5 | séparer la recherche de la réponse |
| 7 min | `05_intervalle.py` | +7,4 %, de −1,3 à +16,1 % | un progrès non prouvé, une baisse exclue |

**Partie 2, 30 minutes : un juge trompé par la longueur des réponses.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | faire parier la salle : le juge préfère-t-il la réponse longue ? | la plupart disent oui | c'est ce que dit la littérature |
| 8 min | `04_biais_du_juge.py` | politesse : rejetée ; invention en B : 67 sur 84 | la place, plus que la longueur |
| 7 min | `03_accord_du_juge.py` | kappa de −0,01, puis 0,39 | sans référence, une pièce de monnaie |
| 10 min | `qualite.py` | un refus, et sa raison | la même commande en CI |

# Commandes

```bash
python3 examples/21/workflows/ragas/fidelite.py
python3 examples/21/exemples-cours/05_intervalle.py
python3 examples/21/exemples-cours/04_biais_du_juge.py
python3 examples/21/exemples-cours/03_accord_du_juge.py
python3 examples/21/workflows/barriere/qualite.py; echo "code $?"
```

# Solution de repli

Seule la première commande appelle le modèle. Sa sortie est reproduite dans le cours. Les autres rejouent des mesures enregistrées dans `examples/21/donnees` : ni modèle, ni réseau.
