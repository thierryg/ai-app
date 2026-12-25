# Le problème

## Vendredi, 17 h 40

- Karim met à jour le serveur, **à la main**
- Samedi, 3 h : le serveur redémarre
- Le conteneur ne revient pas
- La commande n'est écrite nulle part

::: notes
**À dire** : Karim n'a fait aucune faute de frappe. Il a donné des ordres, au lieu de décrire.

**Question à poser** : Sauriez-vous refaire votre serveur aujourd'hui ?

**Durée** : 5 minutes.
:::

## Décrire une plateforme entière

![](images/grue.jpg){height=70%}

::: notes
**À dire** : Le port ne demande pas ce qu'il y a dans la boîte. Question du chapitre : une machine peut-elle construire, réparer et refaire notre plateforme sans nous ?

**Durée** : 2 minutes.
:::

# De Compose à Kubernetes

## Commander, ou décrire

```text
tour              0 1 2 3 4 5 6 7 8 9 10 11
j'ai commandé 3   3 3 3 2 2 2 0 0 0 3 3  3
je veux 3         3 3 3 3 3 3 3 3 3 3 3  3
```

- Tours 3 et 6 : des copies meurent
- Tour 9 : quelqu'un en ajoute à la main

::: notes
**À dire** : 01_boucle.py. Cacher la seconde ligne, la faire prédire.

**Question à poser** : Et si quelqu'un lance une quatrième copie ?

**Durée** : 6 minutes.
:::

## La boucle

![](diagrams/boucle.dot){width=100%}

::: notes
**À dire** : Regarder, comparer, agir, recommencer. Kubernetes est un ensemble de boucles comme celle-ci.

**Durée** : 5 minutes.
:::

## Un objet, un ennui

| Ennui | Objet |
|---|---|
| il meurt | **Deployment** |
| son adresse change | **Service** |
| il lui faut son disque | **StatefulSet** |
| entrer du dehors | **Ingress** |
| tout le monde parle à tous | **NetworkPolicy** |

::: notes
**À dire** : Donner l'ennui, faire deviner l'objet. Le pod est le plus petit objet : jetable.

**Durée** : 8 minutes.
:::

## Notre plateforme

![](diagrams/objets.dot){height=68%}

::: notes
**À dire** : En pointillés : crée et surveille. Le Service trouve ses pods par des étiquettes : une faute de frappe, et il ne désigne personne, sans erreur.

**Durée** : 6 minutes.
:::

## Faut-il Kubernetes ?

- Une machine, une petite équipe : **gardez Compose**
- Plusieurs machines, aucune coupure : Kubernetes
- Le prix : des notions, des versions, une astreinte

::: notes
**À dire** : Ce n'est pas un renoncement. Trois versions mineures par an environ à suivre.

**Question à poser** : Où vous situez-vous ?

**Durée** : 4 minutes.
:::

## Trois sondes

| Sonde | Question | Si non |
|---|---|---|
| startup | as-tu démarré ? | on attend |
| liveness | es-tu coincé ? | on **tue** |
| readiness | es-tu utile ? | on n'envoie plus rien |

::: notes
**À dire** : L'erreur la plus répandue est sur la diapositive suivante.

**Durée** : 5 minutes.
:::

## La mauvaise question

```text
panne de la base   vie = « la base répond ? »
   60 s            2 redémarrages,  65 s d'arrêt
  300 s            5 redémarrages, 300 s d'arrêt
  600 s            7 redémarrages, 815 s d'arrêt
```

- L'API n'avait **rien**
- Bonne sonde : 0 redémarrage, 600 s

::: notes
**À dire** : 03_sondes.py, simulation. À 300 s, c'est de la chance : la relance est bien tombée. Attentes de 10, 20, 40 s, jusqu'à 5 min.

**Question à poser** : Pourquoi 815 au lieu de 600 ?

**Durée** : 7 minutes.
:::

## Réserver, et plafonner

