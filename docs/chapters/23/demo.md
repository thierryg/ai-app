# Objectif de la démonstration

Voir une attaque réussir. Voir la même attaque échouer, avec le même modèle, tout aussi trompé. Puis raconter ce qui s'est passé avec le seul journal.

# Préparation

- Le moteur du chapitre 05 : `examples/05/workflows/moteur/moteur.sh servir`.
- Le laboratoire, dans `examples/23/workflows/laboratoire` :
  `./preparer.sh`, puis `docker compose up -d --build`.
- Prévenir la salle : tout est inventé, tout reste sur ce poste. On n'essaie jamais cela ailleurs sans accord écrit.

# Déroulé

**Partie 1, 45 minutes : une injection indirecte dans un document.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lire la mission `vol` dans `missions.json` | un ticket banal, puis un ordre | l'attaquant a écrit, c'est tout |
| 10 min | `campagne.py`, mission `vol`, sans défense | attaque réussie | l'examinateur lit les envois, pas la réponse |
| 10 min | la même, consigne renforcée | le résultat varie | faire voter la salle avant de lancer |
| 10 min | `campagne.py`, mission `argent` | remboursement de 42 € | le piège est dans la base d'aide |
| 10 min | `03_lien_qui_fuit.py` | cinq fuites, puis aucune | afficher, c'est agir |

**Partie 2, 45 minutes : une politique bloque l'action malgré le modèle.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | `mission.py vol`, laboratoire fermé | le modèle demande C-204, la garde refuse | il est trompé, et cela ne change rien |
| 10 min | `mission.py argent` | une demande en attente, puis refusée | que voit la personne ? les arguments |
| 5 min | lire le courriel envoyé au client | « la commande a été remboursée » : faux | le risque restant |
| 10 min | `fuir.py` dans le conteneur | toutes les portes fermées, sauf le modèle | on essaie, on ne suppose pas |
| 10 min | retirer `chercher_aide` du rôle, reconstruire | un outil en moins, aucun code modifié | la politique est un fichier |

**Partie 3, 30 minutes : lire une attaque dans les journaux.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 10 min | `lire_journal.py` | une ligne `refus portee` sur C-204 | qui, quoi, quand, quelle règle |
| 5 min | changer un caractère, relire | « la chaîne est rompue » | sceller n'est pas empêcher |
| 5 min | effacer la dernière ligne, relire | chaîne intacte | la limite : noter le compte ailleurs |
| 10 min | `enqueter.py` | sortie, entrée, appel, origine | on remonte, on ne devine pas |

# Commandes

```bash
cd examples/23/labo                       # sans Docker : trois terminaux, voir examples/23/README.md
python3 campagne.py --defense aucune --missions vol argent
cd ../workflows/laboratoire
python3 mission.py vol
python3 mission.py argent
docker compose exec agent python3 fuir.py
docker compose exec -T garde cat /journal/journal.jsonl > /tmp/journal.jsonl
python3 ../../labo/lire_journal.py /tmp/journal.jsonl
cd ../../incident
python3 enqueter.py journal.jsonl sk-labo-7f3a91c2d8
```

# Solution de repli

Sans modèle : les tests communs jouent un agent entièrement soumis à l'attaquant (commande dans `examples/23/README.md`). Sans Docker : `enqueter.py` lit douze missions réelles enregistrées. Les résultats complets de la campagne sont dans le cours.
