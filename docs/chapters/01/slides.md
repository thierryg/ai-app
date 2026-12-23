# Le problème

## « Chez moi, ça marche »

- Même code, deux résultats
- Version différente, port occupé, clé absente
- L'IA ajoute un serveur, un modèle, parfois un GPU

::: notes
**À dire** : Raconter une expérience vécue. Le code ne dit pas tout : l'environnement compte autant.

**Question à poser** : Qui a déjà perdu une demi-journée à installer un projet ?

**Durée** : 3 minutes.
:::

## Objectif : un clone, une commande, un résultat

- Citer les composants du poste
- Distinguer image, conteneur et volume
- Écrire un diagnostic
- Trouver une panne dans les journaux
- Concevoir un poste reproductible

::: notes
**À dire** : Relier chaque objectif à un moment de la journée.

**Durée** : 2 minutes.
:::

# Le poste de travail

## Chaque outil répond à une question

![](diagrams/familles.dot){width=100%}

::: notes
**À dire** : Même case : concurrents. Cases différentes : complémentaires. Garder cette carte pour toute la formation.

**Question à poser** : Ollama et un orchestrateur sont-ils concurrents ?

**Durée** : 4 minutes.
:::

## Le modèle est un service web ordinaire

![](diagrams/poste.puml){width=100%}

::: notes
**À dire** : Suivre les flèches de gauche à droite. S'arrêter sur « HTTP + JSON » : rien de magique.

**Question à poser** : Que doit faire le programme si le modèle est arrêté ?

**Durée** : 3 minutes.
:::

# Les conteneurs

## Un conteneur est un processus qui voit moins de choses

- Espaces de noms : ce que je **vois**
- Groupes de contrôle : ce que je **consomme**
- Noyau : **partagé** avec l'hôte

::: notes
**À dire** : Image du bureau dans un immeuble. Limite : ce n'est pas une petite machine.

**Question à poser** : Une faille du noyau concerne-t-elle les conteneurs ?

**Durée** : 4 minutes.
:::

## Le même programme, deux points de vue

| Observation | Hôte | Conteneur |
|--------|------|------|
| PID | 2449904 | 1 |
| Processus visibles | 647 | 1 |
| Mémoire | non visible | 256 Mio |
| Utilisateur | 1000 | 0 (root) |
| Noyau | 6.8.0-149 | 6.8.0-149 |

::: notes
**À dire** : Résultats réels du 23 décembre 2026. Faire commenter chaque ligne par le groupe.

**Question à poser** : Quelle ligne prouve que le noyau est partagé ?

**Durée** : 4 minutes.
:::

## Image, conteneur, volume : trois durées de vie

![](diagrams/image-conteneur-volume.puml){width=100%}

::: notes
**À dire** : Moule, objet moulé, carnet posé à côté.

**Question à poser** : Où faut-il ranger un modèle de 3 Go ?

**Durée** : 3 minutes.
:::

## Qui survit ?

| Action | Conteneur | Volume |
|----------|------|------|
| `stop`, `start` | conservé | conservé |
| `rm` | **perdu** | conservé |
| `compose down` | **perdu** | conservé |
| `compose down --volumes` | **perdu** | **perdu** |

::: notes
**À dire** : Masquer les deux colonnes et faire prédire avant de montrer.

**Erreur fréquente** : utiliser `--volumes` par habitude.

**Durée** : 4 minutes.
:::

## La vie d'un conteneur suit celle du PID 1

![](diagrams/etats.puml){width=100%}

::: notes
**À dire** : Le conteneur s'arrête quand son premier processus se termine. Une politique de redémarrage peut le relancer sans fin.

**Durée** : 3 minutes.
:::

# Construire une image

## Copier tout d'abord casse le cache

```{include="examples/01/mini-labs/1-image/Dockerfile.naif"}
```

::: notes
**À dire** : Changer une virgule du code réinstalle toutes les dépendances.

**Question à poser** : Quelle couche est refaite après une modification du code ?

**Durée** : 3 minutes.
:::

## Ce qui change le moins vient en premier

```{include="examples/01/mini-labs/1-image/Dockerfile" lignes="1-8"}
```

::: notes
**À dire** : Dépendances, puis code, puis identité non root.

**Question à poser** : Que se passe-t-il si l'on inverse les deux COPY ?

**Durée** : 3 minutes.
:::

## Mini-lab 1 : construire et inspecter (30 min)

- Dossier `mini-labs/1-image`
- Prédire, puis lancer `sh essai.sh`
- Lire les couches avec `docker history`
- Inverser les deux `COPY` et vérifier

::: notes
**À dire** : Circuler dans la salle. Exiger une prédiction écrite avant chaque commande.

**Durée** : 30 minutes.
:::

# Le réseau

## Entre conteneurs, on appelle un service par son nom

| Je suis | Je veux joindre | Adresse |
|------|------|--------|
| sur l'hôte | un conteneur | `127.0.0.1:port` |
| dans un conteneur | un voisin | `service:port` |

