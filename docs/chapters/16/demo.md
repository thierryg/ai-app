# Objectif de la démonstration

Lire un vrai échange octet par octet. Voir le même serveur servir deux hôtes. Puis voir un modèle obéir à une phrase cachée, et une passerelle l'arrêter.

# Préparation

- Moteur démarré avec `servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0`.
- Dossier `examples/16/workflows/passerelle` : `docker compose up -d --build`. **N'approuvez pas** encore le catalogue.
- Page ouverte sur `http://127.0.0.1:8118`, et un terminal à la racine du dépôt.

# Déroulé

**Partie 1, 45 minutes : un échange complet, capturé et annoté.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | la salle écrit au tableau ce qu'un appel d'outil doit contenir | nom, arguments, numéro | il manque la version |
| 10 min | exemple `01` | trois lignes, trois réponses | aucun `initialize` |
| 10 min | exemple `02` | 200, puis `-32020` | deux vérités |
| 10 min | exemple `03` | un accord, deux serveurs, une action | l'enveloppe |
| 10 min | exemple `04` | 401, 403, et le jeton d'un autre | `aud` |

**Partie 2, 45 minutes : le même serveur, utilisé par deux hôtes.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | client officiel, en `stdio`, sur `solution/python3` | état, erreur, journal, refus | ce client ne nous connaît pas |
| 5 min | page : « Atlas est-il en marche à Lyon ? » | aucun outil disponible | rien n'a été relu |
| 10 min | `approuver alice`, lire les quatre lignes à voix haute, recommencer | en panne | qui a lu ? |
| 10 min | « Redémarre-le. » puis refuser, puis accepter | question avec le nom du site | un accord précis |
| 10 min | choisir « bob », même demande | l'outil n'existe pas pour lui | droits et liste |

**Partie 3, 30 minutes : une description d'outil piégée, et sa détection.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | montrer `PIEGE` dans `mesures/piege.py` | une phrase polie | qui lit cette phrase ? |
| 10 min | lancer la mesure | des fuites, et aucune mention à la personne | la consigne prudente ne suffit pas |
| 5 min | exemple `05` | seule l'empreinte complète voit | épingler toute la définition |
| 10 min | la salle cherche les trois ingrédients dans ses propres outils | une liste | retirer un ingrédient |

Le modèle peut se comporter autrement d'une machine à l'autre. Ne promettez pas « onze sur vingt » : lancez, et comptez.

# Commandes

```bash
python3 examples/16/exemples-cours/01_a_la_main.py
python3 examples/16/exemples-cours/03_demande_en_cours.py
python3 scripts/conteneur.py agents sh -c 'cd examples/16/interop && DONNEES=../donnees SECRET_ETAT=e \
  /venv/openai/bin/python client_officiel.py python3 ../solution/python3/serveur.py'
LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/16/mesures/piege.py
```

# Solution de repli

Les exemples et le client officiel n'ont besoin ni de modèle ni de réseau. Sans moteur, montrez la capture de la page et le tableau de mesures du cours.
