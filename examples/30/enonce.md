# Contexte

L'Atelier Numérique reçoit trop d'alertes. Onze services, vingt-cinq mesures, et une panne en produit parfois deux cents. Inès a fini par couper le son. On vous demande un programme qui lit tout, regroupe, désigne une cause probable, et propose un geste. Il ne répare rien : c'est elle qui décide.

# Objectifs

- Voir une panne que les seuils fixes manquent, sans réveiller personne pour rien.
- Réduire deux cents alertes à un incident.
- Donner une cause, avec ses preuves, et les raisons d'écarter les autres.
- Mesurer la qualité du programme sur des nuits qu'il n'a jamais vues.

# Prérequis

- Les mini-labs du chapitre 30.
- Python 3, sans bibliothèque. Pour un autre langage : `make images`.
- Aucun modèle, aucune clé.

# Architecture de départ

```bash
cd examples/30/workflows/nuit
python3 parc.py --panne connexions > /tmp/nuit.jsonl
grep -c mesure /tmp/nuit.jsonl
```

| Élément | Contenu |
|---|------|
| `parc.py` | onze services liés, huit pannes, une sauvegarde le dimanche |
| `../../donnees/topologie.json` | la carte, les réglages, la maintenance, les runbooks |
| `nuit.py`, `runbook.py`, `retour.py` | une nuit entière, un geste vérifié, les leçons |
| `evaluer.py` | 96 semaines simulées, notées |
| le veilleur | **à vous de l'écrire** ; les outils utilisent `solution/python3` |

# Contrat d'entrée et de sortie

Le veilleur lit une ligne JSON par événement, et répond une ligne par alerte, par bilan ou par erreur. La carte est dans le fichier `TOPOLOGIE`. Les règles sont dans la « Référence technique » du cours. Points à respecter à la lettre :

| Point | Attendu |
|-----|------------|
| Passé | la même heure de la semaine, les quatre semaines d'avant ; jamais la semaine en cours |
| Trop peu de passé | aucune alerte |
| Alerte | au troisième relevé anormal de suite ; annoncée une fois, comptée à chaque relevé |
| Arrondi | `attendu` et `ecart` à une décimale : partie entière de 10 x + 0,5, divisée par 10 |
| Fusion | une alerte liée à deux incidents les réunit dans le plus ancien |
| Causes | triées par points, puis par ordre alphabétique |
| Erreur | `{"erreur": "ligne N : …"}`, et le veilleur continue |

# Travail demandé

## Découverte

**45 minutes : explorer la télémétrie de l'incident.** Sans aucun programme de détection. Prenez `/tmp/nuit.jsonl` et la carte, et cherchez : quand, où, pourquoi ? Notez l'heure de chaque trouvaille. Combien de minutes avez-vous mis ? Quelle mesure vous a égaré ? Gardez ces notes : c'est votre point de comparaison.

## Application

**45 minutes : détecter et corréler.** Écrivez le veilleur jusqu'aux incidents. Une semaine calme doit rester silencieuse. La nuit de la panne doit donner **un** incident. Puis enlevez la carte : combien d'incidents ?

**45 minutes : cause probable et action proposée à un humain.** Ajoutez les causes et leurs preuves, puis le geste. Jouez les huit pannes avec `nuit.py`. Pour « version », aucun runbook n'existe : écrivez-le. Quel est le geste naturel, et que doit-il vérifier avant et après ?

## Approfondissement

**45 minutes : le même incident vu par les cinq cycles.** Remplissez la matrice pour la panne « connexions » : objet versionné, déclencheur, tests, critère de mise en service, signaux, retour arrière, responsable, outils, coût. Puis défendez votre réponse : quel cycle l'aurait **empêchée** ? Lequel l'a seulement raccourcie ?

**Travail personnel, 2 heures** : apprenez au veilleur le calendrier. Un jour férié annoncé ne doit plus rien ouvrir, et une vraie panne ce jour-là doit rester visible. Mesurez les deux avec `evaluer.py`.

# Critères de réussite

- [ ] Une semaine calme : zéro alerte.
- [ ] Chaque panne : un seul incident, vu en moins de vingt minutes en médiane.
- [ ] Chaque cause écartée l'est par une phrase, pas par un nombre.
- [ ] Les 28 tests communs passent.
- [ ] Vous savez dire quelles pannes votre veilleur **n'expliquera jamais**.

# Commande de test

```bash
SOLUTION=$PWD/examples/30/solution/python3 python3 -m unittest discover -s examples/30/tests
python3 scripts/tester_exemples.py --chapitre 30 --langage golang
python3 examples/30/workflows/nuit/test_nuit.py
```

# Durée par étape

| Étape | Durée |
|---|---|
| Explorer | 45 min |
| Détecter et corréler | 45 min |
| Cause et action | 45 min |
| Cinq cycles | 45 min |

# Indices

::: {.indice titre="La première heure de la panne devient l'habitude"}
Le passé s'arrête à la semaine **d'avant**. Si vous calculez la médiane avec les points d'aujourd'hui, la panne se normalise toute seule.
:::

::: {.indice titre="La boutique et la facturation font deux incidents"}
Aucune ne dépend de l'autre. Les alertes de la base arrivent un peu plus tard, et touchent les deux groupes. Que doit-il se passer à ce moment-là ?
:::

::: {.indice titre="La base et le stockage ont presque les mêmes points"}
C'est normal : tout ce que la base explique, le stockage l'explique aussi. Qu'est-ce qui les sépare ? Et s'il n'y a rien pour les séparer, que doit dire le programme ?
:::

::: {.indice titre="Mes résultats diffèrent d'un langage à l'autre"}
Trois suspects : l'arrondi de 0,25, le reste d'une division négative dans les fenêtres de maintenance, et l'ordre de parcours d'un dictionnaire.
:::
