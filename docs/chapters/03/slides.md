# Le problème

## Une ligne changée, un déjeuner, une panne

- Délai du modèle : de 30 s à 0,25 s
- Tests : tous verts
- Production : plus aucune réponse
- Personne n'est prévenu

::: notes
**À dire** : Raconter l'histoire lentement. Le modèle de test répond en quelques millisecondes, le vrai en 300 ms.

**Question à poser** : Quel test aurait pu voir ce défaut ?

**Durée** : 3 minutes.
:::

## Trois questions embarrassantes

- Quelle version tournait ce matin ?
- Comment la remettre ?
- Pourquoi l'apprend-on par un client ?

::: notes
**À dire** : Demander à la salle si chacun saurait répondre pour son dernier projet.

**Durée** : 2 minutes.
:::

## Objectif : livrer sans parier

- Contrôler automatiquement
- Livrer exactement ce qui a été testé
- Exposer peu de monde d'abord
- Revenir en arrière en quelques secondes

::: notes
**À dire** : Annoncer que l'on provoquera la panne pour de vrai.

**Durée** : 2 minutes.
:::

# Du commit à la production

## Un cycle, pas une ligne

![](diagrams/cycle.dot){width=100%}

::: notes
**À dire** : Suivre les flèches rouges : test rouge, retour arrière, mesures. Sans elles, ce serait une chaîne, pas un cycle.

**Question à poser** : Quelle flèche manque dans votre équipe ?

**Durée** : 4 minutes.
:::

## Deux sens pour « CD »

| | Faut-il cliquer pour livrer ? |
|------------|------------|
| Livraison continue | oui |
| Déploiement continu | non |

::: notes
**À dire** : La livraison continue permet de livrer à tout moment. Le déploiement continu le fait.

**Erreur fréquente** : employer « CD » sans préciser lequel.

**Durée** : 3 minutes.
:::

## Un pipeline est un graphe

- `analyser` : 0,2 s, sans dépendance
- `tester` : 0,3 s, sans dépendance
- `construire` : 0,2 s, après les deux
- `deployer` : 0,1 s, après la construction

**En série : 0,8 s. En graphe : ?**

::: notes
**À dire** : Faire calculer avant de montrer. Réponse : 0,6 s.

**Question à poser** : Avec dix machines de plus, quelle durée ?

**Durée** : 4 minutes.
:::

## Le moteur tient en quelques lignes

```{include="examples/03/exemples-cours/01_pipeline.py" lignes="18-27"}
```

::: notes
**À dire** : Une tâche est prête quand tous ses besoins ont un état. Elle part seulement si tous ont réussi.

**Question à poser** : Que se passe-t-il si deux tâches s'attendent l'une l'autre ?

**Durée** : 5 minutes.
:::

## Un test rouge arrête la suite

- analyser : **réussie**
- tester : **échouée**
- construire : *sautée*
- deployer : *sautée*

::: notes
**À dire** : Résultat réel de l'exemple 1. Sautée n'est pas échouée : la différence aide au diagnostic.

**Durée** : 2 minutes.
:::

## Quatre mots pour lire tout pipeline

- **Déclencheur** : l'événement
- **Tâche** : un travail isolé, dans un conteneur neuf
- **Étape** : une commande
- **Exécuteur** : qui fournit la machine

::: notes
**À dire** : Une tâche ne garde rien de la précédente. Insister : c'est l'erreur du premier jour.

**Erreur fréquente** : créer un fichier dans une tâche et le chercher dans la suivante.

**Durée** : 3 minutes.
:::

## Mini-lab 1 : un premier pipeline

- Dossier `mini-labs/1-premier-pipeline`
- Quatre éléments à compléter
- Un test casse le calcul et vérifie que le pipeline devient rouge
- Durée : 30 minutes

::: notes
**À dire** : Un pipeline toujours vert ne prouve rien. Le contrôle injecte un défaut.

**Durée** : 2 minutes.
:::

# Livrer ce que l'on a testé

## Construire une seule fois

- Tester une image
- La reconstruire pour la production
- **Est-ce la même ?**

::: notes
**À dire** : Non : une dépendance a pu changer entre les deux. On construit une fois et l'on promeut le même objet.

**Durée** : 2 minutes.
:::

## Une étiquette se déplace, une empreinte non

```text
testée    : sha256:e06f… code correct
étiquette : sha256:4e88… code jamais testé
empreinte : sha256:e06f… code correct
```

::: notes
**À dire** : Résultat de l'exemple 2. La même étiquette désigne maintenant un autre contenu.