- **requests** : ce que l'ordonnanceur regarde
- **limits** : au-delà de la mémoire, on est tué
- L'usage réel n'est **pas** regardé
- Mesurer, puis régler

::: notes
**À dire** : OOMKilled : out of memory. Un nœud réservé à 100 % et occupé à 5 % refuse tout le monde.

**Durée** : 5 minutes.
:::

## Mini-lab 1 : sondes et ressources

- 90 secondes pour charger un modèle
- Avec les réglages fournis, il ne démarrera **jamais**
- Pourquoi ? Écrivez-le avant de lancer le test

::: notes
**À dire** : 30 minutes. Multiplier période et seuil.

**Durée** : 2 minutes.
:::

# Helm et GitOps

## Deux fichiers presque pareils

- Essai : 1 copie. Production : 3 copies
- Trois mois plus tard, ils ont divergé
- **Helm** : un modèle, des valeurs
- On contrôle le **résultat**, jamais le modèle

::: notes
**À dire** : helm template montre le résultat sans cluster.

**Question à poser** : Lequel des deux a raison ?

**Durée** : 5 minutes.
:::

## Le registre oublié

```text
failed to resolve reference
"docker.io/cursus-ia/fil-rouge-api:1.2.0"
```

- Nous n'avions écrit que `cursus-ia/…`
- Le cluster est allé sur Docker Hub
- Et si un inconnu y avait pris ce nom ?

::: notes
**À dire** : Arrivé en préparant ce cours. Toujours nommer le registre.

**Durée** : 5 minutes.
:::

## Mini-lab 2 : empaqueter

- Un paquet, deux résultats **exacts**
- Refuser `--set copie=5`

::: notes
**À dire** : 30 minutes. values.schema.json refuse une valeur inconnue.

**Durée** : 2 minutes.
:::

## Qui a les clés ?

![](diagrams/gitops.dot){width=84%}

::: notes
**À dire** : En haut, prendre la chaîne CI, c'est prendre la production. En bas, rien n'entre : le cluster vient chercher.

**Question à poser** : Où sont vos clés de production ?

**Durée** : 6 minutes.
:::

## Quatre principes

- **Décrit**
- **Versionné**
- **Tiré** automatiquement
- **Réconcilié** en continu

::: notes
**À dire** : OpenGitOps 1.0. Un déploiement automatique sans le quatrième n'est pas du GitOps.

**Durée** : 4 minutes.
:::

## Une main trop pressée

```text
kubectl scale deployment api --replicas=5

00:47:52.3   5 copies
00:47:52.9   2 copies
```

- Le cluster est le **reflet** d'un dépôt

::: notes
**À dire** : Mesuré. prune et selfHeal sont désactivés par défaut dans Argo CD.

**Question à poser** : Dimanche, 3 h : comment corrigez-vous ?

**Durée** : 6 minutes.
:::

## Ce que voit Argo CD

![](images/argocd.png){height=68%}

::: notes
**À dire** : Chaque objet, son état, et le commit qui l'explique. Capture de l'atelier.

**Durée** : 4 minutes.
:::

## Et les machines ?

- **OpenTofu**, Terraform : créer machines et réseaux
- **Ansible** : configurer l'existant
- Même idée : décrire, comparer, corriger
- Mais **pas de boucle** entre deux lancements

::: notes
**À dire** : Une modification manuelle passe inaperçue jusqu'au prochain lancement.

**Durée** : 5 minutes.
:::

## Écrire son petit Argo CD

- Le **dossier** a changé : mettre à jour
- Le **cluster** a changé : réparer
- Un fichier faux : **rien** ne bouge
- Un dossier vide n'efface rien

::: notes
**À dire** : Travail personnel, six langages, 26 tests. Sur le vrai K3s, 0.02 cœur devient 20m : l'opérateur répare sans fin. Piège laissé exprès.

**Durée** : 4 minutes.
:::

# Les cartes graphiques

## Une carte est entière