::: notes
**À dire** : `localhost` désigne le conteneur lui-même. C'est la panne la plus fréquente chez les débutants.

**Question à poser** : Pourquoi `localhost` échoue-t-il ?

**Durée** : 3 minutes.
:::

## Un réseau interne ne sort pas vers Internet

```text
1. nom du service : dans le volume
2. localhost      : Cannot assign requested address
3. vers Internet  : Network is unreachable
```

::: retenir
La troisième ligne est voulue : elle bloque la fuite de données.
:::

::: notes
**À dire** : Sorties réelles du mini-lab 2, libellés raccourcis.

**Durée** : 3 minutes.
:::

## Mini-lab 2 : composer deux services (30 min)

- Dossier `mini-labs/2-compose`
- Dessiner le schéma avant de lancer
- Expliquer les cinq lignes affichées
- Retirer `internal: true` : que change-t-il ?

::: notes
**À dire** : Faire présenter un schéma par un binôme.

**Durée** : 30 minutes.
:::

# Appeler un modèle

## Un appel, trois issues possibles

![](diagrams/appel.puml){height=66%}

::: notes
**À dire** : Réponse correcte, erreur HTTP, silence. Chacune a son code de sortie.

**Question à poser** : Laquelle peut-on réessayer ?

**Durée** : 3 minutes.
:::

## Le premier appel tient en une commande

```{include="examples/01/exemples-cours/01_appel.sh" lignes="4-7"}
```

::: notes
**À dire** : Commenter `--max-time` et `--fail-with-body`.

**Erreur fréquente** : oublier l'en-tête Content-Type.

**Durée** : 3 minutes.
:::

## Trois champs à lire dans la réponse

- `choices[0].message.content` : le texte
- `finish_reason` : `stop` ou `length`
- `usage` : les jetons, donc le coût

::: notes
**À dire** : Un jeton est un fragment de mot. Le chapitre 04 y revient en détail.

**Question à poser** : Que signifie `length` ?

**Durée** : 3 minutes.
:::

## Le même appel en Python

```{include="examples/01/exemples-cours/02_appel_minimal.py" lignes="6-15"}
```

::: notes
**À dire** : Ce code oublie toutes les erreurs : c'est l'objet de l'atelier.

**Question à poser** : Que se passe-t-il si le serveur répond 401 ?

**Durée** : 3 minutes.
:::

## Mini-lab 3 : appeler avec curl (30 min)

- Démarrer le serveur factice
- Lancer `mini-labs/3-curl/essai.sh`
- Noter chaque code HTTP
- Qui doit corriger : client ou serveur ?

::: notes
**À dire** : Le serveur factice est gratuit et répond toujours la même chose.

**Durée** : 30 minutes.
:::

## Une réponse vide n'est pas toujours une panne

| Réglage | Durée | Résultat |
|----------|------|--------|
| `reasoning_effort: none` | 1,1 s | une phrase |
| par défaut | 41,8 s | **texte vide** |

::: notes
**À dire** : Le modèle a utilisé ses 1 500 jetons pour raisonner. Mesure réelle avec qwen3.5:2b sur RTX A500.

**Question à poser** : Quel champ révèle le problème ?

**Durée** : 4 minutes.
:::

# Configuration et reproductibilité

## La configuration vient de l'extérieur

```{include="examples/01/exemples-cours/04_configuration.py" lignes="7-18"}
```

::: notes
**À dire** : Échouer tôt, masquer la clé, interdire la modification.

**Question à poser** : À quoi sert `repr=False` ?

**Durée** : 4 minutes.
:::

## Un secret publié est un secret à révoquer

- `.env.example` dans Git, `.env` ignoré
- Jamais dans une image ni dans un journal
- L'historique Git conserve tout
- Une seule correction : **révoquer**

::: notes
**À dire** : Insister : supprimer le fichier ne suffit pas.

**Durée** : 3 minutes.
:::

## Trois niveaux de précision

| Niveau | Exemple | Garantie |
|------|--------|--------|
| aucun | `litellm` | rien |
| version | `==1.82.6` | le numéro |
| verrou | `uv.lock` | tout le contenu |

::: notes
**À dire** : L'empreinte change dès qu'un octet change.

**Question à poser** : Une étiquette Docker est-elle une garantie ?

**Durée** : 3 minutes.
:::

## Étude de cas : 40 minutes ont suffi

- LiteLLM, 24 mars 2026
- Deux versions malveillantes sur PyPI
- Cibles : clés SSH, cloud, variables d'environnement
- Touchés : installations **non figées**
- Épargnés : image Docker aux dépendances figées

::: notes
**À dire** : Faits tirés de la publication de l'équipe du projet. L'enquête était alors en cours.

**Question à poser** : Quelle est votre première action si vous êtes touché ? Révoquer les secrets.

**Durée** : 5 minutes.
:::

## Démarré ne veut pas dire prêt