**Question à poser** : Laquelle déployez-vous aujourd'hui ?

**Durée** : 3 minutes.
:::

## Signer : prouver l'origine

- Le pipeline signe avec sa clé **privée**
- La production vérifie avec la clé **publique**
- Image étrangère : `no signatures found`, refusée

::: notes
**À dire** : La réponse affichée est réelle. On signe après les tests : la signature veut dire « contrôlée ».

**Question à poser** : Où ranger la clé privée ?

**Durée** : 3 minutes.
:::

## Un piège : le journal public

- Par défaut, Cosign publie chaque signature en ligne
- Utile pour un logiciel libre
- Indiscret pour un projet interne
- Le pipeline du cours n'envoie rien

::: notes
**À dire** : Montrer l'option `--signing-config`. Essai réalisé sur un réseau coupé d'Internet.

**Erreur fréquente** : copier une commande de signature sans savoir où elle écrit.

**Durée** : 3 minutes.
:::

## Mini-lab 2 : cinq défauts à trouver

- Dossier `mini-labs/2-signer`
- Le pipeline fonctionne, et pourtant
- Secret exposé, `latest`, vérification absente…
- Durée : 30 minutes

::: notes
**À dire** : « Ça marche » et « c'est sûr » sont deux propriétés différentes.

**Durée** : 2 minutes.
:::

# Déployer par paliers

## Quatre stratégies

| Stratégie | Retour arrière |
|---------|----------|
| Remplacement | lent |
| Copie par copie | chemin inverse |
| Bleu-vert | immédiat |
| Canari | part ramenée à zéro |

::: notes
**À dire** : Le canari des mines réagissait au gaz avant les mineurs. Notre déployeur combine bleu-vert et canari.

**Question à poser** : Laquelle coupe le service ?

**Durée** : 4 minutes.
:::

## 10 %, 50 %, 100 %

![](diagrams/canari.puml){height=72%}

::: notes
**À dire** : Suivre d'abord la branche saine, puis l'autre. Bleu reste toujours démarrée.

**Question à poser** : Pourquoi garder bleu en marche ?

**Durée** : 4 minutes.
:::

## D'abord : ai-je reçu une réponse ?

```{include="fil-rouge/livraison/deployer.py" lignes="150-153"}
```

::: notes
**À dire** : Une version muette ne produit aucune erreur. Un programme naïf la promeut.

**Durée** : 3 minutes.
:::

## La panne du déjeuner, arrêtée

```text
palier 10 %  bleu  171 req.    0.0%  324 ms
palier 10 %  vert   29 req.  100.0%  267 ms
RETOUR ARRIÈRE au palier 10 %
```

Tous les contrôles précédents étaient verts.

::: notes
**À dire** : Exécution réelle, légèrement abrégée pour l'écran.

**Question à poser** : Pourquoi la version en panne est-elle plus rapide ?

**Durée** : 4 minutes.
:::

## Vingt requêtes, est-ce assez ?

| Défaut touchant | Vu avec 20 requêtes |
|--------|--------|
| 50 % | 100 % |
| 10 % | 88 % |
| 5 % | 64 % |
| 1 % | **18 %** |

::: notes
**À dire** : 0,99 puissance 20 vaut 0,82. Il faut 299 requêtes pour voir un défaut de 1 % avec 95 % de chances.

**Question à poser** : Et une version saine peut-elle être refusée à tort ?

**Durée** : 4 minutes.
:::

## Trois réponses, pas deux

- **Promouvoir** : assez de preuves, tout va bien
- **Revenir** : la limite est déjà perdue
- **Attendre** : je ne sais pas encore

::: notes
**À dire** : C'est le cœur de l'atelier. Savoir dire « je ne sais pas » distingue un bon outil.

**Durée** : 2 minutes.
:::

## Le code revient, pas les données

1. Ajouter la nouvelle colonne
2. Écrire dans les deux
3. Recopier les anciennes lignes
4. Lire seulement la nouvelle
5. Supprimer l'ancienne, plus tard

::: notes
**À dire** : Pendant un canari, deux versions utilisent la même base en même temps.

**Erreur fréquente** : renommer une colonne en une seule livraison.

**Durée** : 4 minutes.
:::

# Le droit à l'erreur

## SLI, SLO, SLA

- **SLI** : ce que je mesure
- **SLO** : ce que je vise, 99,5 % sur 30 jours
- **SLA** : ce que je promets par contrat

::: notes
**À dire** : Le SLA est moins exigeant que le SLO, pour garder une marge.

