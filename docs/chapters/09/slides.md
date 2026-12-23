# Le problème

## La facture a doublé

- **Qui** a dépensé ?
- **Pourquoi** maintenant ?
- **Comment** l'empêcher ?
- Et jeudi, deux heures d'arrêt : le fournisseur était tombé

::: notes
**À dire** : Une clé par équipe, collée dans le code. Personne ne compte.

**Question à poser** : Qui, chez vous, sait répondre à ces trois questions ?

**Durée** : 3 minutes.
:::

# Le prix d'une requête

## Distance et attente

- Un taxi facture deux tarifs
- Un modèle aussi : ce qu'il **lit**, ce qu'il **écrit**
- 1 $ par million = **1 microdollar par jeton**

::: notes
**À dire** : Écrire coûte ici cinq fois plus : un passage complet par jeton.

**Durée** : 4 minutes.
:::

## À la main

```text
3 000 lus    × 2   =  6 000
  200 écrits × 10  =  2 000
                      8 000 microdollars
1 000 requêtes     =  8 $
```

::: notes
**À dire** : Faire calculer avant d'afficher. La lecture pèse les trois quarts.

**Question à poser** : Raccourcir le prompt, ou la réponse ?

**Durée** : 5 minutes.
:::

## Le cache change tout

| Pour 1 000 requêtes | Sans | Avec |
|---|---|---|
| petit | 0,40 $ | 0,17 $ |
| moyen | 8,00 $ | 3,25 $ |
| grand | 16,00 $ | 6,50 $ |

::: notes
**À dire** : 3 000 jetons lus, 2 500 en cache, 200 écrits. Du petit au grand : 40 fois.

**Erreur fréquente** : compter les jetons en cache en plus de l'entrée. Selon le format, ils y sont déjà.

**Durée** : 4 minutes.
:::

## Une conversation s'alourdit

| Tours | Sans cache | Avec |
|---|---|---|
| 1 | 6,1 | 7,1 |
| 20 | 217 | 65 |
| 50 | **918** | 175 |

::: notes
**À dire** : Millièmes de dollar. Tout l'historique repart à chaque tour.

**Question à poser** : Pourquoi la première ligne est-elle plus chère avec le cache ?

**Durée** : 4 minutes.
:::

## Mini-lab 1 : le coût d'une conversation

- Deux tours à la main
- Puis le programme
- À partir de quel tour le cache est-il rentable ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Une seule porte

## La gateway

![](diagrams/role.dot){width=100%}

::: notes
**À dire** : Interphone d'immeuble : une porte, une liste, un carnet. Si elle tombe, tout s'arrête.

**Question à poser** : Que se passe-t-il si la gateway tombe ?

**Durée** : 4 minutes.
:::

## Sept fonctions

- Format unique et **alias**
- Clés par équipe
- Repli
- Quotas et budgets
- Cache et coûts

::: notes
**À dire** : L'alias : changer de modèle sans toucher aux applications. Mais évaluer d'abord.

**Durée** : 3 minutes.
:::

## Du moins cher au plus cher

![](diagrams/controles.dot){width=100%}

::: notes
**À dire** : Chaque refus arrive avant la dépense.

**Question à poser** : Pourquoi vérifier la clé avant le corps ?

**Durée** : 4 minutes.
:::

# Tenir un budget

## Dix requêtes, un budget pour trois

```text
vérifier, puis payer  : 100 dépensés
réserver, puis régler :  30 dépensés
```

- Vendre dix fois le dernier billet
- Le prix exact arrive **après**

::: notes
**À dire** : 02_reserver.py. Laisser chercher la cause.

**Question à poser** : Où est l'erreur ?

**Durée** : 4 minutes.
:::

## Comme à l'hôtel

1. Calculer le **pire** prix
2. Le bloquer, ou refuser
3. Appeler le modèle
4. Débiter le vrai prix, libérer le reste

::: notes
**À dire** : Il faut borner la sortie : sinon, pas de pire prix.

**Erreur fréquente** : oublier « n: 50 », cinquante réponses pour une réservation.

**Durée** : 4 minutes.
:::

## Le prix de la prudence

| Simultanées | Sans | Avec |
|---|---|---|
| 1 | 1 020 | 930 |
| 10 | 1 200 | 930 |
| 50 | **1 500** | 930 |

::: notes
**À dire** : Budget de 1 000. On perd 7 %, on ne dépasse jamais.

**Question à poser** : Alerte ou plafond ferme : que choisir ?

**Durée** : 3 minutes.
:::

## Mini-lab 3 : observer le dépassement

- Voir le dépassement grandir
- Réserver, puis alerter
- Une réservation orpheline : que faire ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Survivre à une panne

## Le repli

![](diagrams/repli.puml){height=78%}

::: notes
**À dire** : Le client voit une réponse un peu plus lente.

**Durée** : 4 minutes.
:::

## Se replier, ou non

| Réponse | Repli |
|---|---|
| 5xx, 429, délai | oui |
| 401, 403 | oui, avec alerte |
| 200 illisible | oui |
| 400, 422 | **non** |
| flux déjà commencé | **non** |

::: notes
**À dire** : Un 400 serait un 400 partout. Un flux commencé : des mots sont affichés.

**Question à poser** : Pourquoi un 401 du fournisseur ne concerne-t-il pas le client ?

**Durée** : 5 minutes.
:::

## Laisser reposer

![](diagrams/repos.puml){height=62%}

Attente moyenne : 6,0 s, puis **1,3 s**

