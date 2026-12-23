# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Fondamental |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitres 01 et 02, Git, Docker, tests unitaires |
| Chapitres liés | 25 (déploiement), 26 (MLOps), 28 (LLMOps), 29 (AgentOps), 30 (AIOps) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les étapes et les artefacts des cinq cycles Ops | Compléter la matrice comparative |
| Expliquer | Expliquer pourquoi AIOps diffère des quatre autres cycles | Classer huit situations sans erreur |
| Développer | Développer un pipeline CI/CD complet | Une erreur injectée bloque la livraison |
| Diagnostiquer | Diagnostiquer un pipeline en échec | Distinguer défaut de code, de test et d'environnement |
| Concevoir | Concevoir une stratégie de retour arrière | Retour à la version précédente démontré |

# Le problème

Votre API du chapitre 02 fonctionne. Vous corrigez une ligne : le délai accordé au modèle passe de 30 secondes à un quart de seconde, « pour être plus réactif ». Vos tests passent. Vous copiez le code sur le serveur et vous partez déjeuner.

À votre retour, plus une seule question n'obtient de réponse. En test, le modèle répond en quelques millisecondes. En production, il lui faut 300 ms.

Trois questions embarrassantes suivent. Quelle version tournait ce matin ? Comment la remettre ? Et pourquoi personne n'a-t-il été prévenu ?

**La question de ce chapitre** : comment livrer souvent, sans que chaque livraison soit un pari ?

Ce scénario n'est pas une fable. Vous allez le provoquer dans l'atelier, et le voir arrêté dix secondes après le début du déploiement, alors qu'une demande sur dix seulement est touchée.

# Concepts

## Du commit à la production, puis retour

**La question.** Un changement est écrit. Que doit-il se passer avant qu'un utilisateur le voie ?

**L'intuition.** Une chaîne de contrôle dans une usine. Chaque poste vérifie une chose et peut arrêter la chaîne. L'image a une limite : dans une usine, le produit fini s'en va. Ici, il revient, sous forme de mesures et d'incidents.