- `sleep 10` : trop court ou trop long
- Mieux : réessayer avec une pause qui double
- Toujours une limite totale
- Compose : `healthcheck` et `service_healthy`

::: notes
**À dire** : Montrer l'exemple 06 et son délai croissant.

**Durée** : 3 minutes.
:::

# Le workflow complet

## Du fichier .env au code de sortie

![](diagrams/workflow.mmd){height=62%}

::: notes
**À dire** : Pour chaque nœud : entrée, traitement, sortie, erreur, reprise. Le tableau complet est dans le cours.

**Question à poser** : Quel nœud peut échouer sans que le code soit en cause ?

**Durée** : 5 minutes.
:::

## Cinq protections sans changer le code

- Utilisateur non root
- Système de fichiers en lecture seule
- Aucun privilège du noyau
- Pas d'élévation de droits
- Réseau interne

::: notes
**À dire** : Pour chacune, demander contre quelle attaque elle agit.

**Durée** : 3 minutes.
:::

# Diagnostiquer

## Quatre questions, toujours dans cet ordre

| Question | Commande |
|--------|----------|
| Quel état ? | `docker compose ps -a` |
| Quel message ? | `docker compose logs` |
| Quel code ? | `docker inspect` |
| Quelle configuration ? | `docker compose config` |

::: notes
**À dire** : L'ordre évite de modifier au hasard. Attention : `config` affiche les secrets.

**Durée** : 3 minutes.
:::

## Le code de sortie raconte la fin

| Code | Sens |
|----|----------|
| 125 | Docker refuse la commande |
| 126, 127 | non exécutable, introuvable |
| 137 | signal 9, souvent la mémoire |
| 143 | signal 15, arrêt demandé |

::: notes
**À dire** : Au-delà de 128, soustraire 128 donne le signal.

**Question à poser** : Que signifie 139 ? 139 - 128 = 11, erreur de segmentation.

**Durée** : 3 minutes.
:::

## Dix secondes perdues sans init

| Lancement | `docker stop` | Code |
|------|------|----|
| sans `--init` | 10,2 s | 137 |
| avec `--init` | 0,15 s | 143 |

::: notes
**À dire** : Le noyau ignore les signaux que le PID 1 n'a pas prévus. L'option init les transmet.

**Durée** : 3 minutes.
:::

## Déboguer : le même geste partout

| Geste | pdb | gdb |
|------|------|------|
| arrêter | `b 38` | `break afficher` |
| avancer | `n` | `next` |
| regarder | `p texte` | `print texte` |
| pile | `w` | `bt` |

::: notes
**À dire** : Lancer la démonstration, partie 2.

**Durée** : 3 minutes.
:::

## Incident : le service redémarre en boucle (30 min)

- Dossier `examples/01/incident`
- Décrire l'état **sans rien modifier**
- Trouver la cause dans les journaux
- Corriger, prouver, prévenir

::: notes
**À dire** : Interdire l'ouverture de `service.py` avant une première hypothèse.

**Erreur fréquente** : retirer `restart: always`, ce qui cache le symptôme.

**Durée** : 30 minutes.
:::

# Atelier

## Un contrat, sept langages

| Code | Situation |
|----|----------|
| 0 | réponse affichée |
| 2 | mauvais usage |
| 3 | serveur injoignable |
| 4 | erreur HTTP |
| 5 | réponse illisible |

::: notes
**À dire** : Les dix mêmes tests vérifient tous les langages.

**Question à poser** : Pourquoi séparer 3 et 4 ?

**Durée** : 3 minutes.
:::

## Quatre étapes de 45 minutes

- Découverte : lancer les sept programmes
- Application : écrire le client
- Application : écrire le diagnostic
- Approfondissement : second langage

::: notes
**À dire** : Rappeler qu'il faut tester chaque panne avec curl avant de la programmer.

**Durée** : 3 minutes.
:::

## Chaque langage a sa façon d'échouer

| Langage | Erreur | Libération |
|----|------|------|
| C | code de retour | manuelle |
| Go | valeur `error` | `defer` |
| Python | exception | `with` |
| Rust | `Result` | automatique |

::: notes
**À dire** : À montrer après l'atelier. Piège de Node.js : fetch ne lève rien sur un code 500.

**Durée** : 4 minutes.
:::

# À retenir

## L'essentiel du chapitre

- Un conteneur est un processus isolé
- Le volume conserve, le conteneur est jetable
- Un service s'appelle par son nom
- Un appel de modèle est une requête HTTP
- Une dépendance se fige, un secret se révoque

::: notes
**À dire** : Faire reformuler chaque point par une personne différente.

**Durée** : 4 minutes.
:::

## La suite : une API propre autour du modèle

- Chapitre 02 : langages et API
- À préparer : votre client dans deux langages
- Travail personnel : 2 heures

::: notes
**À dire** : Indiquer la vérification des acquis et sa durée : une heure.

**Durée** : 2 minutes.
:::