**Question à poser** : Votre service a-t-il un SLO écrit ?

**Durée** : 3 minutes.
:::

## Le budget d'erreur

- 600 000 demandes par mois
- Objectif : 99,5 %
- Échecs permis : **3 000**
- Budget restant : on livre
- Budget vide : on répare

::: notes
**À dire** : Faire calculer. Ce nombre met fin à la dispute entre développeurs et exploitants.

**Durée** : 4 minutes.
:::

## À quelle vitesse le consomme-t-on ?

| Situation | Échecs | Vitesse | Vide en |
|------|---|---|---|
| Journée calme | 0,3 % | 0,6 | 50 jours |
| Nouvelle version | 5 % | 10 | **3 jours** |

::: notes
**À dire** : Vitesse 1 : le budget dure exactement la période.

**Question à poser** : À partir de quelle vitesse réveiller quelqu'un ?

**Durée** : 3 minutes.
:::

# Décrire au lieu de modifier

## Qui sait ce qui tourne ?

- Modification à la main : **personne**
- Description dans Git : **tout le monde**
- *Infrastructure as code*

::: notes
**À dire** : Vos fichiers Compose en sont déjà.

**Question à poser** : Quand avez-vous modifié un serveur à la main pour la dernière fois ?

**Durée** : 2 minutes.
:::

## GitOps : corriger les écarts

![](diagrams/gitops.dot){width=88%}

::: notes
**À dire** : L'agent compare sans cesse. Une modification manuelle est effacée. Revenir en arrière est un `git revert`.

**Question à poser** : Que devient une réparation d'urgence faite à la main ?

**Durée** : 4 minutes.
:::

## La boucle est une comparaison

```{include="examples/03/exemples-cours/03_gitops.py" lignes="8-14"}
```

::: notes
**À dire** : Absent du réel : créer. Absent du voulu : supprimer. Différent : modifier.

**Durée** : 3 minutes.
:::

## Pousser ou tirer ?

- Notre pipeline **pousse** : il a les droits sur la production
- En GitOps, la production **tire** : le pipeline n'a aucun accès
- Mise en place au chapitre 25

::: notes
**À dire** : Dire clairement que l'atelier n'est pas du GitOps.

**Question à poser** : Lequel préférez-vous si le pipeline est piraté ?

**Durée** : 3 minutes.
:::

## Cinq mesures DORA

- Délai de livraison
- Fréquence de déploiement
- Temps de rétablissement
- Taux d'échec des changements
- Taux de reprise

::: notes
**À dire** : Les trois premières décrivent le débit, les deux dernières l'instabilité. Elles servent à se comparer à soi-même.

**Erreur fréquente** : en faire un objectif individuel.

**Durée** : 3 minutes.
:::

# Les cinq cycles Ops

## Quatre s'empilent, un observe

![](diagrams/empilement.dot){height=70%}

::: notes
**À dire** : LLMOps et AgentOps reposent sur DevOps. AIOps est d'une autre nature.

**Durée** : 4 minutes.
:::

## Un test pour reconnaître AIOps

> L'IA est-elle ce que je surveille, ou ce qui m'aide à surveiller ?

- Ce que je surveille : MLOps, LLMOps, AgentOps
- Ce qui m'aide : **AIOps**

::: notes
**À dire** : Une banque sans aucune application d'IA peut faire de l'AIOps.

**Question à poser** : Un agent supprime un mauvais fichier : quel cycle ?

**Durée** : 3 minutes.
:::

## La panne devient silencieuse

| Cycle | Panne typique |
|----|----------|
| DevOps | erreur 500 |
| MLOps | prédictions qui se dégradent |
| LLMOps | réponse fausse, code 200 |
| AgentOps | action dangereuse, bien exécutée |

::: notes
**À dire** : Plus on descend, moins la panne se voit.

**Question à poser** : Comment détecter une réponse fausse avec un code 200 ?

**Durée** : 3 minutes.
:::

## Un test unique ne suffit plus

| Prompt | 1 question | 40 questions |
|--------|-----|-----|
| bon, 95 % juste | 95 % | 99 % |
| dégradé, 70 % juste | **70 %** | 2 % |

Part des livraisons acceptées

::: notes
**À dire** : Le mauvais prompt passe sept fois sur dix avec une seule question. Seuil utilisé : 85 %.

**Question à poser** : Combien coûte cette barrière à chaque commit ?

**Durée** : 4 minutes.
:::

## Mini-lab 3 : critiquer trois schémas