![Le cycle DevOps, avec ses retours](diagrams/cycle.dot){#fig:cycle width=100%}

**DevOps** réunit ceux qui écrivent le logiciel (*development*) et ceux qui l'exploitent (*operations*). Le mot désigne une façon de travailler, pas un outil ni un poste. Deux pratiques la rendent concrète :

- **Intégration continue** (CI) : chaque changement est fusionné souvent, puis construit et testé automatiquement.
- **Livraison continue** (CD) : chaque changement accepté *peut* partir en production à tout moment. Si le départ est lui aussi automatique, on parle de **déploiement continu**.

Le programme qui enchaîne ces étapes s'appelle un **pipeline**.

::: attention
Les deux sens de « CD » se confondent sans cesse. Posez toujours la question : « Faut-il encore cliquer pour livrer ? » Oui : livraison continue. Non : déploiement continu.
:::

Chaque étape produit un **artefact**, c'est-à-dire un résultat que l'étape suivante consomme.

| Étape | Artefact | Outil utilisé ici | Panne typique |
|-----|------|------|---------|
| Planifier | demande décrite et mesurable | tickets de la forge | besoin flou, « c'est fini » discuté |
| Coder | commit | Git | secret oublié dans le code |
| Construire | image de conteneur | Docker | dépendance non figée |
| Tester | compte rendu | `unittest`, Ruff | test instable |
| Publier | image signée et inventaire | registre, Cosign, Syft | étiquette écrasée |
| Déployer | nouvelle version servie | `deployer.py` | configuration différente |
| Superviser | mesures et alertes | chapitre 22 | personne ne regarde |

## Un pipeline est un graphe

**La question.** Quatre tâches : analyser, tester, construire, déployer. Lesquelles peuvent tourner en même temps ?

Analyser et tester ne dépendent de rien : elles partent ensemble. Construire attend les deux. Déployer attend la construction. Vous venez de dessiner un **graphe orienté sans cycle** : des tâches, des flèches, aucun retour en arrière.

Calculons à la main. Les durées sont 0,2 s, 0,3 s, 0,2 s et 0,1 s.

- L'une après l'autre : 0,2 + 0,3 + 0,2 + 0,1 = **0,8 s**.
- Avec le graphe : max(0,2 ; 0,3) + 0,2 + 0,1 = **0,6 s**.

Un moteur de pipeline tient en trente lignes :

```{include="examples/03/exemples-cours/01_pipeline.py" lignes="14-30"}
```

L'exécution confirme le calcul, puis montre ce qu'un test rouge provoque :

```text
sain   : {'analyser': 'réussie', 'tester': 'réussie', 'construire': 'réussie', 'deployer': 'réussie'} en 0.6 s
défaut : {'analyser': 'réussie', 'tester': 'échouée', 'construire': 'sautée', 'deployer': 'sautée'}
```

::: arret
Vous ajoutez dix machines à ce pipeline. Quelle durée minimale obtiendrez-vous ?
:::

::: reponse
0,6 s, comme avant. La durée est celle du plus long chemin : tester, construire, déployer. On l'appelle le **chemin critique**. Pour aller plus vite, il faut raccourcir une tâche de ce chemin, pas acheter des machines.
:::

**Un vrai pipeline** suit le même principe. Seule la notation change :

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="17-29"}
```

Quatre mots suffisent pour lire presque tous les outils du marché :

- **déclencheur** (`on`) : l'événement qui lance le pipeline ;
- **tâche** (`jobs`) : un travail isolé, dans une machine ou un conteneur neuf ;
- **étape** (`steps`) : une commande dans cette tâche ;
- **exécuteur** (`runs-on`) : le programme qui fournit la machine.

Une tâche ne garde rien de la précédente : ni fichier, ni variable. Ce qu'elle doit transmettre passe par une **sortie** (`outputs`) ou par un registre.

## Construire une fois, déployer la même chose

**La question.** Vous testez une image, puis vous la reconstruisez pour la production. Avez-vous testé ce que vous livrez ?

Non. Entre les deux constructions, une dépendance a pu changer. La règle est donc : **une seule construction**, et le même objet traverse toutes les étapes.

Reste à désigner cet objet sans ambiguïté. Une image a deux noms :

- une **étiquette**, comme `assistant:1`, que l'on peut déplacer vers un autre contenu ;
- une **empreinte**, comme `sha256:5d30…`, calculée à partir du contenu.

```{include="examples/03/exemples-cours/02_empreinte.py" lignes="7-11"}
```

```text
testée    : sha256:e06f72312415 code correct
étiquette : sha256:4e880aab1281 code jamais testé
empreinte : sha256:e06f72312415 code correct
```

La même étiquette désigne maintenant un code que personne n'a testé. L'empreinte, elle, ne peut pas mentir : un autre contenu donnerait une autre empreinte.

::: retenir
On **teste**, on **signe** et on **déploie** une empreinte. L'étiquette sert aux humains.
:::

## Prouver d'où vient une image

**La question.** Quelqu'un dépose une image dans votre registre. Comment la production sait-elle qu'elle vient de votre pipeline ?

Une **signature** répond. Le pipeline signe l'empreinte avec une **clé privée**, qu'il est seul à posséder. La production vérifie avec la **clé publique**, que tout le monde peut lire.

Nous avons déposé une image quelconque dans le registre, puis lancé la vérification. Réponse réelle de Cosign, code de sortie 10 :

```text
Error: no signatures found
```

Le second document joint est l'**inventaire des composants**, ou SBOM (*software bill of materials*). C'est la liste des bibliothèques contenues dans l'image. Le jour où une faille est annoncée, vous cherchez dans cette liste au lieu d'ouvrir chaque image.

::: attention
**Un piège de confidentialité.** Dans son mode courant, Cosign inscrit chaque signature dans un journal *public* sur Internet. C'est utile pour un logiciel libre. Pour un projet interne, cela publie son existence et le nom de l'image. Notre pipeline crée donc une configuration sans aucun service en ligne. Nous l'avons essayée sur un réseau coupé d'Internet : la signature fonctionne.
:::

Le cadre **SLSA** décrit des niveaux de confiance dans la construction : L1, la provenance existe ; L2, elle est signée par une plateforme hébergée ; L3, la plateforme elle-même résiste à une falsification. Notre atelier signe l'image et son inventaire. Il ne produit pas de provenance SLSA : il n'atteint donc aucun de ces niveaux, et il faut le dire.

## Déployer sans parier

**La question.** Tous les tests sont verts. Que peut-il encore arriver ?

Tout ce qui n'existe qu'en production : le vrai modèle, plus lent, les vraies données, la vraie charge. Le test ultime est donc la production elle-même. L'astuce consiste à n'y exposer que peu de monde.

| Stratégie | Principe | Retour arrière | Prix |
|------|---------|------|------|
| Remplacement | on arrête l'ancienne, on démarre la nouvelle | redéployer l'ancienne, lent | coupure de service |
| Progressif par copie (*rolling*) | on remplace les copies une à une | refaire le chemin inverse | deux versions mêlées |
| Bleu-vert | deux environnements, on bascule d'un coup | rebasculer, immédiat | deux environnements |
| Canari | une petite part du trafic d'abord | ramener la part à zéro | il faut mesurer |

Le mot **canari** vient des mines de charbon, où l'oiseau réagissait au gaz avant les mineurs.

Notre déployeur combine les deux dernières. Bleu et vert existent en même temps, et le trafic glisse de l'un à l'autre : 10 %, 50 %, 100 %.

![Déploiement progressif avec retour arrière automatique](diagrams/canari.puml){#fig:canari width=88%}

L'aiguillage est un serveur nginx. Sa configuration est écrite par cette fonction :

```{include="fil-rouge/livraison/deployer.py" lignes="87-89"}
```

La directive `split_clients` tire au sort une version pour chaque requête. À chaque palier, le déployeur envoie 200 requêtes, range les résultats par version, puis décide :

```{include="fil-rouge/livraison/deployer.py" lignes="148-159"}
```

Lisez l'ordre des questions. D'abord : « ai-je reçu des réponses ? » Ensuite seulement : « sont-elles bonnes ? » Une candidate **muette** ne produit aucune erreur. Un programme naïf la déclarerait parfaite.

Voici le délai trop court de l'introduction, livré pour de vrai :

```text
18:35:06 En place : bleu, p95 324 ms. Candidate : vert.
18:35:15   palier 10 %  bleu  171 requêtes    0.0% d'erreurs  p95 324 ms
18:35:15   palier 10 %  vert   29 requêtes  100.0% d'erreurs  p95 267 ms
18:35:16 RETOUR ARRIÈRE au palier 10 % : 100.0% d'erreurs, pour 1% admis. Tout le trafic revient à bleu.
```

Analyse statique, tests unitaires, tests d'intégration, signature : tout était vert. Seule la production pouvait montrer ce défaut.

::: arret
La candidate a un p95 de 267 ms, *meilleur* que les 324 ms de la version en place. Pourquoi n'est-ce pas une bonne nouvelle ?
:::

::: reponse
Elle échoue plus vite qu'elle ne réussirait. Elle abandonne à 250 ms, avant la réponse du modèle. Une latence ne se lit jamais sans le taux d'erreur à côté.
:::

### Combien de requêtes avant de conclure ?

Avec 10 % de 200 requêtes, la candidate en reçoit une vingtaine. Est-ce assez ?

Supposons un défaut qui touche 1 % des demandes. La probabilité de ne rien voir en 20 requêtes est 0,99²⁰, soit 82 %. On ne le voit donc que **18 fois sur 100**. Pour le voir 95 fois sur 100, il faut 299 requêtes.

```text
défaut touchant   requêtes nécessaires   vu avec 20 requêtes
           50%                      5                  100%
           10%                     29                   88%
            5%                     59                   64%
            1%                    299                   18%
