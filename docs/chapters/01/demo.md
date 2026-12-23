# Objectif de la démonstration

Montrer en une heure le chemin complet, du clone au premier appel d'un modèle, puis le même geste de débogage dans deux langages. Le public doit voir une panne réelle et sa résolution.

# Préparation

- Images construites la veille avec `make images`.
- Modèle `qwen3.5:2b` déjà téléchargé.
- Ports 8099, 18080 et 18081 libres.
- Police du terminal agrandie. Aucun secret dans l'historique du terminal.

# Déroulé

- Diagnostic : `examples/01/solution/diagnostic`
- Workflow : `examples/01/workflows/poste`

**Partie 1, 30 minutes : du clone au premier appel.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lancer `diagnostic.py` | échec « LLM_BASE_URL absente » | un bon outil propose un remède |
| 5 min | ouvrir le `compose.yaml` du workflow | | service, réseau, contrôle de santé |
| 5 min | `docker compose up --build --abort-on-container-exit --exit-code-from client` | `Écho : Le poste est-il prêt ?` | l'ordre de démarrage |
| 5 min | relancer avec le port 8099 déjà occupé | échec qui nomme le port 8099 | lire un message d'erreur |
| 10 min | client Python avec `qwen3.5:2b`, sans puis avec `LLM_REASONING_EFFORT=none` | délai dépassé, puis réponse | le raisonnement consomme des jetons |

**Partie 2, 30 minutes : débogage dans deux langages.**

| Durée | Geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | `python3 -m pdb client.py Bonjour`, puis `b 38`, `c`, `n`, `p texte` | `'Écho : Bonjour'` | point d'arrêt et pas à pas |
| 15 min | dans l'image des langages : `gcc -std=c17 -g -O0 client.c -lcurl -lcjson`, puis `gdb`, `break afficher`, `run Bonjour`, `bt` | pile de trois fonctions | lire une pile d'appels |
| 5 min | tableau comparatif au tableau | | le geste est le même |

# Solution de repli

- **Docker indisponible** : `python3 outils/faux-llm/faux_llm.py --port 8099`, puis le client Python sur l'hôte.
- **Modèle réel trop lent ou absent** : montrer le tableau de mesures du cours et utiliser le serveur factice.
- **Réseau épuisé** : changer `RESEAU_INTERNE` et `RESEAU_BORD`. C'est une occasion d'expliquer la panne.