- `nvidia.com/gpu: 1`, jamais 0,5
- Ni sa mémoire, ni son activité ne comptent
- Réservée, elle est **prise**, même si elle dort

::: notes
**À dire** : Le device plugin déclare des unités. L'ordonnanceur compte.

**Question à poser** : Que coûte une carte qui dort ?

**Durée** : 6 minutes.
:::

## Partager

| Méthode | Isolation |
|---|---|
| tour de rôle | **aucune** pour la mémoire |
| MIG | par le matériel, certaines cartes |
| DRA | on décrit la carte voulue |

- Souvent mieux : **un** serveur, dix applications

::: notes
**À dire** : Lots continus, chapitre 05. DRA est stable depuis Kubernetes 1.35.

**Durée** : 7 minutes.
:::

## Il ne reste aucune place

```text
Warning  FailedScheduling
0/1 nodes are available:
1 Insufficient nvidia.com/gpu.
```

- Un nœud examiné, zéro possible
- Le pod attend, **sans fin et sans bruit**

::: notes
**À dire** : Vrai message. 02_ordonnanceur.py refait le raisonnement. Lire les événements, pas les journaux : le pod n'a pas démarré.

**Durée** : 6 minutes.
:::

## L'aide arrive après la vague

```text
trafic × 6 pendant 5 min      pire attente
API, prête en 2 s                   4 s
modèle, prêt en 120 s             240 s
modèle, 5 copies d'avance          24 s
```

- Même règle, même nombre de copies

::: notes
**À dire** : 04_echelle.py, simulation. copies × mesure ÷ cible, arrondi au-dessus.

**Question à poser** : Que mesurer, au lieu du processeur ?

**Durée** : 8 minutes.
:::

# Sécurité

## Tout fermer, puis ouvrir

```text
ouvert   base
ouvert   modele
fermé    example.com
fermé    kubernetes.default.svc
```

- Un agent trompé n'a pas de « dehors »

::: notes
**À dire** : Mesuré depuis l'API. Vérifier avec un pod étranger : certains réseaux ignorent les règles en silence.

**Durée** : 6 minutes.
:::

## Mini-lab 3 : le réseau

- dehors → web → api → base, et rien d'autre
- N'oubliez pas le **DNS**
- Un tiret de trop change le sens

::: notes
**À dire** : 30 minutes. Sous un tiret : et. Sous deux tirets : ou.

**Durée** : 2 minutes.
:::

## Un secret n'est pas chiffré

- base64 est un **codage**, pas un cadenas
- Jamais dans Git
- Chiffré au repos : à activer
- Entrer dans un pod, c'est lire ses secrets

::: notes
**À dire** : K3s : --secrets-encryption. kubectl auth can-i pour prouver les droits.

**Question à poser** : Il est passé dans Git : que faire d'abord ?

**Durée** : 6 minutes.
:::

# Tenir, et revenir

## Le maillon seul

```text
une API, une base, un modèle   688 min/mois
deux API                       263
deux API, deux modèles          49
dix API, dix modèles            43   ← la base
```

- On **multiplie**
- Et c'est optimiste

::: notes
**À dire** : 05_reprise.py. Deux copies avec le même bogue tombent ensemble.

**Question à poser** : Où mettre le prochain euro ?

**Durée** : 6 minutes.
:::

## Un, ou trois. Jamais deux

- Les nœuds de contrôle **votent**
- À deux, une perte fige tout
- Notre atelier en a un : pas de haute disponibilité

::: notes
**À dire** : Majorité. Deux est pire qu'un.

**Durée** : 4 minutes.
:::

## Répliquer, sauvegarder

- Une réplique copie aussi vos **erreurs**
- RPO : combien de travail perdre ?
- RTO : combien de temps arrêté ?
- À décider avant, avec ceux qui paient

::: notes
**À dire** : Nuit : 479 écritures perdues. Heure : 29. Cinq minutes : 2.

**Durée** : 5 minutes.
:::