```

L'erreur inverse existe aussi. Un seul échec sur 20 fait 5 %, bien au-dessus du seuil de 1 %. Une version *saine*, avec 0,2 % d'échecs ordinaires, serait alors refusée à tort dans 3,9 % des cas.

::: retenir
Un petit canari attrape les gros défauts, pas les petits. Un bon déployeur connaît donc **trois** réponses : promouvoir, revenir, et *attendre, je ne sais pas encore*. C'est le sujet de l'atelier.
:::

### Ce que le retour arrière ne répare pas

Revenir à l'ancien code est facile. Revenir à d'anciennes **données** ne l'est pas. Si la nouvelle version a supprimé une colonne, l'ancienne ne démarre plus.

On procède donc en plusieurs livraisons. C'est la méthode **étendre, puis réduire** :

1. ajouter la nouvelle colonne, sans toucher à l'ancienne ;
2. livrer un code qui écrit dans les deux ;
3. recopier les anciennes lignes ;
4. livrer un code qui ne lit que la nouvelle ;
5. supprimer l'ancienne, plus tard, quand aucun retour n'est plus envisagé.

À chaque étape, la version d'avant et celle d'après fonctionnent ensemble. C'est obligatoire : pendant un canari, **elles tournent en même temps sur la même base**.

## Combien de pannes a-t-on le droit d'avoir ?

**La question.** Les développeurs veulent livrer. Les exploitants veulent que rien ne bouge. Qui arbitre ?

Un nombre, décidé à l'avance. Trois sigles à distinguer :

- **SLI**, l'indicateur : ce que l'on mesure. *Part des demandes réussies.*
- **SLO**, l'objectif : la valeur visée. *99,5 % sur 30 jours.*
- **SLA**, l'engagement : le contrat avec le client, avec ses pénalités. *Moins exigeant que le SLO, pour garder une marge.*

L'objectif n'est pas 100 %. Il autorise donc 0,5 % d'échecs. C'est le **budget d'erreur**. Pour 600 000 demandes par mois : 600 000 × 0,005 = **3 000 échecs permis**.

La règle qui en découle met fin à la dispute, comme l'explique le livre SRE de Google : tant qu'il reste du budget, on livre. Quand il est vide, on cesse de livrer des nouveautés et on répare.

La **vitesse de consommation** indique l'urgence. À la vitesse 1, le budget dure exactement 30 jours.

```{include="examples/03/exemples-cours/04_budget_erreur.py" lignes="11-13"}
```

```text
journée calme    0.3% d'échecs, vitesse 0.6, budget vide en 50 jours
nouvelle version 5.0% d'échecs, vitesse 10.0, budget vide en 3 jours
```

::: question
Un service affiche 99,9 % de demandes réussies. Ses utilisateurs se plaignent. Que mesure-t-il peut-être mal ?
:::

::: reponse
Peut-être qu'une réponse lente, vide ou fausse compte comme une réussite. Avec un modèle de langage, c'est le cas courant : le code HTTP vaut 200 et la réponse est absurde. L'indicateur doit décrire ce que vit l'utilisateur.
:::

## Décrire la production au lieu de la modifier

**La question.** Qui sait, exactement, ce qui tourne sur votre serveur ?

Si l'on modifie un serveur à la main, la réponse est « personne ». L'**infrastructure as code** (IaC) décrit les serveurs, réseaux et services dans des fichiers, versionnés comme du code. Vos `compose.yaml` en sont déjà.

Deux styles s'opposent :

| | Impératif | Déclaratif |
|------|---------|---------|
| Vous écrivez | des ordres : « crée deux copies » | un état : « deux copies existent » |
| Relancé deux fois | quatre copies | toujours deux copies |
| Exemple | script shell | Compose, Terraform, Kubernetes |

Le style déclaratif est **idempotent**, comme les clés du chapitre 02 : répéter ne change rien.

**GitOps** pousse l'idée jusqu'au bout. Un agent compare en permanence l'état décrit dans Git à l'état réel, puis corrige l'écart.

![GitOps : une boucle qui corrige les écarts](diagrams/gitops.dot){#fig:gitops width=80%}

Le projet OpenGitOps énonce quatre principes : l'état voulu est **déclaratif**, il est **versionné et immuable**, il est **tiré automatiquement** par des agents, et il est **réconcilié en continu**.

Le cœur de la boucle est une simple comparaison :

```{include="examples/03/exemples-cours/03_gitops.py" lignes="7-14"}
```

Déroulons cinq passages :

```text
2. même description
   rien à faire