::: notes
**À dire** : 03_repli.py, temps simulé. Le disjoncteur du chapitre 02, partagé par tous.

**Durée** : 4 minutes.
:::

# Ne pas payer deux fois

## Le cache exact

| Durée | 60 % fréquentes | 10 % |
|---|---|---|
| 5 min | 29 % | 2 % |
| 1 h | 52 % | 6 % |
| 1 jour | 57 % | 8 % |

::: notes
**À dire** : Trafic fabriqué. Le gain dépend du trafic, pas du cache.

**Erreur fréquente** : oublier l'équipe dans la clé, et servir les données d'une autre.

**Durée** : 4 minutes.
:::

## « Proche » n'est pas « identique »

```text
en cache : Comment activer la double authentification…
0.88  Comment désactiver la double authentification…
```

- Réponse **servie**, et fausse
- Mesurer les erreurs avant d'activer

::: notes
**À dire** : 04_semantique.py. Mesure volontairement simple, le risque demeure avec de vrais vecteurs.

**Durée** : 4 minutes.
:::

## Mini-lab 2 : le gain d'un cache

- Que mettre dans la clé ?
- Que ne faut-il jamais garder ?
- Prédire, puis mesurer

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Choisir le modèle

## Prévoir, ou essayer

![](diagrams/routage.dot){width=100%}

::: notes
**À dire** : Règle ou classifieur, ou cascade. Les articles annoncent jusqu'à 98 % d'économie sur leurs jeux.

**Durée** : 3 minutes.
:::

## Notre essai

| Stratégie | Faciles | Difficiles | Jetons |
|---|---|---|---|
| direct | 24 | 0 | 301 |
| par étapes | **30** | 19–20 | ~3 480 |
| règle | 24 | 18–21 | ~3 040 |
| cascade | 29 | 19–23 | **~4 170** |

::: notes
**À dire** : Sur 30 et 30, trois passages. La cascade coûte plus que le traitement cher partout.

**Question à poser** : Pourquoi router n'a-t-il presque rien rapporté ?

**Durée** : 6 minutes.
:::

## Quand router ?

- Trafic surtout **facile**
- Écart de prix **grand**
- Petit modèle bon sur ces cas
- Sinon : un seul modèle, moins cher

::: notes
**À dire** : Avec un écart de 3 et 60 % de réussite, la cascade coûte 1,07 fois le grand.

**Durée** : 3 minutes.
:::

# Local ou distant

## Un seuil, pas une opinion

| Modèle remplacé | Seuil mensuel |
|---|---|
| petit | hors de portée |
| moyen | 373 000 requêtes |
| grand | 186 000 requêtes |

::: notes
**À dire** : 1 050 $ fixes : 650 de location, 400 supposés. Comparer à qualité égale : un modèle de 2 milliards ne remplace pas un grand.

**Question à poser** : Quelle hypothèse vérifieriez-vous d'abord ?

**Durée** : 5 minutes.
:::

## Une machine pleine

| Clients | Watts | Wh pour 1 000 |
|---|---|---|
| 1 | 29,2 | 27 |
| 8 | 29,0 | 6 |
| 16 | 28,9 | **5** |

::: notes
**À dire** : Carte graphique seule. La puissance ne change pas, le travail oui.

**Question à poser** : Que coûte une machine allumée la nuit ?

**Durée** : 4 minutes.
:::

# En vrai, avec LiteLLM

## Huit nœuds

![](diagrams/workflow.dot){height=74%}

::: notes
**À dire** : Parcourir le chemin de l'alias à la dépense.

**Durée** : 5 minutes.
:::

## Le repli qui n'a pas eu lieu

- `fallbacks` bien configuré
- Équipe support : 200
- Équipe ventes : **429**
- Cause : aucun droit sur le modèle de **secours**

::: notes
**À dire** : Trouvé en essayant. Le journal le dit, le client ne le voit pas.

**Question à poser** : Comment l'auriez-vous découvert avant la panne ?

**Durée** : 5 minutes.
:::

## Le budget franchi

![](images/equipes.png){height=74%}

::: notes
**À dire** : 0,000664 $ sur 0,0005. LiteLLM compare la dépense passée : la requête qui franchit la limite passe.

**Durée** : 4 minutes.
:::

## Incident : la facture double

- 4,38 $ puis 8,83 $
- 751 requêtes, puis 756
- Trois équipes, un journal
- Une fausse piste

::: notes
**À dire** : 30 minutes. La cause : part de cache de 92 % à 0 % au support, version 2.4.

**Question à poser** : Quelle colonne regarder en premier ?

**Durée** : 3 minutes.
:::

## Étude de cas : 2,43 $ à 0,77 $

- Cloudflare, revue de code
- Première requête : 14–26 % en cache, puis **plus de 91 %**
- Code : 0,65 $ ; modèles et effort : 1,06 $
- La **qualité** suivie en même temps

::: notes
**À dire** : Octobre 2026. L'équipe reconnaît que ce n'est pas une expérience contrôlée.

**Question à poser** : Que vaudrait ce chiffre sans mesure de qualité ?

**Durée** : 6 minutes.
:::

## À retenir

- 1 $ par million = 1 microdollar par jeton
- Le cache : premier gain, premier à casser
- Un budget ferme se réserve
- Un repli s'essaie avant la panne
- Coût par tâche **réussie**

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Relayer et chiffrer
- Refuser avant de dépenser
- Se replier, puis reposer
- Router et calculer un seuil

::: notes
**À dire** : 22 tests, trois solutions : Python, Go, Node.js.

**Durée** : 2 minutes.
:::
