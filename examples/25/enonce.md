# Contexte

Votre plateforme tourne avec Compose, sur une machine. Une direction demande deux choses : « Plus de coupure quand vous mettez à jour » et « Si la salle brûle, on repart en combien de temps ? ». Vous avez quatre heures, un cluster vide et un dépôt Git vide.

# Objectifs

- Déployer la plateforme fil rouge **depuis un dépôt**, sans commande manuelle.
- Prévoir, puis constater, l'effet d'une modification à la main.
- Fermer le réseau et retirer les droits inutiles.
- Livrer une version par étapes, et en refuser une mauvaise.
- Tout détruire, tout reconstruire, et donner deux nombres : RPO et RTO.

# Prérequis

- Mini-labs du chapitre 25 terminés.
- Une machine Linux avec `/dev/kvm`, QEMU, `genisoimage`, `kubectl`, `git`, Docker et Helm 4. 6 Gio de mémoire et de disque.
- Le fil rouge jusqu'à l'incrément 24.

# Architecture de départ

- `examples/25/workflows/cluster/cluster.sh creer` : un cluster K3s, dans une machine virtuelle.
- `images.sh` : dépose les images 1.0.0, 1.1.0 et 1.2.0 de l'API dans le cluster.
- `depot.sh` : un dépôt Git que le cluster peut lire.
- `examples/25/depart/premier-service.yaml` : un premier objet, incomplet, avec une faute.

```bash
export KUBECONFIG=~/.cache/cursus-k3s/kubeconfig
```

# Contrat d'entrée et de sortie

| Élément | Attendu |
|-----|------------|
| Paquet `plateforme/` | API, base, modèle ; `values.yaml` pour les réglages, `versions.json` pour les versions |
| `controler.py` | aucune faute |
| Argo CD | `Synced` et `Healthy`, sur le dernier commit |
| `http://127.0.0.1:8152/pret` | 200 quand la base répond, 503 sinon |
| Dépôt Git | aucun secret, dans aucun commit |
| Compte rendu | RPO et RTO **mesurés**, avec l'heure du sinistre et l'heure du retour |

**Pour le travail personnel**, le petit opérateur `reconcilier DOSSIER` : ses réglages, ses gestes et ses codes de sortie sont dans la « Référence technique » du cours. Les tests de `examples/25/tests` fixent le reste.

# Travail demandé

## Découverte

**45 minutes : cluster K3s et premier service.**

1. Créez le cluster. Déposez les images. `kubectl get nodes`, `kubectl get pods -A` : que tourne-t-il déjà ?
2. Complétez `premier-service.yaml`. Le Service ne répond pas : trouvez pourquoi avec `kubectl get endpointslices`.
3. Tuez un pod. Combien de secondes avant le remplaçant ? Supprimez ensuite le **Deployment** : que devient la suite ?

## Application

**45 minutes : la plateforme avec Helm.** Écrivez le paquet, ou partez de `fil-rouge/deploiement/plateforme` en ayant supprimé `templates/api.yaml`. Passez-le à `controler.py`. Créez un espace avec `ESPACE=brouillon fil-rouge/deploiement/preparer.sh`, puis installez-y le paquet avec `helm install`. Posez une question, puis retirez tout.

**45 minutes : Argo CD.** Installez-le, appliquez `application.yaml`, et n'utilisez plus `kubectl` que pour lire. Prévoyez **par écrit**, puis essayez : passer à cinq copies à la main ; supprimer un Service ; retirer un fichier du dépôt.

**45 minutes : identités, secrets et réseau.** Appliquez `lecteur.yaml` et prouvez, avec `kubectl auth can-i`, qu'il ne lit aucun secret. Lancez un pod étranger et essayez de joindre la base. Vérifiez que le secret n'est pas dans l'historique de Git.

**30 minutes : livrer par étapes.** `promouvoir.py 1.1.0`, puis `promouvoir.py 1.2.0`, pendant que `trafic.py` tourne dans un autre terminal. Combien d'utilisateurs touchés ? Et avec une montée ordinaire ?

## Approfondissement

**30 minutes : le sinistre.** Annoncez votre RPO et votre RTO. Lancez le trafic, sauvegardez à votre rythme, puis `cluster.sh detruire`, **sans prévenir votre binôme**. À lui de tout remettre. Comparez avec l'annonce.

**Travail personnel, 3 heures : écrire son Argo CD**, dans le langage de votre choix.

# Critères de réussite

- [ ] Un collègue reconstruit la plateforme en lisant seulement le dépôt.
- [ ] Une modification manuelle disparaît, et vous l'aviez prédit.
- [ ] Aucune question perdue pendant la montée vers 1.1.0.
- [ ] La version 1.2.0 est retirée sans votre intervention.
- [ ] La base est injoignable depuis un pod étranger, **preuve à l'appui**.
- [ ] RPO et RTO sont mesurés, et comparés à ce que vous aviez annoncé.

# Commande de test

```bash
python3 scripts/conteneur.py langages python3 examples/25/workflows/livraison/controler.py CHEMIN_DU_PAQUET
python3 examples/25/workflows/cluster/trafic.py --secondes 30
python3 scripts/tester_exemples.py --chapitre 25
```

# Durée par étape

| Étape | Durée |
|---|---|
| Découverte | 45 min |
| Application | 2 h 45 |
| Approfondissement | 30 min |

# Indices

::: {.indice titre="Mon pod reste Pending ou ImagePullBackOff"}
`kubectl describe pod NOM`, et lisez la **fin**. `ImagePullBackOff` : comparez le nom de l'image, registre compris, avec `cluster.sh ssh "sudo k3s ctr images ls -q | grep cursus"`.
:::

::: {.indice titre="Argo CD ne voit pas mon commit"}
Il regarde le dépôt toutes les deux à trois minutes. `depot.sh pousser` lui demande de regarder tout de suite. S'il affiche `Unknown`, il n'arrive pas à **rendre** le paquet : `kubectl -n argocd get application plateforme -o yaml` donne le message.
:::

::: {.indice titre="L'API redémarre deux fois au premier déploiement"}
La base n'est pas encore là, et l'API s'arrête. Kubernetes la relance. C'est normal, et c'est même toute l'idée : pas d'ordre de démarrage à écrire, on recommence jusqu'à ce que cela marche.
:::

::: {.indice titre="Après avoir fermé le réseau, plus rien ne marche"}
Le DNS. « Tout fermer » ferme aussi le port 53. L'API ne sait plus ce que veut dire `base`.
:::