3. quelqu'un a modifié la production à la main
   modifier  api           {'image': 'sha256:aaa', 'copies': 2}
4. un commit change l'image
   modifier  api           {'image': 'sha256:bbb', 'copies': 2}
5. retour arrière : on annule le commit
   modifier  api           {'image': 'sha256:aaa', 'copies': 2}
```

Au passage 3, la modification manuelle est effacée. Au passage 5, le retour arrière est un simple `git revert`.

::: attention
Notre pipeline **pousse** vers la production : il en possède les droits. En GitOps, un agent placé dans la production **tire** la description. Le pipeline n'a plus besoin d'aucun accès. Nous n'utilisons donc pas GitOps ici, et le chapitre 25 le mettra en place.
:::

## Mesurer sa façon de livrer

**La question.** « Nous livrons mieux qu'avant. » Comment le prouver ?

Le programme de recherche **DORA** propose cinq mesures [@harvey2026dora].

| Mesure | Question | Groupe |
|--------|----------|-----|
| Délai de livraison | combien de temps entre le commit et la production ? | débit |
| Fréquence de déploiement | combien de livraisons par période ? | débit |
| Rétablissement après un déploiement raté | combien de temps pour réparer ? | débit |
| Taux d'échec des changements | quelle part exige une intervention immédiate ? | instabilité |
| Taux de reprise | quelle part des déploiements est imprévue, due à un incident ? | instabilité |

L'exemple `06_dora.py` les calcule sur deux journaux *fictifs*, écrits pour l'exercice :

```text
Avant : livraisons groupées, à la main
   délai de livraison (médiane, h)  109.00
   déploiements par semaine         1.50
   taux d'échec                     0.33
Après : petites livraisons automatiques
   délai de livraison (médiane, h)  3.00
   déploiements par semaine         6.00
   taux d'échec                     0.06
