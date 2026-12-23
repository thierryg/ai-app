# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Fondamental |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Terminal Linux, Git, un langage de programmation |
| Chapitres liés | 02 (API), 05 (modèle local), 23 (sécurité), 25 (déploiement) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les composants du poste et leur rôle | Schéma complété sans erreur |
| Expliquer | Distinguer image, conteneur et volume | Prédire ce qui survit à une suppression |
| Développer | Écrire un diagnostic du poste | Les trois défauts injectés sont signalés |
| Diagnostiquer | Trouver pourquoi un environnement ne démarre pas | Cause trouvée dans les journaux en 20 minutes |
| Concevoir | Concevoir un environnement reproductible | Un clone neuf fonctionne sur un autre poste |

# Le problème

Lundi matin, une nouvelle personne rejoint votre équipe. Elle clone le dépôt, lance le programme et obtient une erreur. Vous répondez : « Chez moi, ça marche. »

Vous avez tous les deux raison. Le même code s'exécute dans deux environnements différents : une autre version de Python, une bibliothèque plus récente, un port déjà pris, une clé absente. Rien de cela n'est écrit dans le code.

Une application qui utilise l'IA aggrave la situation. Elle ajoute un serveur de modèle, des fichiers de plusieurs gigaoctets, parfois un GPU, et des bibliothèques publiées très souvent.

**La question de ce chapitre** : comment décrire tout l'environnement dans des fichiers, pour que n'importe qui obtienne le même résultat ?

# Concepts

## À quelle question répond chaque outil ?

Le domaine compte des centaines d'outils. Vous n'avez pas à les retenir. Demandez-vous plutôt : **à quelle question celui-ci répond-il ?**

