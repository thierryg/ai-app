# Objectif de la démonstration

Rendre visibles deux idées : le modèle n'exécute rien, et une liste d'outils se périme.

# Préparation

- Images construites, Python 3.11 ou plus récent.
- Accès à Internet pour la seconde partie, avec au moins 20 requêtes restantes sur le quota de GitHub.
- Pour simuler la panne : `export GITHUB_API=http://127.0.0.1:9`.
- Une copie de `examples/34/donnees/catalogue.json` réduite à dix projets, où l'état de MetaGPT est remplacé par « actif ».

# Déroulé

**Partie 1, 30 minutes : un même agent, deux fournisseurs, une seule boucle.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | distribuer douze noms, faire classer | désaccords dans la salle | les noms ne disent rien de la couche |
| 10 min | lancer `02_trois_couches.py`, lire les trois objets | un tour d'outil, puis la réponse | la ligne qui exécute l'outil est dans `boucle` |
| 5 min | retirer l'outil du dictionnaire et relancer | `KeyError` | l'agent n'a que ce qu'on lui donne |
| 10 min | lancer `03_deux_dialectes.py`, comparer les deux réponses | deux lignes équivalentes | arguments en chaîne ou en objet |

**Partie 2, 30 minutes : relever l'état de dépôts réels.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | `observatoire.py veiller` sur la copie | MetaGPT signalé, code 1 | la mesure remplace la réputation |
| 5 min | `veille.py publier` sans décider | refus | une personne tranche |
| 5 min | donner une adresse fermée à `GITHUB_API`, relancer | tout est « non vérifié », code 3 | une panne ne prouve rien |
| 10 min | lire la fiche de Gemini CLI, puis l'annonce de Google | état « actif », accès pourtant coupé | l'outil ne voit que ce qu'il mesure |

# Solution de repli

- **Pas d'Internet, ou quota épuisé** : lancer les tests communs, qui utilisent une fausse forge.
- **MetaGPT de nouveau actif** : choisir un autre projet « peu actif » du catalogue, ou réduire `SEUIL_JOURS`.
- **Temps réduit** : garder `02_trois_couches.py` et l'essai de la panne simulée.