```

L'intuition dit que livrer plus souvent casse plus souvent. DORA rapporte l'inverse : vitesse et stabilité vont ensemble dans la plupart des équipes. L'explication est la **taille** : un petit changement se comprend, se teste et s'annule plus facilement qu'un gros.

DORA met aussi en garde : une mesure transformée en objectif sera contournée. Ces cinq nombres servent à une équipe pour se comparer à elle-même, jamais à classer des personnes.

## Les cinq cycles Ops

**La question.** Votre application contient un modèle. Le pipeline précédent suffit-il ?

Il reste nécessaire. Il ne suffit plus, car de nouveaux objets changent, et ils ne changent pas comme du code.

| Cycle | Ce que l'on exploite | Question centrale | Chapitre |
|-----|--------|-----------|---|
| **DevOps** | un logiciel | Comment livrer vite et de façon fiable ? | 03, 25 |
| **MLOps** | un modèle que l'on entraîne | Comment garder un modèle juste quand les données changent ? | 26 |
| **LLMOps** | une application fondée sur un LLM | Comment maîtriser qualité, coût et sécurité de réponses variables ? | 28 |
| **AgentOps** | un agent qui agit | Comment contrôler des décisions et des actions en chaîne ? | 29 |
| **AIOps** | le système d'information | Comment l'IA aide-t-elle à détecter et à résoudre les incidents ? | 30 |

![Quatre cycles s'empilent, le cinquième les observe](diagrams/empilement.dot){#fig:empilement width=88%}

**Pourquoi AIOps est à part.** Dans les quatre premiers, l'IA est l'objet que l'on exploite, ou l'objet que l'on livre. Dans AIOps, l'IA est l'*outil* de l'exploitant. Une banque sans aucune application d'IA peut faire de l'AIOps. Le test tient en une question : *« L'IA est-elle ce que je surveille, ou ce qui m'aide à surveiller ? »*

### Ce qui change d'un cycle à l'autre

| | DevOps | MLOps | LLMOps | AgentOps | AIOps |
|-----|-----|-----|-----|-----|-----|
| On versionne | code | + données, modèle | + prompt, index, modèle distant | + outils, droits, budgets | règles, modèles de détection |
| Déclencheur | commit | commit, dérive | commit, nouveau modèle du fournisseur | commit, incident | alerte, écart |
| Test | vrai ou faux | score sur un jeu de test | score sur des questions | réussite en simulation | alertes justes et fausses |
| Retour arrière | image d'avant | modèle d'avant | prompt *et* modèle d'avant | version d'avant, **et actions à annuler** | règle d'avant |
| Panne typique | erreur 500 | prédictions qui se dégradent sans erreur | réponse fausse, code 200 | boucle, action dangereuse | trop de fausses alertes |

Lisez la ligne « Panne typique ». Plus on va vers la droite, plus la panne est **silencieuse**.

### Pourquoi un test ne suffit plus

Un test classique donne toujours la même réponse. Un modèle, non. Imaginez un prompt qui répond juste 95 fois sur 100, et une version dégradée qui tombe à 70. Que vaut une seule question de contrôle ?

```text
part des livraisons acceptées, sur 10 000 essais
prompt                un seul test   40 questions
bon, 95 % juste                95%            99%
dégradé, 70 % juste            70%             2%
```

Avec une seule question, le mauvais prompt passe **7 fois sur 10**. Avec 40 questions et un seuil de 85 %, il ne passe plus que 2 fois sur 100. Voilà la première différence concrète entre DevOps et LLMOps : le test devient une **barrière statistique**.

::: question
Classez ces quatre situations. (a) Le fournisseur retire le modèle que vous appelez. (b) Un détecteur regroupe 200 alertes en une seule cause. (c) Un agent supprime un mauvais fichier. (d) Une prédiction de ventes se dégrade après un changement de gamme.
:::

::: reponse
Le cas (a) relève de LLMOps. Le (b), d'AIOps : l'IA aide l'exploitant. Le (c), d'AgentOps : une action est à annuler. Le (d), de MLOps : les données ont dérivé.
:::

# Architecture

L'atelier reproduit une usine logicielle entière sur votre poste.

![L'usine de l'atelier : forge, exécuteur et Docker séparé](diagrams/usine.dot){#fig:usine width=100%}

Une **forge** héberge les dépôts Git, le registre d'images et les pipelines. Un **exécuteur** lui demande du travail, puis lance les tâches. Remarquez le sens de la flèche : l'exécuteur appelle la forge. La forge n'a donc pas besoin d'accéder à la machine qui exécute.

**Pourquoi un second Docker ?** Les tâches construisent des images : il leur faut un moteur Docker. La solution facile consiste à leur prêter celui de votre poste. Ce serait donner à n'importe quel commit le contrôle complet de votre machine : il suffirait de lancer un conteneur qui monte votre disque. Nous démarrons donc un moteur **séparé**, dans son propre conteneur.

::: attention
**Cette isolation est imparfaite.** Un moteur Docker dans un conteneur exige un conteneur *privilégié*, qui garde des droits étendus sur le noyau du poste. Son démon tourne sans être root, ce qui réduit le risque sans l'annuler. De plus, il écoute sans chiffrement sur le réseau de l'atelier. Démarrez l'usine pour l'atelier, puis arrêtez-la. En entreprise, on place les exécuteurs dans des machines virtuelles dédiées et jetables.
:::

# Workflow complet

**Dossiers** : `examples/03/workflows/usine` pour l'usine, `fil-rouge/livraison` pour le pipeline.

![Le pipeline du fil rouge](diagrams/pipeline.dot){#fig:pipeline width=100%}

**Nœud 1, `controler`.** Trois contrôles, du plus rapide au plus lent. *Entrée* : le commit. *Sortie* : rien, sinon le droit de continuer. *Panne provoquée* : une clé d'accès factice laissée dans un fichier. Réponse : `leaks found: 1`, arrêt en 3 secondes.

::: attention
Gitleaks arrête la livraison, mais le secret est déjà dans l'historique de la forge. Il faut le **révoquer**. Le retirer du code ne suffit pas.
:::

**Nœud 2, `construire`.** Construit une image, la publie, puis transmet son *empreinte* :

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="46-51"}
```

**Nœud 3, `integrer`.** Télécharge l'image par son empreinte, démarre une base PostgreSQL neuve et lance les tests de contrat du chapitre 02 contre l'ensemble. Tout l'environnement est jeté à la fin, même en cas d'échec :

```{include="fil-rouge/livraison/deployer.py" lignes="67-82"}
```

