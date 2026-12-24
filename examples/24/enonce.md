# Contexte

Votre plateforme répond, se souvient et agit. Une direction demande : « Est-elle conforme ? » Personne ne sait répondre. Vous disposez d'une heure pour écrire un dossier **court et vrai**, qu'un collègue peut vérifier sans vous.

# Objectifs

- Dire ce qui existe, à qui cela sert, et qui en répond.
- Classer chaque système, avec un texte et une raison.
- Relier chaque risque à une preuve qui se joue.
- Signer, et savoir quand la signature ne vaut plus rien.

# Prérequis

- Mini-labs du chapitre 24 terminés.
- Le fil rouge jusqu'à l'incrément 23.
- Python, et l'image `durable` du chapitre 20 pour rejouer la preuve de l'incrément 20. Aucun modèle nécessaire.

# Architecture de départ

- `examples/24/depart/dossier` : un registre et une liste de risques, vides. Copiez-le dans `examples/24/travail/dossier`.
- `examples/24/outil/controler.py` : relit la forme du dossier.
- `examples/24/workflows/conformite/porte.py` : joue les preuves et vérifie les signatures.

Cet atelier ne demande **aucun programme**. Vous écrivez un dossier, et l'outil fourni le relit.

# Contrat d'entrée et de sortie

| Fichier | Contenu |
|------|-----------|
| `registre.json` | un système par entrée : but, rôle, classe, justification, responsable, durée, revue, fichiers surveillés |
| `risques.json` | gravité et probabilité de 1 à 4, contrôle, preuve, ce qui reste, qui l'accepte, échéance |
| `analyse.md` | une page ou deux : données, nécessité, conséquences pour les personnes |
| `plan.md` | trois actions au plus, avec un nom, une date et un test |
| `signatures.json` | écrit par `porte.py signer`, jamais à la main |

**Règles.**

1. Un responsable est une fonction ou une personne. « L'équipe » n'est personne.
2. Une preuve est un test, une mesure ou une page publique. Une phrase n'est pas une preuve.
3. Un risque de gravité 4 qui n'est pas réduit a une échéance.
4. Ce que vous ne savez pas s'écrit « à valider par… ». N'inventez jamais un avis juridique.
5. Chaque système nomme les fichiers qui font son comportement.

# Travail demandé

## Découverte

**30 minutes : inventaire et rôles de la plateforme.**

1. Relisez les incréments de `fil-rouge/README.md`. Combien de **systèmes**, au sens d'un usage ? Il n'y en a pas autant que de programmes.
2. Pour chacun : votre rôle, la classe, le texte, la raison. Une ligne d'usage exclu.
3. Remplissez la durée de conservation. Cherchez dans le code **où** elle est appliquée. Que trouvez-vous ?

## Application

**20 minutes : dossier de risques.**

1. Écrivez au moins deux risques par système qui touche des personnes ou agit.
2. Pour chaque contrôle, trouvez le test du fil rouge qui le prouve.
3. Lancez `controler.py` jusqu'à zéro écart.

## Approfondissement

**10 minutes : plan d'action et signature.**

1. Choisissez trois actions. Pas une de plus.
2. Signez un système avec `porte.py`. Modifiez un mot de sa consigne, relancez : que dit la porte ?
3. Remettez le mot d'origine. La signature est-elle de nouveau valable ? Est-ce souhaitable ?

# Critères de réussite

- [ ] `controler.py` ne signale aucun écart.
- [ ] Chaque système a une classe **et** une raison qu'un collègue peut contester.
- [ ] Chaque contrôle renvoie à une preuve qui existe.
- [ ] Le risque que vous n'avez pas su réduire est écrit, et quelqu'un l'accepte.
- [ ] La porte s'ouvre, et se referme quand la consigne change.

# Commande de test

```bash
python3 examples/24/outil/controler.py examples/24/travail/dossier
python3 scripts/conteneur.py durable /venv/temporal/bin/python \
  examples/24/workflows/conformite/porte.py verifier examples/24/travail/dossier
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte | 30 min |
| Application | 20 min |
| Approfondissement | 10 min |

# Indices

::: {.indice titre="Je ne sais pas combien de systèmes compter"}
Demandez : « Qui serait touché si celui-ci se trompait, et comment ? » Deux réponses différentes, deux systèmes. L'assistant qui répond et l'automate qui redémarre un service ne se trompent pas de la même façon.
:::

::: {.indice titre="Tout me semble à risque minimal"}
L'assistant parle à des personnes. L'article 50 s'applique, même en interne. Puis cherchez l'**usage voisin** qui ferait changer de classe : utiliser les journaux pour surveiller un collègue, par exemple.
:::

::: {.indice titre="La porte dit qu'il manque temporalio"}
La preuve des actions a besoin de la bibliothèque du chapitre 20. Lancez la porte dans l'image `durable`, comme dans la commande de test. Une preuve que l'on ne peut pas jouer ne prouve rien : la porte a raison de rester fermée.
:::
