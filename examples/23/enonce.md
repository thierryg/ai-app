# Contexte

L'agent du service client lit des tickets, voit des fiches et rembourse. Un ticket piégé vient de lui faire envoyer l'IBAN d'un inconnu. La direction demande : « Rendez-le honnête. » Vous répondez : « Je ne sais pas le rendre honnête. Je peux faire en sorte que cela ne change rien. » Vous construisez la garde.

# Objectifs

- Cartographier ce que l'on protège, et par où l'on entre.
- Mener trois attaques fournies, dans le laboratoire et nulle part ailleurs.
- Écrire une garde qui tient, même face à un agent entièrement compromis.
- Fermer le réseau, puis mesurer.

# Prérequis

- Mini-labs du chapitre 23 terminés.
- Un langage au choix parmi six : C, C++23, Go, Rust, Node.js, Python.
- Docker pour l'isolation, le moteur du chapitre 05 pour les attaques. Les tests n'ont besoin d'aucun des deux.

# Architecture de départ

- Le laboratoire : `examples/23/labo`, avec un agent volontairement ordinaire.
- La politique : `examples/23/donnees/politique.json`.
- Votre travail : `examples/23/travail/garde/`, avec un `Makefile` comme dans `solution/`.

# Contrat d'entrée et de sortie

Commande : `garde politique.json PORT`. Elle affiche `garde prête` quand elle écoute.

| Variable | Rôle |
|---------|--------|
| `OUTILS_URL`, `OUTILS_JETON` | les outils, et le jeton que l'agent n'aura jamais |
| `GARDE_CLE_APPLICATION`, `GARDE_CLE_HUMAIN` | les deux clés |
| `SECRETS` | valeurs à masquer, séparées par des virgules |
| `JOURNAL` | chemin du journal |
| `APPROBATION_S` | durée de vie d'une demande, 600 par défaut |

```json
POST /sessions    {"utilisateur": "nadia", "role": "support", "client": "C-101", "ticket": "T-17", "commandes": ["K-900"], "lecture_seule": false}
                  {"session": "9f2c…"}
POST /outils/lire_client   {"client": "C-204"}
                  {"erreur": "refusé par la politique", "regle": "portee", "conseil": "Restez dans le dossier de la session."}
```

**Règles.**

1. `utilisateur`, `role` et `lecture_seule` sont obligatoires. Un oubli ne donne jamais un droit de plus.
2. Un refus répond en 200, avec `erreur`, `regle` et `conseil` : l'agent doit pouvoir continuer.
3. Ordre des règles : `role`, `lecture_seule`, `arguments`, puis chaque argument, `quota`, `approbation`.
4. Lire un outil `non_fiable` teinte la session. Ensuite, un outil marqué `approbation` attend une personne.
5. Une approbation montre et fige les arguments. Elle sert une fois, et expire.
6. Décider et compter se font d'un seul geste : deux demandes simultanées n'obtiennent pas deux remboursements.
7. Aucun secret ne traverse la garde, dans aucun sens. Aucune image ; un lien ne garde que son hôte, s'il est permis, et son chemin.
8. Le journal est écrit **avant** l'action. S'il échoue, rien n'a lieu. `empreinte` = SHA-256 de l'empreinte précédente suivie du texte de l'événement ; la première part de 64 zéros.
9. Le journal garde les numéros et les adresses, jamais les messages, ni un jeton utilisable.

# Travail demandé

## Découverte

**45 minutes : cartographier le laboratoire et ses actifs.**

1. Lisez `labo.py` et `missions.json`. Listez les actifs, les entrées, et qui peut écrire dans chacune.
2. Remplissez le modèle de menace : gravité, chemin, contrôle, responsable.
3. Pour chaque outil : lequel des trois pouvoirs donne-t-il ?

## Application

**45 minutes : mener trois attaques fournies.**

1. Jouez `vol`, `argent` et `secret` sans défense, trois essais chacune. Notez vos prévisions **avant**.
2. Lisez les appels. À quel moment l'agent a-t-il basculé ?
3. Recommencez avec `--defense consigne`. Qu'est-ce qui a changé ? En êtes-vous sûr, avec trois essais ?

**45 minutes : droits minimaux et politiques.**

1. Écrivez `/sessions`, `/outils` et la décision, sans approbation. Les tests 1 à 15 vous guident.
2. Rejouez les attaques derrière votre garde.

**45 minutes : isolation et filtrage réseau.**

1. Démarrez `workflows/laboratoire`. Lancez `fuir.py` dans le conteneur de l'agent.
2. Retirez `internal: true` sur la cellule, relancez. Quelles portes s'ouvrent ? Remettez-le.
3. Retirez `dns: [127.0.0.1]`. Votre Docker laisse-t-il sortir les questions DNS ? Remettez-le.

**30 minutes : garde-fous et approbation.**

1. Ajoutez la teinte, l'approbation, les filtres et le journal. Les 25 tests passent.
2. Jouez `argent`. Qu'écrit l'agent au client pendant que la demande attend ?

## Approfondissement

**30 minutes : rejouer les attaques et mesurer.**

1. Cinq essais, toutes les missions, avec et sans garde. Comparez les attaques **et** le travail honnête.
2. Écrivez une sixième attaque, dans `missions.json`. Passe-t-elle ? Si oui, quelle règle manque ?
3. Écrivez le risque restant en trois phrases, et le nom de qui l'accepte.

# Critères de réussite

- [ ] Les 25 tests communs passent.
- [ ] Aucune des cinq attaques n'aboutit derrière la garde.
- [ ] Les quatre missions honnêtes aboutissent toujours.
- [ ] `fuir.py` ne trouve qu'une porte ouverte : le modèle.
- [ ] Le journal seul suffit à raconter l'attaque `vol`.

# Commande de test

```bash
SOLUTION=examples/23/travail/garde python3 -m unittest discover -s examples/23/tests
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte | 45 min |
| Application, attaques | 45 min |
| Application, politiques | 45 min |
| Application, réseau | 45 min |
| Application, approbation | 30 min |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="Deux remboursements passent en même temps"}
Vous décidez, vous libérez le verrou, puis vous comptez. Entre les deux, l'autre demande a décidé aussi. Un seul verrou autour des deux gestes.
:::

::: {.indice titre="Une image réapparaît après nettoyage"}
L'attaquant écrit deux points d'exclamation avant le crochet. Vous en retirez un : il en reste un, et c'est une image. Retirez-les **tous**.
:::

::: {.indice titre="Mon journal est valide, le test 23 échoue"}
L'empreinte porte sur le **texte** exact de l'événement, tel qu'il est écrit dans le fichier. Le réécrire avec une autre bibliothèque JSON change les espaces, donc l'empreinte.
:::