**Nœud 4, `signer`.** Placé *après* les tests d'intégration : on ne signe que ce qui a réussi. La signature veut dire « cette image a passé tous nos contrôles ».

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="77-83"}
```

**Nœud 5, `deployer`.** Vérifie la signature, puis applique la [](#fig:canari). *Entrée* : une empreinte signée. *Sortie* : la candidate en place, ou le retour arrière et un pipeline rouge.

Voici une livraison saine, en 64 secondes au total :

```text
18:18:34   palier 10 %  vert  177 requêtes    0.0% d'erreurs  p95 331 ms
18:18:34   palier 10 %  bleu   23 requêtes    0.0% d'erreurs  p95 325 ms
18:18:43   palier 50 %  vert   98 requêtes    0.0% d'erreurs  p95 329 ms
18:18:43   palier 50 %  bleu  102 requêtes    0.0% d'erreurs  p95 335 ms
18:18:53   palier 100 % bleu  200 requêtes    0.0% d'erreurs  p95 347 ms
18:18:54 bleu est en place. vert reste démarrée pour un retour immédiat.
```

**Une seule livraison à la fois.** Le début du fichier contient trois lignes décisives :

```{include="fil-rouge/livraison/.forgejo/workflows/livraison.yaml" lignes="8-10"}
```

Par défaut, Forgejo **annule** l'exécution en cours quand un nouveau commit arrive. Pour des tests, c'est une économie. Pour un déploiement, c'est un danger : il s'arrêterait à mi-chemin, avec un trafic partagé entre deux versions. Nous l'avons constaté en publiant trois commits de suite : les deux premiers ont été annulés.

::: {.panne titre="Provoquer la panne, l'expliquer, la corriger"}
**Le fantôme qui bloque la file.** Arrêtez l'usine pendant une livraison, puis redémarrez-la et publiez. Rien ne part.

*Cause* : l'exécution interrompue est toujours notée « en cours ». Elle garde la place dans le groupe `production`, et la suivante attend.

*Correction* : la forge abandonne une tâche dont l'exécuteur ne donne plus de nouvelles. Le délai est de 10 minutes par défaut. `compose.yaml` le ramène à une minute.

*Leçon* : tout verrou a besoin d'une date d'expiration.
:::

## Trois défauts que le pipeline nous a révélés

En préparant ce chapitre, nous avons livré l'API du chapitre 02. Elle passait tous ses tests. La production a pourtant montré ceci.

| Symptôme | Cause | Correction |
|---------|---------|--------|
| jusqu'à six secondes d'attente juste après un changement d'aiguillage | nginx cherchait aussi des adresses IPv6, inexistantes ici | `ipv6=off` dans l'aiguillage |
| quelques requêtes retardées d'exactement une seconde | la file d'attente du serveur Python n'accepte que 5 connexions, les autres sont rejetées puis retentées | file portée à 128 |
| candidate accusée alors que *tout* échouait | le déployeur ne vérifiait pas d'abord la version en place | il refuse de déployer sur une production déjà en panne |

Les deux premiers se cumulaient : au palier 10 %, le p95 de la version *saine* atteignait 1 423 ms. Après correction, il est de 343 ms. Sans cette enquête, le déployeur aurait pu refuser de bonnes versions. Un retard d'une seconde *ronde* est un indice à mémoriser : c'est le délai avant qu'un système retente une connexion restée sans réponse.

::: arret
La troisième correction a un défaut. Imaginez que la candidate soit justement le correctif de la panne. Que se passe-t-il ?
:::

::: reponse
Elle est refusée. Il faut une voie d'urgence : revenir à la version d'avant avec `deployer.py revenir`, ou autoriser explicitement le déploiement. Cette voie doit laisser une trace et ne jamais devenir une habitude.
:::

# Technologies

**Forgejo** est pratiqué dans ce cours : il est libre, léger et s'exécute sur votre poste. **GitHub** et **GitLab** sont comparés. Les autres sont à connaître de nom.

<!-- acteurs forge,ci-cd : Forges et outils de CI/CD -->

<!-- acteurs chaine-livraison : Outils de contrôle et de signature -->

## La même idée, trois écritures

Les fichiers se rangent dans `.forgejo/workflows/`, dans `.github/workflows/`, ou à la racine dans `.gitlab-ci.yml`.

| Notion | Forgejo Actions | GitHub Actions | GitLab CI |
|------|--------|--------|--------|
| Tâche attendue | `needs` | `needs` | `needs`, ou l'ordre des `stages` |
| Choix de l'exécuteur | `runs-on` | `runs-on` | `tags` |
| Durée maximale | `timeout-minutes` | `timeout-minutes` | `timeout` |
| Une livraison à la fois | `concurrency`, pour tout le fichier | `concurrency`, par fichier ou par tâche | `resource_group`, par tâche |
| Annulation automatique | active par défaut | à demander | `interruptible`, à demander |

::: attention
Forgejo ressemble beaucoup à GitHub Actions, sans être identique. Sa documentation le dit clairement. L'exemple de la dernière ligne suffit : le même fichier annule un déploiement chez l'un, pas chez l'autre.
:::

**Lequel choisir ?**

- Code déjà hébergé sur GitHub ou GitLab : l'outil intégré. Le changement coûterait plus qu'il ne rapporte.
- Code qui ne doit pas sortir : Forgejo ou GitLab, installés chez vous.
- Dans tous les cas : gardez la logique dans des **scripts** que le pipeline appelle. `deployer.py` fonctionne avec n'importe quel outil, et sur votre poste.

# Référence technique

## Anatomie d'un workflow Forgejo

| Clé | Rôle | Remarque |
|--------|---------|------------|
| `on.push.branches` | déclenche sur ces branches | sans filtre : toutes |
| `on.pull_request` | déclenche sur une proposition | jamais de secret pour un dépôt dupliqué inconnu |
| `on.schedule` | déclenche à heure fixe | syntaxe cron |
| `on.workflow_dispatch` | déclenche à la main | utile pour un retour arrière |
| `env` | variables communes | visibles dans les journaux |
| `jobs.<id>.needs` | tâches à attendre | crée le graphe |
| `jobs.<id>.outputs` | valeurs transmises | texte court, jamais un secret |
| `jobs.<id>.timeout-minutes` | durée maximale | toujours l'écrire |
| `steps[*].id` | nom de l'étape | nécessaire pour lire sa sortie |
| `steps[*].env` | variables de l'étape | le bon endroit pour un secret |

## Variables fournies à chaque tâche

| Variable | Contenu |
|-----------|-------------|
| `FORGEJO_SHA` | commit traité |
| `FORGEJO_REPOSITORY` | `compte/projet` |
| `FORGEJO_REF_NAME` | branche ou étiquette |
| `FORGEJO_SERVER_URL` | adresse de la forge |
| `FORGEJO_OUTPUT` | fichier où écrire les sorties, `nom=valeur` |
| `FORGEJO_TOKEN` | jeton temporaire, détruit à la fin de l'exécution |

## Commandes de l'usine

| Commande | Effet |
|------------|-------------|
| `./usine.sh demarrer` | démarre tout, crée les clés et les secrets la première fois |
| `./usine.sh pousser "message" source…` | publie une copie des sources, applique les fichiers `.patch` |
| `./usine.sh attendre COMMIT` | attend la fin, code 0 si le pipeline a réussi |
| `./usine.sh etat 10` | affiche les dix dernières tâches |
| `./usine.sh journal 9 4` | journal de la cinquième tâche de l'exécution 9 |
| `./usine.sh moteur ps` | commande Docker dans le moteur séparé |
| `./usine.sh arreter` | arrête sans rien effacer |
| `./usine.sh detruire` | efface conteneurs, données et clés |

## Signer et vérifier

```bash
# Configuration sans aucun service en ligne
cosign signing-config create --no-default-fulcio --no-default-oidc \
  --no-default-rekor --no-default-tsa --out local.json
