# Interprétation de l'énoncé

On demande si la plateforme est « conforme ». La question est trop large pour avoir une réponse. Nous la remplaçons par quatre questions qui en ont une : que fait chaque système, qui peut-il toucher, qu'avons-nous mis en face, et où est la preuve ?

Le livrable est un **dossier**, pas un programme. C'est la raison pour laquelle ce chapitre n'a pas de solution en six langages.

# Démarche

1. Compter les **usages**, pas les programmes. La plateforme a une dizaine de services ; elle n'a que quatre usages.
2. Classer chacun, et écrire la condition qui ferait changer la classe.
3. Pour chaque risque, partir de la personne touchée, puis chercher le test qui prouve le contrôle.
4. Remplir **toutes** les cases. Celle qui résiste est la plus intéressante.
5. Choisir trois actions, pas trente.
6. Signer, puis vérifier que la signature tombe quand il faut.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Un document Word, relu une fois par an | facile à commencer | faux au bout d'un mois, personne ne le sait |
| Une plateforme de gouvernance | belle présentation, rappels | chère ; éloignée du code |
| Un tableau partagé | simple, tout le monde y accède | aucun lien avec les preuves |
| **Des fichiers dans le dépôt, et une porte** | relus comme du code, preuves jouées | demande d'accepter le JSON |

# Architecture retenue

La quatrième. Le dossier change dans le **même commit** que le système. Une seule histoire, une seule relecture. Les textes longs restent en Markdown : un juriste ou une direction peut les lire sans outil.

# Implémentation

## Quatre systèmes

| Système | Classe | Ce qui la ferait changer |
|------|---|---------|
| Assistant d'exploitation | transparence | s'en servir pour surveiller des collègues |
| Souvenirs de l'équipe | transparence | retenir sans demande, ou juger quelqu'un |
| Actions sur les services | transparence | protéger une infrastructure critique |
| Notation avant livraison | minimal | noter des conversations réelles |

Pourquoi séparer les souvenirs de l'assistant ? Même interface, même modèle. Mais la donnée vit un an au lieu d'un mois, et une erreur suit une personne. Des dégâts différents : deux systèmes.

## Un risque, du début à la fin

```{include="examples/24/solution/dossier/risques.json" lignes="40-50"}
```

Il est resté « en cours ». L'oubli automatique fonctionne, son test le montre. Mais les sauvegardes gardent encore les anciennes questions. Écrire « réduit » aurait été plus agréable, et faux.

## La case qui a résisté

« Durée de conservation » : nous avons cherché dans le code, et trouvé que rien n'était jamais effacé. La correction est l'incrément 24 du fil rouge :

```{include="fil-rouge/api/assistant/conservation.py" lignes="16-29"}
```

Une base en panne n'arrête pas l'entretien. Il réessaie le lendemain, et le dit.

## Trois avis que nous n'inventons pas

L'analyse contient « avis à recueillir » et « à valider par la personne chargée de la protection des données ». Un étudiant qui invente un avis favorable perd les points de cette partie. Un trou visible vaut mieux qu'un faux mur.

# Différences entre langages

Sans objet. L'outil fourni est en Python, sans aucune dépendance. Le dossier, lui, est lisible par n'importe quel langage : c'est du JSON.

# Tests et résultats

```text
$ python3 examples/24/outil/controler.py examples/24/solution/dossier --date 2026-12-25
4 systèmes, 8 risques, 0 écarts de forme. Le fond reste à lire.
```

La porte, dans l'image `durable` : sept preuves jouées, quatre signatures, `La porte s'ouvre.` Puis un mot ajouté à la consigne de l'agent : toutes les preuves passent encore, et la porte se ferme.

Remettez le mot d'origine : la signature redevient valable. Est-ce souhaitable ? Oui. La personne a relu **ce** contenu. Il est de nouveau là, à l'identique.

**Ce que la correction regarde.**

| Critère | Signe d'un bon dossier |
|------|-----------|
| Classement | la raison cite un usage, et dit ce qui la ferait changer |
| Risques | une personne, un dégât, un chemin |
| Preuves | elles se jouent, ou elles se mesurent |
| Reste | quelque chose d'inconfortable y est écrit |
| Plan | trois lignes, trois dates, trois façons de savoir que c'est fait |

# Améliorations possibles

- Rejouer l'oubli après une restauration : c'est l'action R4, et le mini-lab 3 en donne la méthode.
- Séparer celui qui construit de celui qui signe. Notre porte croit le nom qu'on lui donne ; une signature Git vérifiée serait plus solide.
- Relier les incidents aux risques : un risque dont l'incident s'est produit trois fois n'a pas une probabilité de 2.