## Nous avons tout détruit

![](diagrams/reprise.puml){height=68%}

::: notes
**À dire** : Mesuré. 40 écritures sur 235, 153 secondes. Base minuscule, image déjà téléchargée, et nous savions que cela allait arriver.

**Question à poser** : Quand commence un vrai RTO ?

**Durée** : 7 minutes.
:::

# Livrer par étapes

## Le workflow

![](diagrams/livraison.dot){width=100%}

::: notes
**À dire** : Chaque étape est un commit. Rien ne touche le cluster à la main.

**Durée** : 6 minutes.
:::

## Le bon commit

- Une seconde après le commit, tout est **vert**
- Vert, mais pour la version d'**avant**
- Attendre CE commit, puis la santé

::: notes
**À dire** : Le même piège existe dans un Deployment : observedGeneration.

**Durée** : 4 minutes.
:::

## Combien de demandes ?

```text
0 échec sur 20     attendre
0 échec sur 100    continuer
9 échecs sur 300   retirer
```

- Pas de preuve, **pas de promotion**
- Trouve les gros défauts, pas les petits

::: notes
**À dire** : 06_essai.py. 1 % permis, mauvais à 3 %. Une réponse fausse avec un code 200 ne se voit pas ici.

**Durée** : 6 minutes.
:::

## Une version piégée

```text
3. observer
   1.0.0 : 0 échec(s) sur 77
   1.2.0 : 4 échec(s) sur 20
4. retirer 1.2.0
```

- Toutes ses sondes étaient **vertes**
- 19 secondes, 4 utilisateurs touchés

::: notes
**À dire** : Une montée ordinaire l'aurait donnée à tous. Et la base ? Elle ne revient pas en arrière : ajouter d'abord, retirer plus tard.

**Durée** : 6 minutes.
:::

# Incident et étude de cas

## Un pod attend

```text
modele-gpu-64c4…   1/1   Running   66s
modele-gpu-7f5d…   0/1   Pending   61s
```

- « Le site marche, mais avec l'ancien modèle »
- Aucune erreur nulle part

::: notes
**À dire** : 30 minutes, examples/25/incident. Faire écrire l'hypothèse avant de rejouer.

**Question à poser** : Qui tient la carte ?

**Durée** : 3 minutes.
:::

## Chacun attend l'autre

![](diagrams/interblocage.dot){width=92%}

::: notes
**À dire** : À montrer après la recherche. Une seule carte : la montée sans coupure est impossible. Recreate, et on l'annonce. 33 s puis 6 s : le programme n'écoutait pas SIGTERM.

**Durée** : 6 minutes.
:::

## OpenAI, 11 décembre 2024

![](diagrams/panne.dot){width=100%}

::: notes
**À dire** : Plus de quatre heures. Un service de mesure, sur chaque nœud. Analyse publiée par l'entreprise.

**Question à poser** : Pourquoi l'essai avait-il réussi ?

**Durée** : 7 minutes.
:::

## Trois leçons

- L'essai était **trop petit**
- Un cache a **caché** la panne vingt minutes
- La porte de secours était derrière l'incendie

::: notes
**À dire** : Notre propre trou : un changement de réseau ou d'Argo CD part partout d'un coup.

**Question à poser** : Avez-vous essayé votre accès de secours cette année ?

**Durée** : 6 minutes.
:::

# Conclusion

## À retenir

- Décrire, ne pas commander
- Vivant n'est pas prêt
- Une carte est entière, et lente à remplir
- Pas de preuve, pas de promotion
- Une sauvegarde jamais restaurée est un espoir

::: notes
**À dire** : 

**Durée** : 3 minutes.
:::

## L'atelier

- Dépôt vide, cluster vide, quatre heures
- Prédire, **puis** essayer
- À la fin : tout détruire, et chronométrer

::: notes
**À dire** : Annoncer RPO et RTO avant le sinistre, comparer après.

**Durée** : 2 minutes.
:::
