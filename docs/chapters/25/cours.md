# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 12 h encadrées (cours 3 h, démonstration 2 h, pratique 6 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitres 03 (conteneurs et CI), 05 (servir un modèle), 22 (observabilité), 23 (sécurité) |
| Chapitres liés | 20 (exécution durable), 24 (porte de conformité), 26 et 28 (MLOps et LLMOps) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les objets Kubernetes utiles | Rôle de chacun énoncé |
| Expliquer | Expliquer la réconciliation GitOps | Prévoir l'effet d'une modification manuelle |
| Développer | Déployer la plateforme par GitOps | Déploiement complet depuis un dépôt vide |
| Diagnostiquer | Diagnostiquer un déploiement bloqué | Cause trouvée avec les événements |
| Concevoir | Concevoir une reprise après sinistre | Objectifs RPO et RTO tenus en exercice |

# Le problème

Vendredi, 17 h 40. Karim met à jour l'assistant sur le serveur. Il se connecte, arrête un conteneur, en lance un autre. Cela marche. Il rentre chez lui.

Samedi, 3 h. Le serveur redémarre après une mise à jour automatique. Le nouveau conteneur, lancé à la main, ne revient pas. Dimanche, une collègue tente de le relancer. Avec quelles options ? Quelle version ? Karim a tapé la commande vendredi. Elle n'est écrite nulle part.

Lundi, on veut une seconde machine, pour ne plus revivre cela. Personne ne sait décrire la première.

Karim n'a fait aucune faute de frappe. Son erreur est ailleurs : il a donné des **ordres**. Un ordre est exécuté une fois, puis oublié. Ce que l'on voulait, au fond, n'a été écrit nulle part.