![Les familles d'outils et leur question](diagrams/familles.dot){#fig:familles width=95%}

La [](#fig:familles) sert de carte pour toute la formation. Quand vous découvrez un nom, cherchez sa case. Deux outils de la même case sont des concurrents. Deux outils de cases différentes se complètent.

Un exemple : Ollama exécute un modèle, c'est de l'inférence. Un orchestrateur décide quand appeler ce modèle. Demander « Ollama ou orchestrateur ? » n'a donc pas de sens : vous aurez souvent besoin des deux.

## Le poste de travail

![Les composants du poste](diagrams/poste.puml){#fig:poste width=100%}

Suivez la [](#fig:poste) de gauche à droite. Vous écrivez du code et lancez des commandes. Git conserve l'historique. Docker exécute les programmes dans des environnements isolés. Le serveur de modèle reçoit des requêtes HTTP et renvoie du JSON.

Retenez surtout la flèche entre le programme et le modèle : **c'est une requête web ordinaire**. Il n'y a pas de magie propre à l'IA à cet endroit. Tout ce que vous savez sur les délais, les erreurs et les codes HTTP s'applique.

::: question
Si le serveur de modèle s'arrête, votre programme doit-il planter ?
:::

::: reponse
Non. Il doit détecter la panne, l'annoncer clairement et se terminer avec un code d'erreur précis. C'est ce que vous coderez dans l'atelier.
:::

## Un conteneur est un processus qui voit moins de choses

**L'intuition.** Imaginez un bureau dans un immeuble. L'occupant voit ses meubles et sa porte, pas les autres bureaux. Pourtant les murs, l'électricité et le toit sont communs.

**La limite de l'image.** Un conteneur n'est pas une petite machine. Il n'a pas son propre noyau Linux : il utilise celui de l'hôte. Une faille du noyau concerne donc tous les conteneurs.

**L'exemple.** Exécutons le même programme deux fois, sur l'hôte puis dans un conteneur limité à 256 Mio de mémoire.

```{include="examples/01/exemples-cours/03_isolation.py" lignes="7-20"}
```

Voici les deux résultats obtenus le 23 décembre 2026 ([](#tbl:isolation)).

| Observation | Sur l'hôte | Dans le conteneur |
|----------|----------|----------|
| Identifiant utilisateur | 1000 | 0 |
| PID du programme | 2449904 | 1 |
| Processus visibles | 647 | 1 |
| Espace de noms des PID | 4026531836 | 4026538234 |
| Limite mémoire | non visible | 268435456 octets |
| Version du noyau | 6.8.0-149 | 6.8.0-149 |

: Le même programme, vu de deux endroits {#tbl:isolation}

Lisons ce tableau ensemble.

- **La dernière ligne est identique.** C'est la preuve que le noyau est partagé.
- **Le PID vaut 1 dans le conteneur.** Le programme se croit le premier processus du système. C'est l'effet d'un **espace de noms** : le noyau limite ce que le processus *voit*.
- **La mémoire est limitée à 268 435 456 octets**, soit 256 Mio. C'est l'effet d'un **groupe de contrôle** : le noyau limite ce que le processus *consomme*.
- **L'utilisateur est 0, donc root.** C'est le réglage par défaut de cette image, et une mauvaise idée. Nous le corrigerons.

::: retenir
Espaces de noms : ce que je vois. Groupes de contrôle : ce que je consomme. Noyau : partagé avec l'hôte.
:::

## Image, conteneur, volume : qui survit ?

**La question.** Vous enregistrez un fichier dans un conteneur, puis vous recréez ce conteneur. Le fichier est-il encore là ?

**L'intuition.** L'image est le moule. Le conteneur est l'objet moulé, sur lequel on peut écrire au crayon. Le volume est un carnet posé à côté. Si vous jetez l'objet, les traces de crayon disparaissent. Le carnet reste.

![Image, conteneur et volume](diagrams/image-conteneur-volume.puml){#fig:icv width=100%}

**Le mécanisme.** Une image est une pile de **couches** en lecture seule. Au démarrage, Docker ajoute au-dessus une couche modifiable, propre au conteneur. Supprimer le conteneur supprime cette couche. Un volume se trouve ailleurs : il n'est pas concerné ([](#fig:icv)).

::: arret
Avant de lire la suite, prédisez le résultat. On écrit un fichier dans `/tmp` et un autre dans un volume. On recrée le conteneur. Que reste-t-il ?
:::

Résultat obtenu avec le mini-lab 2 :

```text
4. après recréation, volume    : dans le volume
5. après recréation, conteneur : cat: /tmp/note.txt: No such file or directory
```

| Action | Couche du conteneur | Volume nommé |
|------------|----------|----------|
| `docker stop` puis `docker start` | conservée | conservé |
| `docker rm` | **perdue** | conservé |
| `docker compose down` | **perdue** | conservé |
| `docker compose down --volumes` | **perdue** | **perdu** |

: Ce qui survit à chaque commande {#tbl:survie}

::: attention
La dernière ligne de la [](#tbl:survie) efface vos données et vos modèles téléchargés, sans demander de confirmation. Lisez la commande deux fois avant de la valider.
:::

## Construire une image : l'ordre des lignes compte

Chaque instruction `COPY` ou `RUN` crée une couche. Docker réutilise une couche si rien n'a changé **jusqu'à elle**. Dès qu'une couche change, toutes les suivantes sont refaites.

Voici une première version, naïve.

```{include="examples/01/mini-labs/1-image/Dockerfile.naif"}
```

Elle copie tout, puis installe les dépendances. Modifier une virgule dans le code oblige à tout réinstaller. Voici la version soignée.

```{include="examples/01/mini-labs/1-image/Dockerfile"}
```

Les dépendances changent rarement : on les copie et on les installe d'abord. Le code change souvent : on le copie en dernier. La ligne `USER` abandonne les droits de root.

Après une modification du code, nous mesurons :

```text
Dockerfile.naif : installation refaite ; Bonjour depuis le conteneur, uid 0
Dockerfile : installation reprise du cache ; Bonjour depuis le conteneur, uid 65534
```

::: {.minilab titre="n° 1, construire et inspecter une image (30 min)"}
Dossier `examples/01/mini-labs/1-image`.

1. Lancez `sh essai.sh` et retrouvez les deux lignes ci-dessus.
2. Construisez l'image, puis affichez ses couches avec `docker history`.
3. Inversez les deux instructions `COPY` du Dockerfile soigné. Prédisez l'effet, puis vérifiez.
:::

## Faire communiquer deux conteneurs

**La panne la plus fréquente du débutant** : écrire `localhost` pour joindre un autre conteneur.

Dans un conteneur, `localhost` désigne *ce conteneur*. Votre voisin de bureau ne répond pas si vous frappez à votre propre porte. Sur un réseau Compose, chaque service se joint **par son nom**.

```text
1. par le nom du service : dans le volume
2. par localhost         : urllib.error.URLError: <urlopen error [Errno 99] Cannot assign requested address>
3. vers Internet         : urllib.error.URLError: <urlopen error [Errno 101] Network is unreachable>
```

La troisième ligne est voulue. Le réseau est déclaré `internal: true` : il n'a pas de sortie vers Internet. Un programme compromis ne peut donc pas envoyer vos données au dehors.

| Vous êtes | Vous voulez joindre | Adresse |
|------------|------------|------------|
| Sur l'hôte | un conteneur au port publié | `127.0.0.1:port_publié` |
| Dans un conteneur | un service du même réseau | `nom_du_service:port_interne` |
| Dans un conteneur | l'hôte | `host.docker.internal`, à déclarer sous Linux avec `extra_hosts: ["host.docker.internal:host-gateway"]` |

: Quelle adresse utiliser ? {#tbl:adresses}

::: {.minilab titre="n° 2, composer deux services et leur réseau (30 min)"}
Dossier `examples/01/mini-labs/2-compose`.

1. Lisez `compose.yaml` et dessinez le schéma avant de lancer quoi que ce soit.
2. Lancez `sh essai.sh`. Expliquez chacune des cinq lignes à votre voisin.
3. Retirez `internal: true`. Quelle ligne change ?
:::

## Appeler un modèle : une requête, une réponse

![Un appel, trois issues possibles](diagrams/appel.puml){#fig:appel width=62%}

Commençons sans aucun langage de programmation, avec `curl`.

```{include="examples/01/exemples-cours/01_appel.sh"}
```

`--max-time 30` borne l'attente. `--fail-with-body` transforme un code HTTP d'erreur en échec de la commande. Voici la réponse du serveur factice, mise en forme :

```json
{
  "id": "chatcmpl-946d2cc45e00", "object": "chat.completion", "created": 0,
  "model": "faux-llm-1",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "Écho : Bonjour"},
    "finish_reason": "stop"
  }],
  "usage": {"prompt_tokens": 1, "completion_tokens": 3, "total_tokens": 4}
}
```

Trois champs comptent aujourd'hui :

- `choices[0].message.content` : le texte produit ;
- `finish_reason` : la raison de l'arrêt. `stop` signifie que le modèle a terminé, `length` qu'il a été coupé ;
- `usage` : le nombre de **jetons**, des fragments de mots. C'est l'unité de facturation et de mesure.

Pourquoi un serveur **factice** ? Il répond toujours la même chose, sans GPU, sans clé et sans coût. On peut donc tester le programme. On teste la qualité du modèle séparément.

Le même appel en Python :

```{include="examples/01/exemples-cours/02_appel_minimal.py"}
```

::: {.minilab titre="n° 3, appeler un modèle avec curl (30 min)"}
Démarrez le serveur : `python3 outils/faux-llm/faux_llm.py --port 8099`. Puis, dans un autre terminal :

1. `export LLM_BASE_URL=http://127.0.0.1:8099/v1`
2. `sh examples/01/mini-labs/3-curl/essai.sh`
3. Pour chaque réponse, notez le code HTTP et dites qui doit corriger : le client ou le serveur ?
:::

## La réponse vide : quand le modèle réfléchit trop

Passons au vrai modèle, `qwen3.5:2b`, et demandons : « En une phrase : à quoi sert un conteneur ? »

::: panne
Le programme s'arrête : `erreur : serveur injoignable : timed out`. Pourtant le serveur fonctionne. Que se passe-t-il ?
:::

Nous avons mesuré ces appels sur le poste de référence.

| Appel | Durée | Résultat |
|--------------|------|--------------|
| Modèle déjà chargé ou non, `reasoning_effort: none` | 1,1 à 1,3 s | une phrase, `finish_reason: stop` |
| Réglage par défaut, 1 500 jetons au plus | 41,8 s | **texte vide** |

: Effet du raisonnement, RTX A500, 23 décembre 2026 {#tbl:raisonnement}

Ce modèle produit d'abord un **raisonnement**, placé dans un champ à part. Il a consommé ses 1 500 jetons à réfléchir et n'a jamais commencé sa réponse. Un délai de 30 secondes était donc dépassé.

La correction consiste à demander une réponse directe avec `reasoning_effort: "none"`. Le raisonnement aide sur des problèmes difficiles. Ici, il ne fait que coûter du temps.

Un second enseignement se cache dans la réponse du modèle : il a décrit un conteneur **de marchandises** ! La question ne précisait pas « en informatique ». Un modèle ne connaît que le contexte que vous lui donnez.

::: retenir
Un texte vide n'est pas toujours une panne du serveur. Regardez `finish_reason`, le nombre de jetons et le champ de raisonnement.
:::

## Configuration et secrets

**La règle** : le code est le même partout, la configuration vient de l'extérieur. On la transmet par des **variables d'environnement**.

```{include="examples/01/exemples-cours/04_configuration.py" lignes="7-24"}
```

Trois idées dans ces lignes :

1. **Échouer tôt.** Le programme annonce tout ce qui manque dès le démarrage, et non une heure plus tard.
2. **`repr=False`.** La clé n'apparaît pas quand on affiche l'objet, donc pas dans les journaux.
3. **`frozen=True`.** Personne ne modifie la configuration en cours de route.

```text
configuration incomplète : LLM_API_KEY
clé présente : True
Configuration(base='http://127.0.0.1:18099/v1', modele='faux-llm-1')
```

Dans le dépôt, on versionne `.env.example`, qui liste les noms sans les valeurs. Le vrai `.env` figure dans `.gitignore`.

::: attention
Une clé envoyée dans Git est compromise, même si vous supprimez le fichier ensuite : elle reste dans l'historique. La seule correction est de la **révoquer** chez le fournisseur.
:::

## Figer les dépendances

`pip install outil` signifie : « donne-moi la version la plus récente *au moment où je tape* ». Deux personnes qui tapent la même commande à deux dates obtiennent deux programmes.

Il existe trois niveaux de précision.

| Niveau | Exemple | Ce qui est garanti |
|------|------------|------------|
| Aucun | `litellm` | rien |
| Version | `litellm==1.82.6` | le numéro, pas le contenu ni les dépendances transitives |
| Verrou avec empreintes | `Cargo.lock`, `uv.lock`, `package-lock.json` | la version et le contenu exact de tout l'arbre |

: Trois niveaux de précision {#tbl:niveaux}

Une **empreinte** SHA-256 est un nombre calculé à partir du contenu. Changez un octet, elle change entièrement. Vérifions-le avec un mini-vérificateur :

```{include="examples/01/exemples-cours/05_verrou.py" lignes="10-20"}
```

Si le fichier est remplacé par un autre, même avec le même nom et le même numéro de version, le programme répond `modifié   lib.txt` et sort avec le code 1. C'est ce que font, en mieux, tous les gestionnaires de paquets.

Le même principe s'applique aux images Docker. Une étiquette comme `python:3.14` peut désigner une autre image demain. Une empreinte, `python@sha256:6d1ef73b…`, désigne toujours la même.

## Attendre qu'un service soit prêt

Un conteneur *démarré* n'est pas forcément *prêt*. Un serveur de modèle peut mettre du temps à charger. Un `sleep 10` est un mauvais pari : trop court un jour, trop long les autres.

```{include="examples/01/exemples-cours/06_attendre.py" lignes="7-21"}
```

La pause double à chaque essai, jusqu'à 3 secondes : on réagit vite au début, sans harceler le service ensuite. La limite totale garantit que le programme finit toujours par rendre la main.

Avec Compose, un **contrôle de santé** (`healthcheck`) joue ce rôle, et `depends_on` avec `condition: service_healthy` retient les autres services.

## Déboguer pas à pas, dans deux langages

Un débogueur arrête le programme à l'endroit choisi et vous laisse regarder. Le geste est le même partout : point d'arrêt, exécution, inspection, pas suivant.

En Python, avec `python3 -m pdb client.py Bonjour` :

```text
(Pdb) b 38
(Pdb) c
> client.py(38)demander()
-> texte = objet["choices"][0]["message"]["content"]
(Pdb) n
(Pdb) p texte
'Écho : Bonjour'
```

En C, avec `gdb`, après une compilation avec `-g -O0` :

```text
(gdb) break afficher
(gdb) run Bonjour
Breakpoint 1, afficher (contenu=…) at client.c:48
(gdb) next
(gdb) print texte->valuestring
$2 = "Écho : Bonjour"
```

L'option `-g` ajoute le lien entre le binaire et les lignes du code. L'option `-O0` désactive les optimisations, qui peuvent déplacer ou supprimer des variables.

| Geste | pdb | gdb |
|------------|--------|--------|
| Point d'arrêt | `b 38` | `break afficher` |
| Continuer | `c` | `continue` |
| Ligne suivante | `n` | `next` |
| Entrer dans l'appel | `s` | `step` |
| Afficher | `p texte` | `print texte` |
| Pile d'appels | `w` | `bt` |

: Les mêmes gestes dans deux débogueurs {#tbl:debogueurs}

# Architecture

Le poste suit trois principes.

1. **Tout programme s'exécute dans un conteneur**, compilateurs compris. L'hôte n'a besoin que de Git, Docker et Python.
2. **Une seule adresse pour le modèle**, `LLM_BASE_URL`. Passer du modèle factice à un vrai modèle ne modifie pas le code.
3. **Rien n'est ouvert sur l'extérieur.** Les ports sont publiés sur `127.0.0.1`, donc joignables depuis votre machine seulement.

Le premier incrément du fil rouge, dans `fil-rouge/compose.yaml`, applique ces principes avec deux profils : `test` pour le modèle factice, `reel` pour Ollama. Les deux portent le même alias réseau, `modele`.

**Ce que ce choix coûte.** Les images occupent plusieurs gigaoctets et la première construction est longue. Un développeur seul, sur un petit script, peut préférer un simple environnement virtuel Python. Le conteneur devient rentable dès qu'il y a plusieurs personnes, plusieurs langages ou plusieurs services.

# Workflow complet

Le workflow `examples/01/workflows/poste` part d'un clone et finit par un appel réussi.

![Du fichier .env au code de sortie](diagrams/workflow.mmd){#fig:workflow width=85%}

```{include="examples/01/workflows/poste/compose.yaml" lignes="4-50"}
```

Parcourons la [](#fig:workflow) nœud par nœud.

| Nœud | Entrée | Traitement | Sortie | Erreur possible | Reprise |
|------|------|--------|------|--------|--------|
| Lire `.env` | fichier | substitution des `${…}` | configuration | variable absente | valeur par défaut après `:-` |
| Construire | Dockerfile, sources | couches | deux images | image de base introuvable | corriger puis relancer, le cache est conservé |
| Créer les réseaux | sous-réseaux | ponts virtuels | `interne`, `bord` | plage déjà utilisée | changer `RESEAU_INTERNE` ou `RESEAU_BORD` |
| Démarrer le modèle | image | lancement du PID 1 | port 8099 | port occupé | changer `PORT_MODELE` |
| Service sain ? | `/sante` | essai toutes les 2 s | sain ou non | 10 échecs consécutifs | lire les journaux du service |
| Lancer le client | question | appel HTTP | texte et jetons | codes 2 à 5 | selon le code |
| Rendre le code | code du client | propagation | 0 ou erreur | aucune | utilisable en intégration continue |

: Le workflow, nœud par nœud {#tbl:workflow}

La commande `docker compose up --build --abort-on-container-exit --exit-code-from client` produit :

```text
modele-1  | Faux LLM sur http://0.0.0.0:8099/v1
client-1  | jetons : 7 en entrée, 9 en sortie
client-1  | Écho : Le poste est-il prêt ?
client-1 exited with code 0
```

::: question
Pourquoi le serveur écoute-t-il sur `0.0.0.0` dans le conteneur, alors que le port est publié sur `127.0.0.1` ?
:::

::: reponse
`0.0.0.0` signifie « toutes les interfaces *du conteneur* ». Sans cela, ses voisins ne pourraient pas le joindre. La restriction d'accès se fait à la publication du port, sur l'hôte.
:::

# Technologies

| Besoin | Choix du cours | Autre possibilité | Quand préférer l'autre |
|--------|--------|--------|------------|
| Conteneurs | Docker Engine | Podman | pas de démon central, usage sans root par défaut |
| Plusieurs services | Docker Compose | Kubernetes | plusieurs machines, haute disponibilité (chapitre 25) |
| Paquets Python | uv | pip et venv | aucun outil supplémentaire à installer |
| Modèle local | Ollama | vLLM, llama.cpp | débit élevé sur gros GPU, contrôle fin (chapitre 05) |
| Tests sans modèle | faux serveur du dépôt | enregistrement de vraies réponses | API complexe à imiter |

: Choix technologiques {#tbl:choix}

# Référence technique

Cette section se consulte. Les valeurs ont été vérifiées avec Docker 25.0.3 et Compose 2.24.6.

## Codes de sortie d'un conteneur

| Code | Signification | Comment le reproduire |
|----|------------|--------------|
| 0 | fin normale | `docker run --rm IMAGE true` |
| 1 à 124 | code choisi par le programme | `sh -c 'exit 3'` donne 3 |
| 125 | Docker a refusé la commande | option inexistante |
| 126 | fichier trouvé mais non exécutable | `docker run IMAGE /etc/passwd` |
| 127 | commande introuvable | `docker run IMAGE commande-inexistante` |
| 137 | tué par le signal 9 (128 + 9) | mémoire dépassée, ou arrêt forcé |
| 139 | erreur de segmentation (128 + 11) | accès mémoire invalide |
| 143 | arrêté par le signal 15 (128 + 15) | `docker stop` avec un programme coopératif |

: Codes de sortie {#tbl:codes}

**La règle à retenir** : au-delà de 128, soustrayez 128 pour obtenir le numéro du signal.

Pour savoir si un code 137 vient de la mémoire :

```bash
docker inspect -f '{{.State.OOMKilled}} {{.State.ExitCode}}' NOM
```

Un programme qui réserve 200 Mio avec `--memory 64m` donne bien `true 137`.

## Le cas particulier du PID 1

Le noyau protège le PID 1 : un signal qu'il n'a pas prévu de traiter est ignoré. Conséquence mesurée avec `sleep 300` :

| Lancement | Durée de `docker stop` | Code |
|--------|------|------|
| sans `--init` | 10,2 s | 137 |
| avec `--init` | 0,15 s | 143 |

: Effet de l'option `--init` {#tbl:init}

Sans `--init`, Docker envoie le signal 15, attend 10 secondes, puis tue le programme. Celui-ci n'a pas pu fermer ses fichiers. L'option `--init` place un petit programme en PID 1, qui transmet les signaux. Dans Compose : `init: true`.

## Options de `docker run`

| Option | Effet | Exemple |
|--------|------------|--------|
| `--rm` | supprime le conteneur à la fin | |
| `-d` | rend la main tout de suite | |
| `-it` | terminal interactif | `docker run -it IMAGE sh` |
| `-e` | variable d'environnement | `-e LLM_MODEL=qwen3.5:2b` |
| `-p` | publie un port | `-p 127.0.0.1:8099:8099` |
| `-v` | monte un volume ou un dossier | `-v modeles:/root/.ollama` |
| `--network none` | aucun réseau | exécution de code non fiable |
| `--memory` | limite de mémoire | `--memory 256m` |
| `--cpus` | limite de processeur | `--cpus 0.5` |
| `--user` | identité du programme | `--user 1000:1000` |
| `--read-only` | système de fichiers en lecture seule | avec `--tmpfs /tmp` si besoin |
| `--cap-drop ALL` | retire les privilèges du noyau | |
| `--init` | transmet correctement les signaux | |

: Options courantes {#tbl:options}

## Instructions d'un Dockerfile

| Instruction | Rôle | Piège |
|------|--------|------------|
| `FROM` | image de départ | une étiquette peut changer, une empreinte non |
| `WORKDIR` | dossier courant | préférable à `RUN cd`, sans effet sur la suite |
| `COPY` | copie des fichiers | un `.dockerignore` évite de copier `.env` |
| `RUN` | exécute à la construction | un secret écrit ici reste dans l'image |
| `ENV` | variable permanente | visible par `docker inspect`, donc jamais de secret |
| `USER` | change d'identité | à placer après les installations |
| `ENTRYPOINT` | programme lancé | forme JSON, sinon `sh` devient le PID 1 |
| `CMD` | arguments par défaut | remplacés par ceux de `docker run` |
| `HEALTHCHECK` | contrôle de santé | voir ci-dessous |

: Instructions courantes {#tbl:dockerfile}

## Contrôle de santé

| Paramètre | Valeur par défaut | Rôle |
|--------|------|------------|
| `interval` | 30 s | délai entre deux contrôles |
| `timeout` | 30 s | durée maximale d'un contrôle |
| `retries` | 3 | échecs consécutifs avant l'état `unhealthy` |
| `start_period` | 0 s | période de démarrage tolérée |
| `start_interval` | 5 s | fréquence pendant cette période |

: Paramètres du contrôle de santé {#tbl:sante}

Une commande de santé qui renvoie 0 signifie « sain », 1 « en échec ».

## Politiques de redémarrage

| Valeur | Comportement |
|--------|--------------|
| `no` | jamais, valeur par défaut |
| `always` | toujours, jusqu'à la suppression du conteneur |
| `on-failure[:n]` | seulement après une erreur, `n` essais au plus |
| `unless-stopped` | toujours, sauf si vous l'avez arrêté |

: Politiques de redémarrage {#tbl:restart}

## L'appel `POST /v1/chat/completions`

| Champ de la requête | Type | Rôle |
|----------|------|------------|
| `model` | texte | obligatoire, nom du modèle |
| `messages` | liste | obligatoire, objets `{role, content}` |
| `role` | texte | `system`, `user`, `assistant` ou `tool` |
| `max_tokens` | entier | plafond de jetons produits |
| `reasoning_effort` | texte | effort de raisonnement, `none` avec Ollama pour l'éviter |

: Champs principaux {#tbl:requete}

| Code HTTP | Sens | Réessayer ? |
|------|--------------|----------|
| 400 | requête mal formée | non, corriger |
| 401 | clé absente ou fausse | non, corriger |
| 404 | adresse ou modèle inconnu | non, corriger |
| 429 | trop de requêtes | oui, après une pause |
| 500 à 504 | erreur du serveur | oui, avec une limite |

: Réagir à un code HTTP {#tbl:http}

## Commandes de diagnostic

| Question | Commande |
|------------|--------------|
| Que tourne-t-il ? | `docker compose ps -a` |
| Qu'a dit le programme ? | `docker compose logs --tail 50 service` |
| Combien de redémarrages ? | `docker inspect -f '{{.RestartCount}}' NOM` |
| Que voit-il ? | `docker compose exec service sh` |
| Quelle configuration finale ? | `docker compose config` |
| Qui occupe ce port ? | `ss -ltnp 'sport = :8099'` |
| Quels réseaux, quelles plages ? | `docker network ls`, puis `docker network inspect` |
| Combien de place ? | `docker system df` |

: Une question, une commande {#tbl:diagnostic}

::: attention
`docker compose config` affiche la configuration **avec les valeurs des secrets**. Ne copiez pas sa sortie dans un ticket.
:::

# Sécurité

**Le socket Docker équivaut à root.** Une personne membre du groupe `docker` peut démarrer un conteneur qui lit tout le disque de l'hôte. Ne montez jamais `/var/run/docker.sock` dans un conteneur que vous ne contrôlez pas entièrement.

Le service du workflow applique cinq protections. Voici contre quoi chacune agit.

| Réglage | Protège contre |
|----------|--------------|
| `USER 65534:65534` | l'écriture dans l'image et les droits de root |
| `read_only: true` | l'installation d'un programme par un attaquant |
| `cap_drop: [ALL]` | l'usage des privilèges du noyau |
| `no-new-privileges` | l'élévation de droits par un binaire `setuid` |
| réseau `internal` | l'envoi de données vers l'extérieur |

: Cinq protections simples {#tbl:protections}

Aucune ne suffit seule. Elles se cumulent, sans changer une ligne de code.

# Coûts et performance

- **Disque.** L'image `python:3.14.11-slim-trixie` pèse 121 Mo. Celle des sept langages pèse 2,3 Go. Un petit modèle comme `qwen3.5:2b` pèse 2,7 Go.
- **Temps.** Le raisonnement non désiré a fait passer un appel d'environ 1 à 42 secondes.
- **Argent.** Le serveur factice et Ollama ne facturent rien. Les modèles distants facturent au jeton : le champ `usage` est votre compteur.

# Étude de cas

::: {.cas titre="LiteLLM, 24 mars 2026 : une installation non figée"}
LiteLLM est une bibliothèque Python qui donne une interface commune à de nombreux modèles.
:::

**Les faits, selon l'équipe du projet.** Le 24 mars 2026, à partir de 10 h 39 UTC, deux versions malveillantes, 1.82.7 et 1.82.8, ont été disponibles sur PyPI pendant environ 40 minutes. PyPI les a ensuite mises en quarantaine. Elles contenaient un programme conçu pour voler les variables d'environnement, les clés SSH, les identifiants cloud, les jetons Kubernetes et les mots de passe de bases de données.

L'équipe pensait alors que l'origine était un outil d'analyse de sécurité, Trivy, utilisé dans sa propre chaîne de publication. L'enquête était encore en cours à la date de la publication que nous citons.

**Qui a été touché ?** Les personnes qui ont installé ou mis à jour LiteLLM ce jour-là sans figer la version. Mais aussi celles dont *une autre* bibliothèque installait LiteLLM : c'est une dépendance **transitive**. Certaines ne savaient sans doute pas qu'elles l'utilisaient.

**Qui ne l'a pas été ?** Les utilisateurs de l'image Docker officielle. Elle figeait ses dépendances dans un fichier `requirements.txt`.

**Ce que nous en retenons.**

1. Quarante minutes suffisent. On ne peut pas compter sur la vigilance humaine.
2. Figer les versions transforme une mise à jour subie en décision relue.
3. Une clé lisible par le programme est lisible par toutes ses dépendances. Donnez à chaque clé le minimum de droits et sachez la révoquer vite.
4. Figer ne dispense pas de mettre à jour : une version figée et oubliée garde ses failles.

::: question
Vous découvrez que votre serveur d'intégration a installé la version 1.82.8. Quelle est votre première action ?
:::

::: reponse
Isoler la machine et **révoquer tous les secrets** qu'elle pouvait lire. Désinstaller le paquet ne reprend pas les clés déjà envoyées. Ensuite seulement, reconstruire à partir d'une image saine.
:::

# Erreurs classiques

| Symptôme | Cause | Diagnostic | Correction |
|--------|--------|--------|--------|
| `Connection refused` entre deux conteneurs | adresse `localhost` | lire l'adresse configurée | utiliser le nom du service |
| `port is already allocated` | port publié déjà pris | `ss -ltnp` | changer de port ou arrêter l'occupant |
| Conteneur `Restarting` | le programme se termine aussitôt | `logs`, puis code de sortie | corriger la cause, pas la politique |
| `could not find an available, non-overlapping IPv4 address pool` | plages réseau de Docker épuisées | `docker network ls` | déclarer un petit sous-réseau explicite |
| `permission denied` sur le socket | compte hors du groupe `docker` | commande `id` | ajouter le groupe, se reconnecter |
| Code 137 | mémoire dépassée ou arrêt forcé | `OOMKilled` | augmenter la limite, ou `init: true` |
| Données perdues | écrites hors d'un volume | `docker inspect`, section `Mounts` | déclarer un volume |
| Texte vide du modèle | raisonnement trop long | `finish_reason` et jetons | `reasoning_effort: none` ou plafond plus haut |

: Symptôme, cause, diagnostic, correction {#tbl:erreurs}

La quatrième ligne est arrivée pendant l'écriture de ce chapitre. La configuration de Docker du poste ne contenait qu'une plage d'adresses, déjà utilisée. Un message obscur, une commande de diagnostic, une correction de deux lignes : c'est le quotidien du métier.

# Synthèse

- Un **conteneur** est un processus isolé, pas une machine. Il partage le noyau de l'hôte.
- L'**image** est le modèle, le **conteneur** est jetable, le **volume** conserve.
- Entre conteneurs, on utilise le **nom du service**, jamais `localhost`.
- Appeler un modèle est une **requête HTTP** : délai, code et format doivent être vérifiés.
- La **configuration** vient de l'extérieur. Un **secret** n'entre ni dans Git, ni dans une image, ni dans un journal.
- Des dépendances **figées avec empreintes** rendent le résultat reproductible et limitent les attaques.
- Face à une panne : état, journaux, code de sortie, configuration. **Dans cet ordre.**

# Glossaire

<!-- glossaire -->

# Références en ligne

- Documentation de Docker : <https://docs.docker.com/>
- Référence du Dockerfile : <https://docs.docker.com/reference/dockerfile/>
- Référence des services Compose : <https://docs.docker.com/reference/compose-file/services/>
- Incident LiteLLM, publication de l'équipe : <https://docs.litellm.ai/blog/security-update-march-2026>
- Espaces de noms Linux : <https://man7.org/linux/man-pages/man7/namespaces.7.html>
- Groupes de contrôle Linux : <https://man7.org/linux/man-pages/man7/cgroups.7.html>
- Documentation de uv : <https://docs.astral.sh/uv/>
- Documentation d'Ollama : <https://docs.ollama.com/>