- AWS, NVIDIA, Databricks
- Évaluation ? Retours ? Critère de passage ?
- Une qualité et un manque par schéma
- Durée : 30 minutes, à deux

::: notes
**À dire** : La bonne question : que ferait une équipe qui le suivrait à la lettre ?

**Durée** : 2 minutes.
:::

# L'usine de l'atelier

## Une forge, un exécuteur, un Docker séparé

![](diagrams/usine.dot){width=100%}

::: notes
**À dire** : L'exécuteur appelle la forge, pas l'inverse.

**Question à poser** : Pourquoi ne pas prêter le Docker du poste ?

**Durée** : 4 minutes.
:::

## Une isolation imparfaite

- Conteneur **privilégié** : droits étendus sur le noyau
- Démon sans root : risque réduit, pas annulé
- On démarre pour l'atelier, **puis on arrête**
- En entreprise : machines virtuelles jetables

::: notes
**À dire** : Ne pas minimiser. C'est un choix pour l'atelier, pas un modèle à copier.

**Durée** : 3 minutes.
:::

## Cinq tâches

![](diagrams/pipeline.dot){width=100%}

::: notes
**À dire** : Du moins cher au plus cher : 4 secondes pour le premier contrôle, près d'une minute pour tout.

**Question à poser** : Pourquoi signer après les tests d'intégration ?

**Durée** : 4 minutes.
:::

## Trois lignes qui évitent un accident

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="8-10"}
```

::: notes
**À dire** : Par défaut, Forgejo annule l'exécution en cours. Un déploiement s'arrêterait à mi-chemin.

**Question à poser** : GitHub fait-il pareil ?

**Durée** : 3 minutes.
:::

## Trois défauts que nos tests ne voyaient pas

- Recherche IPv6 inutile : des secondes perdues
- File de 5 connexions : 1 s de retard
- Déployeur qui accuse la mauvaise version

p95 : de **1 423** à **343 ms**

::: notes
**À dire** : Ces défauts étaient dans le code du cours. Un retard d'une seconde ronde trahit une connexion retentée.

**Question à poser** : Avez-vous déjà vu un retard d'exactement une seconde ?

**Durée** : 4 minutes.
:::

## Le fantôme qui bloque la file

- Usine arrêtée pendant une livraison
- L'exécution reste « en cours »
- La suivante attend sans fin
- **Tout verrou doit expirer**

::: notes
**À dire** : Rappeler le chapitre 02 : tout appel a un délai. Tout verrou aussi.

**Durée** : 3 minutes.
:::

# Diagnostiquer

## Où est le défaut ?

![](diagrams/diagnostic.dot){height=72%}

::: notes
**À dire** : Trois questions, dans cet ordre.

**Question à poser** : Que faites-vous d'un test qui échoue une fois sur cinq ?

**Durée** : 4 minutes.
:::

## Incident : vert ici, rouge là-bas

- Le même code, trois échecs sur le serveur
- Un défaut dans le **code**
- Un défaut dans le **test**
- Un défaut dans l'**environnement**
- Durée : 30 minutes

::: notes
**À dire** : Dossier `incident`. Faire dire quel message égare.

**Erreur fréquente** : ajouter le fuseau au pipeline pour le rendre vert.

**Durée** : 3 minutes.
:::

## GOV.UK : de 3 jours à une demi-journée

- 50 applications, livrées à la main
- Essai : 2 applications, 1 mois, règle d'arrêt
- Norme de tests : 156 commentaires
- Aucun incident attribué à la méthode

::: notes
**À dire** : « Passer au déploiement continu est facile. Dire quand il est sûr est difficile. » Récit de l'équipe elle-même : source à lire avec recul.

**Question à poser** : L'absence d'incident prouvait-elle quelque chose ?

**Durée** : 4 minutes.
:::

# À vous

## L'atelier : le juge de déploiement

1. Exécuter le pipeline et lire chaque tâche
2. Ajouter analyse et tests d'intégration
3. Publier et déployer
4. Écrire le juge : promouvoir, revenir, attendre

Durée : 3 heures

::: notes
**À dire** : Présenter le contrat : mesures en entrée, décision et code de sortie.

**Durée** : 2 minutes.
:::

## À retenir

- Construire une fois, déployer une empreinte
- Entrer en production par paliers
- Le silence n'est pas un succès
- Le budget d'erreur décide
- Plus d'IA, pannes plus silencieuses

::: notes
**À dire** : Faire reformuler chaque ligne par un étudiant.

**Durée** : 3 minutes.
:::
