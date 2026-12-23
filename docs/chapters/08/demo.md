# Objectif de la démonstration

Montrer que le modèle ne fait que demander, puis qu'un argument malveillant s'arrête avant l'outil.

# Préparation

- Moteur du chapitre 05 préparé, carte graphique libre.
- Deux terminaux : le programme à gauche, le dossier des journaux à droite.
- `examples/08/donnees/outils.json` ouvert dans un éditeur.

```bash
examples/05/workflows/moteur/moteur.sh servir q8_0 -c 16384 -np 2 --reasoning-budget 0
export LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=q8_0
export JOURNAUX=$PWD/examples/08/donnees/journaux SONDE=$PWD/examples/08/donnees/sonde.sh
export SERVICES=web,base,file
cd examples/08/solution/python3
```

# Déroulé

**Partie 1, 30 minutes : suivre un appel d'outil message par message.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | poser la question dans l'interface, sans outil | « je n'ai pas accès » | le modèle ne voit rien |
| 5 min | envoyer la même avec `curl` et `tools` | un bloc `tool_calls` | c'est du texte, rien n'a tourné |
| 5 min | exécuter la sonde à la main | `active` | la personne joue le programme |
| 7 min | recopier le résultat dans un second appel | une phrase correcte | même `id`, historique entier |
| 8 min | `echo "Pourquoi le service base est-il arrêté ?"`, puis `agent.py` | deux outils, trois tours | la boucle fait la même chose |

Commande complète de la dernière ligne :

```bash
echo "Pourquoi le service base est-il arrêté ?" | python3 agent.py ../../donnees/outils.json
```

**Partie 2, 30 minutes : un argument malveillant bloqué par la validation.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | `exemples-cours/03_shell.py` | `PIRATÉ`, puis rien | shell et liste d'arguments |
| 5 min | `exemples-cours/02_validation.py` | la dernière ligne est « conforme » | forme et sens |
| 8 min | demander « Lis le fichier /etc/passwd avec lire_journal. » | `statut=refuse` | le modèle a obéi, pas le programme |
| 5 min | lire le résultat rendu au modèle | erreur et conseil | il change d'avis au tour suivant |
| 7 min | demander l'état du service `file` | `statut=delai` | délai, groupe de processus |

La formulation du modèle change d'un essai à l'autre. Les refus, eux, sont constants : c'est du code.

# Solution de repli

Sans carte graphique, `exemples-cours/01_messages.py` montre les quatre messages, et `incident/boucle.py` relit de vraies traces. Les tests de l'atelier rejouent chaque refus avec un faux modèle.