![Un port ne demande pas ce qu'il y a dans la boîte. Il sait où la poser, et combien elle pèse](images/grue.jpg){#fig:grue width=62%}

**La question de ce chapitre** : comment décrire une plateforme entière, si bien qu'une machine puisse la construire, la réparer et la refaire sans nous ?

::: attention
**Tout a été exécuté** sur un vrai cluster K3s, dans une machine virtuelle ordinaire : 4 cœurs, 6 Gio de mémoire. Aucun droit d'administrateur sur votre poste. Une seule chose est simulée, et nous le redirons : la carte graphique. L'ordonnanceur, lui, est le vrai.
:::

# Concepts

## Commander, ou décrire ?

Reprenons l'histoire de Karim, en plus petit. Nous voulons trois copies d'un programme. Première méthode : je donne l'ordre d'en lancer trois. Seconde méthode : j'écris « je veux trois copies », et un programme compare sans cesse ce que je veux avec ce qui est (`01_boucle.py`).

```text
tour                0  1  2  3  4  5  6  7  8  9 10 11
j'ai commandé 3     3  3  3  2  2  2  0  0  0  3  3  3
je veux 3           3  3  3  3  3  3  3  3  3  3  3  3
```

Au tour 3, une copie meurt. Au tour 6, deux autres. La première ligne descend à zéro et y reste. Au tour 9, quelqu'un relance trois copies à la main, et tout semble réparé… jusqu'à la prochaine panne.

La seconde ligne ne bouge pas. Voici tout le secret :

```{include="examples/25/exemples-cours/01_boucle.py" lignes="21-25"}
```

Regarder, comparer, agir, recommencer. On appelle cela la **réconciliation**. Kubernetes est un ensemble de boucles comme celle-ci.

![La boucle de réconciliation. Elle ne s'arrête jamais](diagrams/boucle.dot){#fig:boucle width=88%}

::: question
Et si quelqu'un lance une quatrième copie à la main ?
:::

::: reponse
La boucle la retire. Elle ne sait pas que vous vouliez bien faire. Pour elle, quatre n'est pas trois. Retenez cette réponse : la moitié du chapitre en découle.
:::

## Les objets, un par un

**Kubernetes** fait tourner des conteneurs sur une ou plusieurs machines. On lui décrit des **objets**, en YAML. Un ensemble de machines gérées par lui s'appelle un **cluster**. Chaque machine est un **nœud**.

Ne les apprenez pas par cœur. Chacun répond à un ennui précis.

| Ennui | Objet | Ce qu'il fait |
|---------|-----|------------|
| Où tourne mon programme ? | **Pod** | un ou plusieurs conteneurs, placés ensemble sur un nœud. Il est jetable |
| Il meurt, et personne ne le relance | **Deployment** | maintient N copies d'une version, et passe d'une version à l'autre |
| Son adresse change à chaque relance | **Service** | une adresse et un nom fixes, devant toutes les copies prêtes |
| Il faut entrer depuis l'extérieur | **Ingress** | associe un nom de domaine à un Service |
| Ma base a besoin de **son** disque | **StatefulSet** | des pods numérotés, chacun avec son disque |
| Où est ce disque ? | **PersistentVolumeClaim** | « je demande 1 Gio », et le cluster le fournit |
| Mes réglages changent selon le lieu | **ConfigMap** | des valeurs, hors de l'image |
| Mon mot de passe | **Secret** | la même chose, avec des droits à part |
| Une maintenance peut tout arrêter | **PodDisruptionBudget** | « gardez-en toujours une debout » |
| Tout le monde parle à tout le monde | **NetworkPolicy** | qui peut joindre qui |

![Les objets de notre plateforme. En pointillés : « crée et surveille »](diagrams/objets.dot){#fig:objets width=92%}

Comment un Service trouve-t-il ses pods ? Par des **étiquettes**. Il cherche les pods marqués `app: api`. Ce lien est souple, et c'est un piège : une faute de frappe, et le Service ne désigne plus personne, sans aucune erreur. Notre outil de contrôle cherchera exactement cela.

::: question
En chapitre 03, nous avions `compose.yaml`. Qu'est-ce que Kubernetes apporte de plus ?
:::

::: reponse
Compose lance et relance des conteneurs sur **une** machine. Kubernetes choisit la machine, remplace une version sans coupure, retire du trafic une copie malade et ferme le réseau entre les programmes. Le prix : beaucoup plus de notions, et un système à surveiller. Une petite équipe, une machine, des coupures tolérées ? **Gardez Compose.** Ce n'est pas un renoncement.
:::

## Trois sondes, trois questions différentes

Votre programme tourne. Va-t-il bien ? Kubernetes le lui demande, avec des **sondes**.

| Sonde | Question | Si la réponse est non |
|------|----------|-----------|
| **startup** | as-tu fini de démarrer ? | on attend. Trop long : on tue |
| **liveness** | es-tu coincé ? | on **tue** le conteneur |
| **readiness** | puis-je t'envoyer du travail ? | on cesse de lui en envoyer. On ne le tue pas |

Voici l'erreur la plus répandue. La sonde de vie appelle une route qui teste aussi la base. La base tombe. Que se passe-t-il ? (`03_sondes.py`)

```text
panne de la base    la sonde de vie teste la base     elle teste l'API seule
      20 s           0 redémarrages,   20 s d'arrêt      0 redémarrage,    20 s d'arrêt
      60 s           2 redémarrages,   65 s d'arrêt      0 redémarrage,    60 s d'arrêt
     300 s           5 redémarrages,  300 s d'arrêt      0 redémarrage,   300 s d'arrêt
     600 s           7 redémarrages,  815 s d'arrêt      0 redémarrage,   600 s d'arrêt
```

L'API n'avait rien. On l'a tuée sept fois. Et quand la base revient, l'API n'est pas là : Kubernetes attend de plus en plus avant chaque relance, 10 s, 20 s, 40 s, jusqu'à cinq minutes [@kubernetes2026lifecycle]. Dix minutes de panne en deviennent quatorze.

Lisez aussi la troisième ligne : à 300 s, aucun dégât. C'est de la **chance** : la relance est tombée au bon moment. Un défaut qui ne se voit pas à tous les coups reste un défaut.

Notre API avait une seule route, `/sante`. Elle en a maintenant deux :

```{include="fil-rouge/api/assistant/web.py" lignes="42-49"}
```

`/sante` répond toujours : « je suis vivante ». `/pret` interroge la base : « je suis utile ». Un test arrête la base et vérifie les deux réponses : 200 et 503.

::: minilab
**Mini-lab 1 : sondes et ressources (30 min).** `examples/25/mini-labs/1-sondes`. Un serveur de modèle charge pendant 90 secondes. Avec les réglages fournis, il ne démarrera **jamais**. Trouvez pourquoi avant de lancer le test.
:::

## Requests et limits : réserver, et plafonner

Deux nombres, que l'on confond toujours.

- **requests** : ce que je réserve. L'**ordonnanceur**, la partie de Kubernetes qui choisit un nœud, ne regarde que cela.
- **limits** : le plafond. Au-delà du processeur permis, le programme est ralenti. Au-delà de la mémoire permise, le noyau peut le **tuer**. Vous lirez alors `OOMKilled`, pour *out of memory*.

Jouons à l'ordonnanceur (`02_ordonnanceur.py`). Trois nœuds, dont un avec une carte graphique, réservé par une **teinte** : une marque qui repousse les pods qui ne la tolèrent pas.

```text
api-1     → grand
api-2     → grand
base      → grand
modele-1  → carte
modele-2  → EN ATTENTE  0/3 nœuds possibles : 2 manque de gpu, 1 manque de memoire, gpu
calcul    → EN ATTENTE  0/3 nœuds possibles : 2 manque de cpu, 1 teinte gpu non tolérée
```

Il écarte les nœuds impossibles, puis note les autres. Et s'il n'en reste aucun, le pod **attend**. Sans fin, et sans bruit. L'explication existe pourtant : elle est dans les **événements** de l'objet. Le vrai message, sur notre cluster :

```text
Warning  FailedScheduling  0/1 nodes are available: 1 Insufficient nvidia.com/gpu.
```

Lisez-le comme une phrase : un nœud examiné, zéro possible, et voici ce qui manque.

::: attention
Remarquez ce que l'ordonnanceur **ne regarde pas** : l'usage réel. Un nœud réservé à 100 % et occupé à 5 % refuse tout le monde. Mesurez avec `kubectl top`, puis réglez vos `requests` sur la réalité.
:::

## Une carte graphique ne se coupe pas en deux

Une carte se demande ainsi : `nvidia.com/gpu: 1`. Ce n'est pas un mot de Kubernetes. Un petit programme sur le nœud, le **device plugin** de NVIDIA, déclare : « ici, une carte ». L'ordonnanceur compte des unités entières. Il ne sait pas si la carte a 4 ou 80 Gio, ni si elle travaille.

Trois conséquences, pour nous qui servons des modèles.

**Une carte réservée est une carte prise.** Un modèle qui reçoit une question par heure la garde toute la journée.

**On peut la partager, mais lisez les petites lignes** [@nvidia2026gpusharing].

| Méthode | Principe | Isolation |
|------|--------|---------|
| **Tour de rôle** (*time-slicing*) | plusieurs pods se relaient | **aucune** pour la mémoire : l'un peut faire échouer l'autre |
| **MIG** | la carte est découpée par le matériel | mémoire et pannes séparées ; seulement certaines cartes |
| **DRA** | on décrit la carte voulue, le cluster cherche | dépend de la carte ; stable depuis Kubernetes 1.35 |

Avant de partager une carte entre dix petits modèles, demandez-vous si **un** serveur de modèle, avec ses lots continus (chapitre 05), ne servirait pas mieux dix applications.

**Un modèle est lent à démarrer.** Voici ce que cela change (`04_echelle.py`). Kubernetes sait ajouter des copies selon la charge, avec l'**HorizontalPodAutoscaler**. Sa formule tient en une ligne :

$$\text{copies voulues} = \left\lceil \text{copies} \times \frac{\text{mesure}}{\text{cible}} \right\rceil$$

Trois copies occupées à 90 %, pour une cible de 60 % : 3 × 90 ÷ 60 = 4,5, donc cinq copies. Maintenant, le trafic est multiplié par six pendant cinq minutes :

```text
API, prête en 2 s           pire attente    4.0 s    62.0 copies × minute
modèle, prêt en 120 s       pire attente  240.0 s    62.0 copies × minute
modèle, 5 copies d'avance   pire attente   24.0 s    74.0 copies × minute
```

La même règle, le même nombre de copies, et une attente **soixante fois** plus longue. L'autoscaler a pris la bonne décision. Il l'a prise deux minutes trop tôt pour qu'elle serve. C'est une simulation, mais l'ordre de grandeur est là : avec un modèle, on garde de l'avance, ou on accepte une file d'attente visible.

::: arret
Pourquoi « processeur occupé à 70 % » est-il une mauvaise mesure pour adapter un serveur de modèle ? *Le travail est sur la carte, et le processeur dort. Mesurez les demandes qui attendent, ou le temps avant le premier mot (chapitre 22).*
:::

## Helm : un modèle, plusieurs lieux

Votre YAML marche. Il vous en faut un second pour l'environnement d'essai : une copie au lieu de trois, un autre nom de domaine. On duplique le fichier. Trois mois plus tard, les deux ont divergé, et personne ne sait lequel a raison.

**Helm** sépare ce qui est commun de ce qui change. Le commun devient un **modèle**. Ce qui change va dans `values.yaml`. Le tout est un **paquet** (*chart*).

```{include="fil-rouge/deploiement/plateforme/templates/api.yaml" lignes="1-14"}
```

Et les valeurs :

```{include="fil-rouge/deploiement/plateforme/values.yaml" lignes="2-9"}
```

`helm template` montre le résultat, sans cluster. **Contrôlez toujours ce résultat, jamais le modèle.** Personne ne sait relire du YAML plein d'accolades.

::: panne
**Un piège payé en vrai.** Notre première version nommait l'image `cursus-ia/fil-rouge-api:1.2.0`. Cette version n'existait pas. Le message fut : `failed to resolve reference "docker.io/cursus-ia/fil-rouge-api:1.2.0"`. Sans nom de registre, le cluster est allé chercher **notre** image privée sur Docker Hub. Si un inconnu y avait créé ce nom, nous aurions lancé son programme. Écrivez le registre, toujours.
:::

::: minilab
**Mini-lab 2 : empaqueter (30 min).** `examples/25/mini-labs/2-paquet`. Deux fichiers presque identiques. Produisez un paquet qui rend **exactement** les deux, et qui refuse `--set copie=5` au lieu de l'ignorer en silence.
:::

## GitOps : Git dit ce que l'on veut

Nous avons une boucle dans le cluster, et une description dans des fichiers. Il reste un trou : qui envoie les fichiers au cluster ?

Au chapitre 03, la chaîne CI poussait vers la production. Elle avait donc les clés de la production. Quiconque prend la chaîne prend la production.

![En haut, les clés sont dehors. En bas, rien n'entre](diagrams/gitops.dot){#fig:gitops width=100%}

Avec **GitOps**, un programme installé **dans** le cluster lit le dépôt et applique ce qu'il y trouve. Quatre principes [@opengitops2021principles] : l'état voulu est *décrit* ; il est *versionné* ; il est *tiré* automatiquement ; il est *réconcilié* en continu. Notre programme est **Argo CD**.

![Argo CD devant notre plateforme : chaque objet, son état, et le commit qui l'explique](images/argocd.png){#fig:argocd width=92%}

Voyons ce qu'il fait d'une main trop pressée. Quelqu'un tape `kubectl scale deployment api --replicas=5` :

```text
00:47:52.3   5 copies
00:47:52.9   2 copies
```

Moins d'une seconde. Puis on supprime un Service : il revient aussi en moins d'une seconde. Le cluster n'est plus un endroit que l'on modifie. C'est le **reflet** d'un dépôt.

::: question
Dimanche, 3 h, tout va mal. Vous corrigez à la main dans le cluster, et votre correction disparaît sous vos yeux. Que faites-vous ?
:::

::: reponse
Vous faites un commit. C'est plus rapide que vous ne le croyez, et il reste une trace. Si Git lui-même est en panne, suspendez la synchronisation de l'application, corrigez, **notez-le**, et reportez la correction dans Git avant de réactiver. Préparez ce geste un jour calme.
:::

::: attention
Dans Argo CD, retirer ce qui n'est plus dans Git (`prune`) et annuler les modifications manuelles (`selfHeal`) sont **désactivés** par défaut [@argocd2026autosync]. Sans eux, vous avez un déploiement automatique, pas une réconciliation.
:::

### Et les machines elles-mêmes ?

Argo CD remplit un cluster. Qui crée le cluster, le réseau, les disques ? C'est le rôle de l'**infrastructure as code** : OpenTofu ou Terraform décrivent les ressources d'un hébergeur, Ansible configure des machines existantes. L'idée est la même : décrire, comparer, corriger. Une différence compte : OpenTofu compare **quand vous le lancez**. Il n'y a pas de boucle. Entre deux lancements, une modification manuelle passe inaperçue.

Ici, `cluster.sh` joue ce rôle en soixante lignes. Il suffit à l'atelier. Il ne suffirait pas à une entreprise.

# Architecture

## La plateforme fil rouge, en objets

| Programme | Objet | Choix, et pourquoi |
|------|-----|---------------|
| API | Deployment, 2 copies | jamais moins de deux pendant une montée (`maxUnavailable: 0`) |
| Base PostgreSQL | StatefulSet, 1 copie | un disque, une copie : voir plus bas ce que cela coûte |
| Modèle | Deployment, ou une adresse | factice dans le cluster de l'atelier ; en vrai, un serveur du chapitre 05 |
| Entrée | Ingress | Traefik, fourni avec K3s |
| Réseau | 4 NetworkPolicy | tout fermer, puis trois chemins |

## Fermer le réseau, puis ouvrir trois chemins

Par défaut, tout pod peut parler à tout pod [@kubernetes2026networkpolicy]. Un programme compromis atteint donc la base. On ferme tout d'abord :

```{include="fil-rouge/deploiement/plateforme/templates/reseau.yaml" lignes="4-5"}
```

Puis on ouvre un chemin à la fois. Depuis l'API, sur le vrai cluster :

```text
ouvert   base
ouvert   modele
fermé    example.com
fermé    kubernetes.default.svc
```

Et depuis un pod étranger, vers la base : fermé. Remarquez la troisième ligne. Souvenez-vous du chapitre 23 : un agent trompé essaie d'**envoyer** des données dehors. Ici, il n'y a pas de dehors.

::: panne
**Un tiret change tout.** Dans une règle, `- namespaceSelector … podSelector …` sous **un** tiret veut dire « ce pod, dans cet espace ». Avec **deux** tirets, cela devient « tout cet espace, *ou* tout pod de ce nom ». Le YAML est valide dans les deux cas. Le mini-lab 3 vous tend ce piège, et vous donne un outil qui affiche qui peut joindre qui.
:::

Une NetworkPolicy n'est appliquée que si le réseau du cluster sait le faire. K3s le fait d'origine. D'autres l'acceptent, et l'ignorent en silence. **Testez avec un pod étranger. Ne lisez pas seulement le fichier.**

::: minilab
**Mini-lab 3 : fermer (30 min).** `examples/25/mini-labs/3-reseau`. Trois pods, un seul chemin permis. N'oubliez pas le DNS : sans lui, `base` n'est qu'un mot.
:::

## Combien de copies faut-il ?

Une API disponible 99 % du temps, une base à 99,9 %, un modèle à 99,5 %. Il faut les trois : on **multiplie** (`05_reprise.py`).

```text
une API, une base, un modèle     98.4065 %    688.4 min d'arrêt par mois
deux API                         99.3906 %    263.3 min d'arrêt par mois
deux API, deux modèles           99.8875 %     48.6 min d'arrêt par mois
dix API, dix modèles             99.9000 %     43.2 min d'arrêt par mois  ← la base
```

Dix copies partout, et l'on ne gagne presque plus rien. Le maillon seul décide : la base. Et ce calcul est **optimiste**, car il suppose que les copies tombent indépendamment. Deux copies sur la même machine tombent ensemble. Deux copies avec le même bogue aussi.

Mesurons notre maillon seul. On arrête la base pendant que des clients posent des questions :

```text
498 questions, codes {201: 460, 502: 38}, plus long silence 7.0 s
```

Sept secondes, et pas un redémarrage de l'API. Est-ce acceptable ? C'est une question de besoin, pas de technique. Une base répliquée, avec bascule automatique, réduit ces sept secondes. Elle ajoute un système que l'on doit comprendre à 3 h du matin.

::: attention
**Trois nœuds de contrôle, pas deux.** Un cluster hautement disponible garde son état dans plusieurs copies, qui votent. Il faut une majorité. À deux, si l'un tombe, l'autre n'est plus majoritaire : tout se fige. Deux est donc **pire** qu'un seul. K3s demande un nombre impair, à partir de trois [@k3s2026ha]. Notre atelier n'en a qu'un : il n'est **pas** hautement disponible.
:::

## Sauvegarder n'est pas répliquer

Une réplique copie tout, y compris vos erreurs. Une table effacée est effacée partout, en une seconde. Seule une **sauvegarde** revient en arrière.

Deux nombres à décider **avant** le sinistre, avec ceux qui paient :

- **RPO** : combien de travail accepte-t-on de perdre ? Il dépend de la fréquence des sauvegardes.
- **RTO** : combien de temps accepte-t-on d'être arrêté ? Il dépend de l'entraînement.

```text
sinistre à 17 h 59, sauvegarde chaque nuit à 2 h  :  479 écritures perdues
sinistre à 17 h 59, sauvegarde chaque heure       :   29 écritures perdues
sinistre à 17 h 59, sauvegarde toutes les 5 min   :    2 écritures perdues
```

Notre script de sauvegarde tient en vingt lignes. Trois d'entre elles comptent :

```{include="fil-rouge/deploiement/sauver.sh" lignes="7-10"}
```

Une sauvegarde coupée au milieu ressemble à une sauvegarde. On relit donc sa table des matières avant de lui donner son vrai nom. Et le fichier part **hors** du cluster. Une sauvegarde qui brûle avec la maison n'en est pas une.

### Le jour où nous avons tout détruit

Des clients écrivent quatre fois par seconde. Une sauvegarde part toutes les vingt secondes environ. À 00:54:19, on efface la machine virtuelle : cluster, base, disque.

![Notre sinistre, chronométré](diagrams/reprise.puml){#fig:reprise width=92%}

```text
  19 s  cluster
  21 s  images
  78 s  Argo CD
   0 s  dépôt Git
   1 s  espace et secret
   0 s  application
  28 s  la plateforme répond
   4 s  restauration
 151 s  au total
```

Perdu : 40 écritures sur 235, celles des onze dernières secondes. Arrêté : 153 secondes. Un second essai, à partir d'un dépôt neuf, a pris 124 secondes et retrouvé 3 487 échanges sur 3 487.

Soyons honnêtes sur ces chiffres. La base est minuscule. L'image du système était déjà téléchargée. Et surtout, **nous savions que cela allait arriver**. Un vrai RTO commence quand quelqu'un s'en aperçoit.

::: arret
Regardez la liste. Où passe le temps ? Sur quoi agiriez-vous ? *Argo CD : plus de la moitié. On peut garder ses images dans un registre proche. Mais demandez d'abord si 151 secondes gênent quelqu'un.*
:::

Restaurer pose aussi une question du chapitre 24. La sauvegarde ramène des échanges que la plateforme avait oubliés. Le script relance donc l'API, qui applique la durée de conservation à son démarrage.

# Workflow complet

Une version nouvelle est prête. Ses tests passent. Comment l'amener à tous les utilisateurs, sans parier ? `examples/25/workflows/livraison` le fait en six étapes, et **chaque étape est un commit**.

![Le workflow de livraison. Rien ne touche le cluster à la main](diagrams/livraison.dot){#fig:livraison width=100%}

## Nœud 1 : contrôler le paquet

`controler.py` rend le paquet avec Helm, puis lit les objets obtenus. Seize fautes connues : une image sans registre, pas de limite de mémoire, une sonde de vie identique à la sonde « prêt », un Service qui ne désigne personne, un mot de passe en clair, aucun réseau fermé… Une faute, et rien ne part.

```{include="examples/25/workflows/livraison/controler.py" lignes="43-44"}
```

## Nœud 2 : essayer à côté

On ajoute **une** copie de la nouvelle version, à côté des deux anciennes. Le Service répartit entre les trois : un tiers du trafic environ. C'est le déploiement **canari**. Le mot vient des mines : l'oiseau s'évanouissait avant les hommes.

Les versions vivent dans un fichier à part, `versions.json`. Une machine l'écrit. Les réglages humains, avec leurs commentaires, restent dans `values.yaml`, qu'aucun programme ne touche.

Un tiers, c'est beaucoup. Pour 1 %, il faut un répartiteur qui sache peser le trafic : la **Gateway API**, ou un outil comme Argo Rollouts. L'idée ne change pas.

## Nœud 3 : attendre le bon commit

```{include="examples/25/workflows/livraison/promouvoir.py" lignes="69-74"}
```

« Le cluster est sain » ne suffit pas. Sain, *mais pour quelle version ?* Une seconde après le commit, Argo CD n'a encore rien lu : il est toujours vert, et il parle du passé. On attend donc **ce** commit, puis la santé.

## Nœud 4 : observer, et savoir s'arrêter

Chaque réponse porte un en-tête `X-Version`. On compte les échecs, version par version. Mais combien de demandes faut-il ? (`06_essai.py`)

```text
0 échec sur 20  : attendre   ← « ça a l'air bon » n'est pas une preuve
0 échec sur 100 : continuer
9 échecs sur 300 : retirer
```

Lancez une pièce truquée vingt fois : elle peut très bien se conduire. Le calcul répond à deux questions. *Un bon logiciel ferait-il rarement si mal ?* Alors on retire. *Un mauvais ferait-il rarement si bien ?* Alors on continue. Sinon, on **attend**, et si la patience s'épuise, on retire. L'absence de preuve n'est pas une preuve.

::: question
Une version cassée à 60 % est retirée après 50 demandes. Une version mauvaise à 5 %, après une centaine. Et une version mauvaise à 0,1 % ?
:::

::: reponse
Il faudrait des milliers de demandes. Un essai progressif trouve les **gros** défauts, vite, avec peu de victimes. Les petits relèvent de l'évaluation (chapitre 21) et de l'observation dans la durée (chapitre 22). Et une réponse fausse, servie avec un code 200, ne se voit pas du tout ici.
:::

## Nœuds 5 et 6 : promouvoir, ou retirer

Sur le vrai cluster, avec une version saine :

```text
2. essayer 1.1.0 à côté de 1.0.0
3. observer
   1.0.0 : 0 échec(s) sur 212
   1.1.0 : 0 échec(s) sur 100
4. promouvoir 1.1.0
```

Vingt-cinq secondes. Puis avec la version 1.2.0. Elle est piégée : elle démarre bien, toutes ses sondes sont vertes, et elle échoue une fois sur cinq.

```text
2. essayer 1.2.0 à côté de 1.0.0
3. observer
   1.0.0 : 0 échec(s) sur 77
   1.2.0 : 4 échec(s) sur 20
4. retirer 1.2.0
   état d'avant rétabli
```

Dix-neuf secondes, quatre utilisateurs touchés. Une montée ordinaire l'aurait donnée à tous : les sondes ne voyaient rien.

L'historique de Git raconte maintenant toute l'histoire, sans que personne n'ait à l'écrire :

```text
cad23eb Promotion de 1.1.0
27f3d1b Essai de 1.1.0
f3c658c Retrait de 1.2.0
3135e44 Essai de 1.2.0
45451f5 La plateforme
```

::: attention
**Revenir en arrière ne ramène pas la base.** Si la version 1.2.0 a renommé une colonne, l'ancienne ne sait plus lire. Une migration se fait en deux livraisons : d'abord *ajouter*, sans rien retirer ; plus tard, quand l'ancienne version ne reviendra plus, *retirer*.
:::

## Écrire soi-même un petit Argo CD

Le meilleur moyen de comprendre un opérateur est d'en écrire un. C'est l'approfondissement personnel de l'atelier, corrigé en six langages. Il lit un dossier, compare, corrige. Son cœur tient en une décision :

```{include="examples/25/solution/python3/reconcilier.py" lignes="126-133"}
```

Remarquez les deux raisons d'agir, à ne pas confondre. Le **dossier** a changé : c'est voulu, on met à jour. Le **cluster** a changé : c'est une main, on répare. Une empreinte du fichier, rangée dans l'objet, permet de les distinguer.

Trois prudences le séparent d'un jouet dangereux :

- **un seul fichier faux, et rien ne bouge** : on lit et vérifie tout avant le premier geste ;
- **un dossier vide n'efface rien** : une copie ratée ressemble à « je ne veux plus rien » ;
- **l'objet d'un autre n'est jamais repris** : une étiquette dit à qui il est.

::: panne
**Le vrai cluster nous a appris une chose.** Les 26 tests passaient, avec un faux serveur. Sur K3s, nous avons écrit `cpu: "0.02"`. Le serveur l'a rangé sous la forme `20m` : la même quantité, écrite autrement. Notre programme compare des textes. Il a donc vu un écart, « réparé », revu l'écart… sans fin. Argo CD connaît ce problème. La vraie solution est de demander au serveur ce qu'il **ferait** (`dryRun=All`), et de comparer deux de ses réponses. En attendant, écrivez les quantités comme il les rend.
:::

# Technologies

<!-- acteurs orchestration-conteneurs : Orchestrer des conteneurs -->

<!-- acteurs deploiement : Empaqueter et déployer -->

| Besoin | Notre choix | Autre choix | Quand changer |
|-----|-----|-----|---------|
| Apprendre, périphérie, petite équipe | K3s | Kubernetes complet, ou géré par un hébergeur | vous ne voulez pas gérer le plan de contrôle |
| Un modèle, des variantes | Helm | Kustomize | de petites variantes, sans logique |
| Réconcilier depuis Git | Argo CD | Flux CD | pas besoin d'interface ; tout en objets du cluster |
| Une part du trafic | deux Deployments et un script | Argo Rollouts, Flagger | trafic pesé finement, analyse branchée sur Prometheus |
| Créer les machines | un script | OpenTofu, Terraform, Ansible | dès que ce n'est plus votre poste |
| Sauvegarder | `pg_dump` | Velero ; archivage continu de PostgreSQL | volumes nombreux ; perte tolérée sous la minute |
| Cartes graphiques | device plugin | NVIDIA GPU Operator | plusieurs nœuds, pilotes et mesures à gérer |

**Ce que nous avons pratiqué** : K3s 1.37.4, Helm 4.3.3, Argo CD 3.6.7. Les autres outils de ce tableau sont décrits d'après leur documentation. Aucun n'a été installé ici.

Trois nouvelles récentes à connaître, relevées le 25 décembre 2026 :

- **Helm 3 est terminé.** Corrections de sécurité jusqu'au 11 novembre 2026 [@helm2025v4]. Passez à Helm 4. Il sait appliquer côté serveur.
- **Ingress NGINX**, le contrôleur du projet Kubernetes, n'est plus maintenu depuis mars 2026 [@kubernetes2025ingressnginx]. L'objet `Ingress`, lui, existe toujours. Pour un projet neuf, regardez la **Gateway API**.
- Kubernetes ne maintient que ses **trois** dernières versions mineures : 1.38, 1.37 et 1.36 aujourd'hui [@kubernetes2026skew]. Une version par trimestre environ : prévoyez le temps de suivre, ou payez quelqu'un pour le faire.

# Référence technique

## Lire l'état d'un pod

| Vous lisez | Cela veut dire | Regardez d'abord |
|-------|--------|----------|
| `Pending` | aucun nœud ne convient, ou disque absent | `kubectl describe pod`, les événements |
| `ContainerCreating` qui dure | disque, secret ou réseau en attente | les événements |
| `ErrImagePull`, `ImagePullBackOff` | image introuvable ou interdite | le nom **complet** de l'image |
| `CrashLoopBackOff` | il démarre et meurt, plusieurs fois | `kubectl logs --previous` |
| `OOMKilled` | mémoire dépassée | la limite, puis la fuite |
| `Running` mais `0/1` | vivant, pas prêt | la sonde « prêt », donc ses dépendances |
| `Terminating` qui dure | il n'écoute pas SIGTERM | le code, puis le délai de grâce |

## Cinq commandes pour tout diagnostic

```bash
kubectl -n plateforme get pods -o wide                      # quoi, où, depuis quand
kubectl -n plateforme describe pod NOM                      # la fin : les événements
kubectl -n plateforme get events --sort-by=.lastTimestamp   # l'histoire récente
kubectl -n plateforme logs NOM --previous                   # le dernier cri du mort
kubectl -n plateforme rollout status deployment api         # la montée avance-t-elle ?
```

Les événements disparaissent, au bout d'une heure par défaut. Enregistrez-les si vous voulez comprendre le lendemain.

## Notre conteneur, ligne par ligne

```{include="fil-rouge/deploiement/plateforme/templates/_aides.tpl" lignes="31-36"}
```

| Ligne | Sans elle |
|-----|------------|
| `startupProbe` | un démarrage lent est pris pour un blocage |
| `livenessProbe` sur `/sante` | un programme coincé le reste |
| `readinessProbe` sur `/pret` | des demandes partent vers une copie sans base |
| `preStop`, 3 secondes | des demandes arrivent encore à une copie qui part |
| `requests` | l'ordonnanceur place à l'aveugle |
| `limits.memory` | une fuite emporte les voisins |
| `readOnlyRootFilesystem` | un intrus peut écrire son programme |

## Unités

| Écriture | Valeur |
|-----|---------|
| `cpu: 1` ou `1000m` | un cœur |
| `cpu: 50m` | cinq centièmes de cœur |
| `memory: 1Gi` | 1 073 741 824 octets |
| `memory: 1G` | 1 000 000 000 octets |
| `memory: 512m` | **0,512 octet**. Une faute réelle, et acceptée : `m` veut dire « millième » |

## Le réconciliateur : contrat

| Réglage | Rôle |
|------|--------|
| `KUBE_URL`, `ESPACE`, `APPLICATION` | où, et sous quel nom |
| `PERIODE_S` | 0 : un seul tour ; sinon, l'attente entre deux tours |
| `REPARER=0` | signaler une main dans le cluster, sans l'annuler |
| `ELAGUER=0` | signaler ce qui est en trop, sans le retirer |

| Geste | Quand |
|-----|---------|
| `creer`, `mettre_a_jour` | l'objet manque ; le fichier a changé |
| `reparer`, `signaler` | le cluster a changé |
| `supprimer`, `garder` | l'objet n'est plus voulu ; il porte `cursus/garder: "true"` |
| `refuser`, `echouer` | l'objet appartient à un autre ; le serveur a dit non |

Code de sortie : 0 synchronisé, 1 écart ou erreur, 2 dossier invalide, 3 cluster injoignable.

## Disponibilité : l'arrêt permis

| Objectif | Par mois de 30 jours | Par an |
|----|------|------|
| 99 % | 7 h 12 min | 3,65 jours |
| 99,9 % | 43 min 12 s | 8 h 46 min |
| 99,99 % | 4 min 19 s | 52 min 34 s |

À 99,99 %, aucune personne n'a le temps de se réveiller. La réparation doit être automatique.

# Sécurité

**Un Secret n'est pas chiffré.** Son contenu est en base64 : un codage, pas un cadenas. Par défaut, il est rangé **en clair** dans la mémoire du cluster [@kubernetes2026secret]. Trois gestes :

1. **Ne le mettez pas dans Git.** Notre `preparer.sh` le crée hors du dépôt. En équipe, un coffre et un opérateur (External Secrets, par exemple) le font pour vous.
2. **Chiffrez-le au repos.** Nous lançons K3s avec `--secrets-encryption`. La commande `k3s secrets-encrypt status` répond : `Enabled`.
3. **Limitez qui le lit.** Voici notre compte de lecture, interrogé par `kubectl auth can-i` :

```text
list pods        : yes
get pods/log     : yes
get secrets      : no
delete pods      : no
create pods/exec : no
```

La dernière ligne compte : entrer dans un pod, c'est lire ses variables, donc ses secrets.

**Le cluster refuse lui-même.** Une étiquette posée sur l'espace par `preparer.sh` impose le niveau `restricted`. Un pod privilégié est alors rejeté avant d'exister. Nous avons essayé :

```text
Forbidden: violates PodSecurity "restricted:latest"
```

Une règle que la machine applique vaut mieux qu'une règle que l'on se rappelle.

**Aucune clé inutile.** Kubernetes glisse d'office une clé de son API dans chaque pod. Notre API n'en a pas besoin : `automountServiceAccountToken: false`. Un agent trompé ne trouvera rien.

**Argo CD devient votre bien le plus précieux.** Il peut tout écrire dans le cluster, et il obéit au dépôt. Qui pousse sur `main` déploie. Protégez la branche, exigez une relecture, et limitez les espaces permis par projet. Dans l'atelier, le dépôt passe par `git://`, sans chiffrement ni mot de passe, sur votre seule machine : **jamais ainsi en vrai**.

# Coûts et performance

Mesuré sur notre machine virtuelle, au repos :

| Quoi | Mémoire |
|---------|----|
| Le nœud entier | environ 1,8 Gio |
| Contrôleur d'Argo CD | 156 Mio |
| Traefik | 57 Mio |
| PostgreSQL | 37 Mio |

La plateforme elle-même est presque invisible. **Kubernetes et ses outils occupent plus que ce qu'ils servent.** Sur de grosses charges, cela s'oublie. Sur une petite, c'est l'essentiel de la facture.

- **Le coût caché est humain.** Trois versions par an à suivre, des outils à mettre à jour, une astreinte. Comptez-le avant de choisir.
- **Une carte graphique qui dort coûte autant qu'une carte qui travaille.** Première optimisation : remplir celles que vous avez (lots continus, chapitre 05). Ensuite seulement, en ajouter.
- **L'avance se paie.** Cinq modèles d'avance divisaient l'attente par dix, pour 19 % de copies en plus dans notre simulation. À vous de dire si l'attente vaut ce prix.
- **Déployer sans coupure ne coûte presque rien** : une copie de plus, quelques secondes. Sous trafic, notre montée de version a servi 698 questions sur 698.

# Étude de cas

**OpenAI, 11 décembre 2024.** Pendant plus de quatre heures, l'API, ChatGPT et Sora sont en grande partie indisponibles. L'entreprise a publié une analyse complète, sans nommer ni accuser personne [@openai2024incident]. Lisons-la ensemble.

**Le changement.** Une équipe déploie un nouveau service de mesure, pour mieux observer les clusters Kubernetes. Il tourne sur **chaque nœud**. Et chaque nœud interroge l'API du cluster, avec des demandes d'autant plus lourdes que le cluster est grand.

**La chute.** Dans les plus grands clusters, l'API de Kubernetes est submergée. Les programmes, eux, tournent encore. Mais ils se trouvent les uns les autres par le DNS interne, et le DNS dépend de l'API.

![L'enchaînement, d'après l'analyse publiée](diagrams/panne.dot){#fig:panne width=100%}

**Pourquoi personne ne l'a vu venir ?** Trois raisons, toutes instructives.

1. *L'essai avait réussi.* Le cluster de préproduction était trop petit. Le défaut n'existait qu'au-delà d'une certaine taille.
2. *On surveillait autre chose.* Processeur et mémoire du service, oui. Charge sur l'API du cluster, non.
3. *Un cache a caché la panne.* Pendant une vingtaine de minutes, les anciennes adresses ont encore servi. Le déploiement a donc continué, partout, avec des voyants verts.

**Pourquoi si long ?** La cause a été trouvée en quelques minutes. Il suffisait de retirer le service. Mais pour le retirer, il fallait… l'API de Kubernetes. La porte de secours était derrière l'incendie. Les ingénieurs ont dû réduire la taille des clusters, couper le réseau vers l'API et agrandir ses serveurs, tout à la fois.

**Ce qu'ils ont annoncé** : des déploiements par étapes, avec surveillance du cluster lui-même ; des pannes provoquées exprès ; un accès de secours à l'API ; des services qui survivent sans elle ; et des remises en route plus rapides.

::: cas
**Et chez nous ?** Prenez quatre minutes.

1. Notre workflow de livraison essaie les **programmes** par étapes. Essaie-t-il un changement de `NetworkPolicy`, ou d'Argo CD ? *Non. C'est un trou réel : un changement d'infrastructure part partout d'un coup.*
2. Si l'API du cluster tombe, notre plateforme répond-elle encore ? *Les pods tournent, mais le DNS et les sondes finiront par compter.*
3. Avez-vous un accès de secours ? *Ici, oui : `cluster.sh ssh`. Chez vous, l'avez-vous essayé cette année ?*
:::

La leçon dépasse Kubernetes. **L'outil installé pour voir a aveuglé tout le monde.** Un changement qui touche chaque machine est un changement majeur, même s'il ne fait « que mesurer ».

# Erreurs classiques

| Erreur | Ce qui arrive | Remède |
|-----|------|------|
| La sonde de vie teste la base | une panne de base tue toutes les API | deux routes, deux questions |
| Pas de `requests` | des nœuds surchargés, des pods tués au hasard | les mesurer, les écrire |
| `latest` comme version | deux nœuds, deux programmes | une version, ou une empreinte |
| Corriger à la main | la correction disparaît, ou pire, reste | un commit |
| Un secret dans Git | il y est pour toujours, dans l'historique | hors du dépôt ; s'il y est passé, le **changer** |
| Une sauvegarde jamais restaurée | on apprend qu'elle est vide le mauvais jour | un exercice par trimestre |
| Deux nœuds de contrôle | un seul tombe, tout se fige | un, ou trois |
| Un seul GPU, montée « sans coupure » | la montée ne finit jamais | voir l'incident |

## Incident : un pod attend, et rien n'est cassé

::: incident
**Le signalement.** « On a changé de modèle il y a une heure. Le site marche, mais il répond toujours avec l'ancien modèle. Aucune erreur nulle part. » Dossier : `examples/25/incident`. Trente minutes. Lisez `traces.txt`, formulez une hypothèse, **puis** rejouez avec `jouer.sh`.
:::

Ce que l'on observe :

```text
NAME                          READY   STATUS    RESTARTS   AGE
modele-gpu-64c4477d86-vzcbx   1/1     Running   0          66s
modele-gpu-7f5d8bfc7c-8qzcw   0/1     Pending   0          61s

Warning  FailedScheduling  0/1 nodes are available: 1 Insufficient nvidia.com/gpu.
```

**Premier réflexe, et mauvaise piste** : « il manque une carte, achetons-en une ». Hier encore, tout tenait sur une seule.

**Regardez qui la tient.** Une carte, une réservation : l'ancienne copie. Pourquoi ne part-elle pas ? Lisez la stratégie : `maxUnavailable: 0`. « Jamais moins de copies que prévu. » L'ancienne attend donc que la nouvelle soit prête. Et la nouvelle attend la carte.

![Chacun attend l'autre](diagrams/interblocage.dot){#fig:interblocage width=80%}

Personne n'est en panne. Chacun suit sa règle. C'est un **interblocage**, et il durera jusqu'à ce que quelqu'un vienne.

**Le remède.** Avec une seule carte, « sans coupure » est impossible. Il faut le dire, et choisir : `strategy: {type: Recreate}`. On arrête, puis on démarre. La coupure existe, elle est **voulue**, annoncée, et courte. Pour ne pas couper, il faut une seconde carte, ou envoyer le trafic ailleurs pendant la montée.

**La seconde surprise.** Corrigée, la montée prend 33 secondes. Pour un programme qui démarre en deux ? Notre faux modèle n'écoute pas SIGTERM. Kubernetes lui dit poliment de partir, attend 30 secondes, puis le tue. Avec un délai de grâce de 3 secondes, la même montée prend 6 secondes. Le bon remède est dans le programme : **écouter SIGTERM, finir ses réponses, sortir**. C'est ce que fait notre API depuis le chapitre 02.

**Ce qui aurait alerté.** Le Deployment le disait depuis longtemps :

```text
Available=True     MinimumReplicasAvailable
Progressing=False  ProgressDeadlineExceeded
```

Le site marchait, donc aucune alerte. Surveillez les deux, et un pod `Pending` depuis plus de cinq minutes.

# Synthèse

::: retenir
- **Décrivez, ne commandez pas.** Une boucle compare ce que vous voulez avec ce qui est, et corrige.
- **Vivant n'est pas prêt.** Une sonde de vie ne teste jamais une dépendance.
- **`requests` place, `limits` plafonne.** Un pod qui attend dit pourquoi, dans ses événements.
- **Une carte graphique est entière**, lente à remplir et chère à laisser dormir. Avec une seule, pas de montée sans coupure.
- **Git dit ce que l'on veut.** Une modification à la main dure une seconde.
- **Une version nouvelle s'essaie à côté**, se mesure, puis entre ou ressort. Pas de preuve, pas de promotion.
- **Une réplique n'est pas une sauvegarde**, et une sauvegarde jamais restaurée n'est qu'un espoir. Détruisez, chronométrez.
:::

Notre plateforme peut brûler ce soir : elle revient en trois minutes. Mais ce qu'elle sert, le **modèle**, d'où vient-il ? Avec quelles données, par quel programme, et comment le refaire ? Le chapitre 26 applique la même discipline à l'apprentissage.

# Glossaire

<!-- glossaire -->

# Références en ligne

- Kubernetes, vie d'un pod et sondes : <https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/>
- Kubernetes, ressources des conteneurs : <https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/>
- Kubernetes, HorizontalPodAutoscaler : <https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/>
- Kubernetes, NetworkPolicy : <https://kubernetes.io/docs/concepts/services-networking/network-policies/>
- Kubernetes, cartes graphiques : <https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/>
- Kubernetes, application côté serveur : <https://kubernetes.io/docs/reference/using-api/server-side-apply/>
- Kubernetes, niveaux de sécurité des pods : <https://kubernetes.io/docs/concepts/security/pod-security-standards/>
- K3s : <https://docs.k3s.io/>
- Argo CD, synchronisation automatique : <https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/>
- Helm : <https://helm.sh/docs/>
- OpenGitOps, les quatre principes : <https://opengitops.dev/>
- Partage de cartes NVIDIA : <https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html>
- Google SRE, tableau de disponibilité : <https://sre.google/sre-book/availability-table/>
- OpenAI, analyse de l'incident du 11 décembre 2024 : <https://status.openai.com/incidents/01JMYB483C404VMPCW726E8MET>

Les adresses ont été consultées le 25 décembre 2026.