cosign sign --yes --key env://COSIGN_CLE --signing-config local.json "$IMAGE@$EMPREINTE"
cosign verify --key cosign.pub --rekor-threshold=0 "$IMAGE@$EMPREINTE"
```

Essayé avec Cosign 3.1.7. L'option `--private-infrastructure`, encore citée dans de nombreux exemples, est dépréciée : `--rekor-threshold=0` la remplace.

::: attention
Même dans ce mode, Cosign affiche « Existence of the claims in the transparency log was verified offline ». Ne vous y fiez pas : aucun journal n'a été consulté. Seule la ligne sur la clé publique compte ici.
:::

## Repères pour un SLO

| Objectif | Budget sur 30 jours | Une panne d'une heure en consomme |
|-----|---------|------------|
| 99 % | 7 h 12 min | 14 % |
| 99,5 % | 3 h 36 min | 28 % |
| 99,9 % | 43 min | 139 % |
| 99,95 % | 22 min | 278 % |
| 99,99 % | 4 min 19 s | 1 389 % |

À 99,9 %, une seule panne d'une heure vide déjà le budget. Aucun humain ne répare en quatre minutes la nuit : au-delà de 99,9 %, le retour arrière doit être **automatique**.

## Méthode de diagnostic d'un pipeline rouge

![Trouver où se situe le défaut](diagrams/diagnostic.dot){#fig:diagnostic width=82%}

| Indice | Hypothèse à vérifier en premier |
|-----------|-------------|
| échoue une fois sur cinq | test dépendant de l'heure, de l'ordre ou de la charge |
| échoue depuis ce matin, sans commit | dépendance non figée, certificat ou jeton expiré |
| `not found` au téléchargement d'une image | droits du registre, ou étiquette supprimée |
| réussit après une seconde tentative | réseau, ou machine trop chargée |
| reste en attente | aucun exécuteur pour ce `runs-on`, ou file bloquée |
| échoue avec un code 137 | mémoire épuisée, processus tué |

# Sécurité

Un pipeline possède vos secrets, écrit dans votre registre et modifie votre production. C'est une cible de choix.

- **Secrets.** Placez-les dans la forge, transmettez-les par `env`, jamais dans `run` directement. Une valeur écrite dans la commande apparaît dans la liste des processus, et une valeur piégée pourrait devenir une commande.
- **Droits.** Un jeton par usage, avec le moins de droits possible. Le nôtre, `REGISTRE_JETON`, ne peut écrire que des images.
- **Propositions extérieures.** Le code d'un inconnu s'exécuterait chez vous. Exigez une approbation, et ne lui donnez aucun secret.
- **Versions.** Figez les images et les actions utilisées. Une action désignée par une branche peut changer sans vous prévenir.
- **Assistants de code.** Un agent qui écrit du code modifie aussi, s'il le peut, le pipeline qui le contrôle. Protégez le dossier `.forgejo/` par une relecture humaine.

# Coûts et performance

Nos durées, mesurées sur un poste à 16 threads, le 23 décembre 2026 :

| Livraison | Résultat | Durée |
|--------------|--------|---|
| la première, avec tous les téléchargements | réussie | 193 s |
| les suivantes, images déjà présentes | réussies | 45 à 69 s |
| secret oublié | arrêtée à la première tâche | 3 s |
| test unitaire rouge | arrêtée à la première tâche | 4 s |
| délai trop court | retour arrière au palier 10 % | 56 s |

Le premier contrôle coûte 4 secondes, le dernier près d'une minute. D'où la règle : **le moins cher d'abord**.

Le reste du coût se cache ailleurs :

- **Attente humaine.** Au-delà de quelques minutes, on passe à autre chose et l'on oublie l'échec.
- **Stockage.** Chaque commit laisse une image. Prévoyez une règle d'effacement qui épargne les versions récentes *et* celle qui tourne.
- **Appels de modèles.** Une barrière de 40 questions à chaque commit se paie. Ordre de grandeur, avec 1 500 jetons par question et un prix *supposé* de 1 € par million de jetons : 40 × 1 500 = 60 000 jetons, soit 0,06 € par commit. À 100 commits par jour : 6 €. Mettez vos propres prix.

# Étude de cas

**GOV.UK, de trois jours à une demi-journée** [@thorner2021continuous].

**Contexte.** Le site du gouvernement britannique repose sur une cinquantaine d'applications. Avant mai 2020, chaque déploiement était manuel. On les groupait donc, et un changement attendait trois jours en moyenne.

**Le vrai problème.** L'équipe raconte que passer au déploiement continu est facile, mais que dire *quand il est sûr* est difficile. Tant qu'un humain cliquait, chacun jugeait à sa façon. L'automatisation a obligé à écrire la règle.

**Ce qu'ils ont fait.**

1. Un essai d'un mois, sur 2 applications, avec une règle d'arrêt décidée d'avance : plus d'un incident, on arrête.
2. Un bouton pour geler les déploiements automatiques.
3. Un second mois, sur 5 applications de plus.
4. Une norme de tests commune, discutée publiquement : 156 commentaires de 14 développeurs.
5. Un audit de chaque application, puis un ordre de passage selon le travail à faire et la fréquence de livraison.

**Résultats annoncés, en août 2021.** Le délai moyen passe de 3 jours à une demi-journée. La moitié des applications sont converties, avec plus d'un mois d'avance. Aucun incident n'est attribué au déploiement continu.

**Limites.** C'est l'équipe qui raconte sa propre réussite. Les applications les plus difficiles restaient à faire, et l'objectif de fin septembre était de 70 %, pas de 100 %. L'article ne donne pas les cinq mesures DORA.

::: {.cas titre="À vous"}
1. L'absence d'incident pendant le premier mois prouvait-elle que la méthode était sûre ? L'équipe elle-même répond : pourquoi ?
2. Quelle application de votre organisation choisiriez-vous en premier ? Et en dernier ?
3. Rédigez une règle d'arrêt en une phrase, avec un nombre.
:::

::: reponse
Non : les premières applications avaient été choisies parce qu'on les jugeait faciles. L'échantillon était biaisé. C'est ce constat qui les a conduits à écrire une norme de tests.
:::

# Erreurs classiques

| Erreur | Conséquence | À faire |
|---------|---------|---------|
| Reconstruire l'image pour la production | on livre ce que l'on n'a pas testé | promouvoir l'empreinte testée |
| Déployer `latest` | personne ne sait ce qui tourne | déployer une empreinte |
| Relancer un pipeline rouge jusqu'au vert | un vrai défaut passe pour du hasard | isoler et réparer le test instable |
| Corriger l'environnement pour faire passer le test | le défaut reste en production | corriger le code ou déclarer la dépendance |
| Compter le silence comme un succès | une version muette est promue | exiger un nombre minimal de réponses |
| Ne jamais essayer le retour arrière | il échoue le jour utile | le jouer à chaque trimestre |
| Mettre la logique dans le YAML | impossible à essayer sur un poste | appeler un script testé |

# Synthèse

- Un pipeline est un **graphe** de contrôles, du moins cher au plus cher. Un échec arrête tout.
- On construit **une fois**. On teste, signe et déploie une **empreinte**.
- La production montre ce qu'aucun test ne voit. On y entre par **paliers**, en mesurant.
- Un déployeur honnête sait dire « **je ne sais pas encore** ».
- Le **budget d'erreur** décide s'il faut livrer ou réparer.
- DevOps, MLOps, LLMOps et AgentOps **s'empilent**. AIOps est l'IA au service de l'exploitant.
- Plus il y a d'IA, plus les pannes sont **silencieuses**.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Les mesures DORA : <https://dora.dev/guides/dora-metrics/>
- Budget d'erreur, livre SRE de Google : <https://sre.google/sre-book/embracing-risk/>
- Alerter sur un SLO : <https://sre.google/workbook/alerting-on-slos/>
- Principes GitOps : <https://opengitops.dev/>
- Niveaux SLSA : <https://slsa.dev/spec/v1.2/build-track-basics>
- Forgejo Actions, référence : <https://forgejo.org/docs/latest/user/actions/reference/>
- Forgejo, accès à Docker depuis une tâche : <https://forgejo.org/docs/latest/admin/actions/docker-access/>
- GitHub Actions, syntaxe : <https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax>
- GitLab CI, syntaxe : <https://docs.gitlab.com/ci/yaml/>
- Docker sans root : <https://docs.docker.com/engine/security/rootless/>
- Cosign : <https://docs.sigstore.dev/cosign/>
- nginx, `split_clients` : <https://nginx.org/en/docs/http/ngx_http_split_clients_module.html>
