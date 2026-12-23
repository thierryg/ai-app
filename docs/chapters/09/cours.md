# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 8 h encadrées (cours 2 h, démonstration 1 h, pratique 4 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitre 06, notions de coût |
| Chapitres liés | 05 (modèle local), 07 (préfixe stable), 22 (observabilité), 28 (LLMOps) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les fonctions d'une gateway | Schéma complété |
| Expliquer | Expliquer le coût d'une requête | Calcul exact à partir des compteurs de jetons |
| Développer | Déployer une gateway avec budget et repli | Panne du fournisseur invisible pour le client |
| Diagnostiquer | Diagnostiquer une dérive de coût | Trouver l'usage responsable dans les journaux |
| Concevoir | Choisir entre local et distant | Seuil de rentabilité calculé avec hypothèses explicites |

# Le problème

Lundi matin, le directeur financier vous montre la facture d'IA. Elle a doublé. Il pose trois questions.

- *Qui* a dépensé ?
- *Pourquoi* maintenant ?
- *Comment* empêcher que cela recommence ?

Vous ouvrez le code. L'équipe support appelle un fournisseur, l'équipe ventes un autre. Chacune a sa clé, collée dans sa configuration. Personne ne compte. Et quand le premier fournisseur est tombé jeudi, le support s'est arrêté deux heures, alors que le second fonctionnait.

Une seule pièce manque, et elle répond aux trois questions : la **gateway**, ou passerelle. Un serveur placé entre vos applications et les modèles. Toutes les demandes y passent.

**La question de ce chapitre** : comment savoir ce que coûte chaque réponse, et garder le service debout quand un fournisseur tombe ?

::: attention
**Conditions des mesures.** Qwen3.5-2B, llama.cpp 1.2.0, RTX A500 Laptop, LiteLLM 1.115.0, le 24 décembre 2026. Les prix cités sont relevés ce même jour. Ils changent souvent : relisez toujours la page du fournisseur.
:::

# Concepts

Nous partirons du prix d'une seule requête. Puis nous construirons la gateway autour.

## Le prix d'une requête

**La question.** Une réponse coûte combien ?

**L'intuition.** Un taxi facture deux choses : la distance et l'attente, à des tarifs différents. Un modèle facture ce qu'il **lit** et ce qu'il **écrit**. Écrire coûte ici cinq fois plus cher que lire, parce que chaque jeton écrit demande un passage complet dans le modèle (chapitre 04).

**À la main.** Un prix s'exprime en dollars par **million de jetons**. Voici l'astuce qui évite les erreurs de zéros :

> 1 $ par million de jetons = 1 *microdollar* par jeton.

Prenons 3 000 jetons lus à 2 $ et 200 jetons écrits à 10 $ :

$$3\,000 \times 2 + 200 \times 10 = 8\,000 \text{ microdollars}$$

Soit 0,008 $.

Mille requêtes identiques coûtent 8 $.

::: arret
Sur ces 8 000 microdollars, quelle part vient de la lecture ? Que feriez-vous en premier pour réduire la facture : raccourcir la réponse, ou raccourcir le prompt ?
:::

::: reponse
La lecture compte pour 6 000 sur 8 000, soit les trois quarts. Le jeton écrit est cinq fois plus cher, mais il y a quinze fois plus de jetons lus. Ici, le prompt d'abord. Faites toujours le calcul : l'intuition se trompe souvent.
:::

### Le cache du fournisseur change tout

Le chapitre 07 l'a montré : si le *début* du prompt est identique à un appel récent, le fournisseur ne le recalcule pas. Il le facture beaucoup moins cher.

```text
une requête : 3 000 jetons lus, 200 écrits         sans cache   2 500 en cache
petit (Haiku 5.5)    pour 1 000 requêtes                0.40 $          0.17 $
moyen (Sonnet 5.6)   pour 1 000 requêtes                8.00 $          3.25 $
grand (Opus 5.6)     pour 1 000 requêtes               16.00 $          6.50 $
```

Regardez aussi l'écart *entre* les modèles : 40 fois, du plus petit au plus grand.

```{include="examples/09/exemples-cours/01_prix.py" lignes="8-10"}
```

::: attention
**Quatre pièges de lecture.** Dans le format Chat Completions, les jetons en cache sont **inclus** dans `prompt_tokens`. Dans le format Messages, ils sont comptés **à part** : `input_tokens` les exclut. Certains fournisseurs facturent aussi l'*écriture* du cache, plus cher que la lecture normale. Enfin, les jetons de raisonnement sont facturés comme de la sortie, même s'ils ne sont pas affichés.
:::

### Une conversation coûte plus que ses messages

Le modèle n'a pas de mémoire. À chaque tour, tout l'historique repart (chapitre 06). Avec un prompt système de 2 000 jetons, des questions de 50 et des réponses de 200 :

| Tours | Sans cache | Avec cache |
|---|---|---|
| 1 | 6,1 | 7,1 |
| 5 | 35,5 | 18,6 |
| 20 | 217,0 | 65,2 |
| 50 | **917,5** | 175,2 |

: Coût cumulé d'une conversation, en millièmes de dollar, au tarif moyen {#tbl:conversation}

De 20 à 50 tours, la longueur est multipliée par 2,5, le coût sans cache par **4,2**. Notez aussi la première ligne : le cache coûte *plus* cher si la conversation s'arrête aussitôt.

::: {.minilab titre="n° 1, calculer le coût d'une conversation (30 min)"}
Dossier `examples/09/mini-labs/1-cout`.

1. Calculez à la main les deux premiers tours, avec et sans cache.
2. Complétez `cout_tour` et `conversation`.
3. À partir de quel tour le cache devient-il rentable ?

**Point de contrôle** : les tests passent, et votre calcul à la main donne 6 100 microdollars pour le premier tour.
:::

## Pourquoi une gateway

**La question.** Un client bien écrit sait déjà réessayer et compter. Pourquoi ajouter un serveur ?

**L'intuition.** Dans un immeuble, chaque habitant pourrait surveiller la porte. On installe plutôt un interphone : une seule porte, une seule liste, un seul carnet. Le prix à payer est connu : si l'interphone tombe, plus personne n'entre.

![Une seule porte entre les équipes et les modèles](diagrams/role.dot){#fig:role width=96%}

| Fonction | Sans gateway | Avec |
|---------|-------------|-------------|
| **API unifiée** | un client par fournisseur | un seul format |
| **Alias** | nom du modèle dans le code | `standard`, changé en un endroit |
| **Clés** | clé du fournisseur chez chaque équipe | une clé par équipe, révocable |
| **Repli** | chaque équipe l'écrit, ou l'oublie | une règle pour tous |
| **Quota, budget** | découverts sur la facture | refusés avant l'appel |
| **Cache** | un par application | partagé et contrôlé |
| **Coûts** | un total mensuel | par équipe et par requête |

: Sept fonctions d'une gateway {#tbl:fonctions}

L'**alias** est la moins spectaculaire et peut-être la plus utile. L'application demande `standard`. Le jour où vous changez de modèle, aucune application n'est redéployée. Mais attention : changer le modèle derrière un alias change *toutes* les réponses. Passez d'abord votre évaluation (chapitre 07).

::: question
**« N'est-ce pas un point de panne unique ? »** Si. Lancez au moins deux exemplaires derrière un répartiteur, gardez-la simple, et surveillez-la en premier. Pour un script isolé, elle est inutile.
:::

## Six contrôles, dans le bon ordre

**La question.** Une demande arrive. Que vérifier d'abord ?

![Les refus arrivent avant la dépense](diagrams/controles.dot){#fig:controles width=100%}

La règle est simple : **du moins cher au plus cher**. Une clé inconnue se refuse en une fraction de milliseconde. Il serait absurde de lire un corps d'un mégaoctet d'abord.

| Refus | Code | Le client doit |
|----------|---|-----------|
| Clé inconnue | 401 | corriger sa configuration |
| Modèle non permis | 403 | demander l'accès |
| Trop de requêtes | 429 et `Retry-After` | attendre, puis réessayer |
| Budget épuisé | 402 | **ne pas** réessayer |
| Aucun fournisseur | 502 ou 503 | réessayer plus tard |

: Un code par situation, dans notre atelier {#tbl:codes}

Pourquoi 402 et non 429 pour le budget ? Parce que presque tous les clients réessaient un 429. Dix essais n'augmenteront pas le budget. Les gateways ne s'accordent pas sur ce code : LiteLLM 1.115.0 nous a renvoyé un 422.

### Réserver avant de payer

Le prix exact n'est connu qu'**après** la réponse. Alors, comment refuser *avant* ? Dix requêtes arrivent au même instant, avec un budget pour trois :

```text
budget 30
vérifier, puis payer : 100 dépensés
réserver, puis régler : 30 dépensés
```

Dans le premier cas, chacune regarde le compteur, voit zéro, et passe. C'est la même erreur que vendre dix fois le dernier billet.

**Le mécanisme.** Un hôtel bloque une somme sur votre carte à l'arrivée, puis débite le vrai montant au départ. Faites de même :

1. calculer le **pire** prix : entrée estimée au plus haut, plus `max_tokens` écrits en entier ;
2. le bloquer, ou refuser ;
3. appeler le modèle ;
4. débiter le vrai prix et libérer le reste.

```{include="examples/09/solution/python3/gateway.py" lignes="63-67"}
```

Le pire prix n'existe que si la sortie est **bornée**. La gateway impose donc `max_tokens` à chaque requête. Elle refuse aussi `n: 50`, qui demanderait cinquante réponses pour une seule réservation.

**Ce que cela coûte.** Une réservation trop large refuse trop tôt :

| Requêtes simultanées | Sans réservation | Avec réservation |
|----|----|----|
| 1 | 1 020 | 930 |
| 10 | 1 200 | 930 |
| 50 | **1 500** | 930 |

: Dépense finale pour un budget de 1 000 {#tbl:reserve}

On perd 7 % du budget, et l'on ne dépasse jamais. À vous de choisir. Un budget *d'alerte* peut se passer de réservation, un budget *ferme*, non.

::: {.minilab titre="n° 3, fixer un budget et observer son dépassement (30 min)"}
Dossier `examples/09/mini-labs/3-budget`.

1. Lancez `corrige.py` : où apparaît le dépassement, et pourquoi grandit-il ?
2. Complétez `reserver`, puis les alertes à 50 % et 80 %.
3. Une requête réserve 100 et le programme s'arrête brutalement. Que devient la réservation ?

**Point de contrôle** : les tests passent, et vous proposez une solution au point 3.
:::

## Le repli

**La question.** Le fournisseur renvoie une erreur 503. L'utilisateur doit-il le savoir ?

![Le client ne voit qu'une réponse un peu plus lente](diagrams/repli.puml){#fig:repli width=80%}

Tout l'art est de savoir *quand* se replier :

| Le fournisseur répond | Se replier ? | Pourquoi |
|------------|---|------------------|
| 500, 502, 503, connexion refusée | oui | la panne est chez lui |
| 429 | oui | il est saturé, un autre ne l'est pas |
| 401, 403 | oui, avec alerte | c'est *notre* clé, pas celle du client |
| 200 mais illisible | oui | un 200 n'est pas une promesse |
| 400, 422 | **non** | la requête est fautive, elle le serait ailleurs |
| le délai est dépassé | oui, une fois | mais l'appel perdu est peut-être facturé |
| le flux est coupé au milieu | **non** | des mots sont déjà affichés |

: Se replier, ou non {#tbl:repli}

```{include="examples/09/solution/python3/gateway.py" lignes="142-146"}
```

### Laisser reposer un fournisseur malade

Un fournisseur qui ne répond plus est pire qu'un fournisseur qui refuse. Chaque requête attend tout le délai avant de se replier. Une requête par seconde pendant une minute, en temps simulé :

```text
repli seul                     attente moyenne 6.0 s   requêtes ralenties 60/60
repli et repos après 3 échecs  attente moyenne 1.3 s   requêtes ralenties 4/60
```

![Trois échecs de suite, puis dix secondes de repos](diagrams/repos.puml){#fig:repos width=58%}

C'est le **disjoncteur** du chapitre 02, placé au bon endroit : un seul pour toute l'entreprise.

::: attention
**Le secours a un prix et un caractère.** Il coûte peut-être deux fois plus cher : prévoyez-le dans la réservation. Et il répond autrement : évaluez vos prompts sur les *deux* modèles, avant la panne.
:::

## Le cache de réponses

Le cache du fournisseur évite de *relire*. Un **cache de réponses** évite l'appel entier : même question, même réponse, coût nul.

**Le cache exact** compare une empreinte de la requête. Quel gain ? Cela dépend entièrement du trafic. Sur un trafic fabriqué :

| Durée de vie | 60 % de questions fréquentes | 10 % |
|------|----|----|
| 5 minutes | 29 % servies | 2 % |
| 1 heure | 52 % | 6 % |
| 1 jour | 57 % | 8 % |

: Part des requêtes servies par le cache {#tbl:cache}

Une durée longue sert plus, et sert plus *vieux*. Des horaires d'ouverture supportent une journée. L'état d'un serveur, non.

Quatre règles, toutes vérifiées dans le mini-lab :

- **l'équipe entre dans la clé** : une réponse peut contenir ses données ;
- on ne garde pas une réponse avec du hasard demandé ;
- ni une réponse avec des outils ;
- ni une réponse coupée.

**Le cache par ressemblance**, ou sémantique, sert aussi une question *proche*. Regardez ce que « proche » veut dire :

```text
en cache : Comment activer la double authentification sur mon compte ?
0.88  SERVIE DU CACHE    attendu : autre réponse  Comment désactiver la double authentification sur mon compte ?
0.10  envoyée au modèle  attendu : même réponse   Je veux mettre en place la validation en deux étapes.
```

« Désactiver » reçoit la réponse d'« activer ». Notre mesure est volontairement simple, elle compte les mots communs. Un bon modèle de vecteurs fait mieux (chapitre 11), mais le risque demeure : *proche* n'est pas *identique*. N'utilisez ce cache qu'après avoir mesuré ses erreurs sur vos questions.

::: {.minilab titre="n° 2, mesurer le gain d'un cache (30 min)"}
Dossier `examples/09/mini-labs/2-cache`.

1. Complétez la clé. Quels champs changent la réponse ?
2. Écrivez les refus de mise en cache, puis la durée de vie.
3. Relancez la mesure avec 30 % de questions fréquentes. Prédisez d'abord.

**Point de contrôle** : les tests passent. Deux équipes ne partagent jamais une réponse.
:::

## Router vers le bon modèle

**La question.** Le grand modèle coûte 40 fois plus que le petit. Faut-il l'utiliser pour « Quels sont vos horaires ? »

![Deux façons de choisir : prévoir, ou essayer](diagrams/routage.dot){#fig:routage width=100%}

**Prévoir** : une règle ou un petit classifieur lit la question et choisit. **Essayer** : c'est la **cascade**. Le petit modèle répond d'abord, et l'on ne paie le grand que si la réponse semble douteuse.

Les travaux publiés sont encourageants. *FrugalGPT* annonce jusqu'à 98 % d'économie à qualité égale, sur ses jeux d'essai [@chen2023frugalgpt]. *RouteLLM* annonce un coût divisé par plus de deux dans certains cas [@ong2024routellm]. « Jusqu'à » et « certains cas » : que se passe-t-il chez *nous* ?

**Notre essai.** Soixante problèmes de calcul, trente faciles et trente difficiles. Même modèle, deux traitements : réponse directe, ou étape par étape, qui écrit bien plus de jetons et joue le rôle du modèle cher. Trois passages :

| Stratégie | Faciles justes | Difficiles justes | Jetons écrits |
|-------------|----|----|-----|
| Tout direct | 24 / 30 | 0 / 30 | 301 |
| Tout par étapes | **30** / 30 | 19 ou 20 / 30 | 3 452 à 3 501 |
| Règle : plus de deux nombres | 24 / 30 | 18 à 21 / 30 | 3 005 à 3 065 |
| Cascade : trois essais d'accord | 29 / 30 | 19 à 23 / 30 | 4 100 à 4 229 |

: Router n'est pas gratuit {#tbl:routage}

**Ce résultat surprend, et il est utile.**

- La règle économise environ 13 % seulement, et perd six bonnes réponses faciles.
- La cascade coûte **plus** cher que le traitement cher partout : ses trois essais s'ajoutent, et presque toutes les questions difficiles finissent quand même par le payer.

Pourquoi ? Parce que la dépense vient des questions difficiles, et qu'on les paie toujours. Le routage brille quand le trafic est surtout **facile** et l'écart de prix **grand**. Le calcul le montre :

```text
réussite du petit   grand = 40 x petit   grand = 3 x petit      (coût, base 1 = tout au grand)
              90%                 0.15                0.77
              60%                 0.45                1.07
              30%                 0.75                1.37
```

Avec un grand modèle trois fois plus cher seulement, une cascade qui réussit 60 % du temps fait *perdre* de l'argent.

::: question
**« Alors, faut-il router ? »** Mesurez trois nombres d'abord : la part de questions faciles, l'écart de prix, et la qualité du petit sur ces questions-là. Et essayez avant tout le plus simple : un seul modèle, moins cher, sur *tout* le trafic.
:::

## Local ou distant

**La question.** « Achetons une carte graphique, les jetons seront gratuits. » Vraiment ?

Un modèle distant se paie **à l'usage**. Un modèle local se paie **au mois**, même la nuit. Comparer les deux revient à chercher un **seuil** : le nombre de requêtes où les deux coûtent autant.

$$\text{seuil} = \frac{\text{coût fixe du mois}}{\text{prix distant d'une requête}}$$

**À la main.** Une RTX 4090 se loue 0,89 $ de l'heure chez RunPod. Sur 730 heures : 650 $. Ajoutons 400 $ d'exploitation, une valeur *supposée*. Coût fixe : 1 050 $ par mois. Une requête type lit 408 jetons et en écrit 200.

| Modèle distant remplacé | Pour 1 000 requêtes | Seuil mensuel | Occupation nécessaire |
|----------|----|-----|-------|
| petit, 0,10 $ et 0,50 $ | 0,14 $ | 7 455 000 | impossible ici |
| moyen, 2 $ et 10 $ | 2,82 $ | 373 000 | 11 % |
| grand, 4 $ et 20 $ | 5,63 $ | 186 000 | 6 % |

: Le seuil de rentabilité dépend du modèle remplacé {#tbl:seuil}

Trois lectures.

**Face au petit modèle distant, le local ne gagne jamais ici.** Il faudrait plus de requêtes que la machine n'en traite.

**Face au grand, le seuil est bas… mais la comparaison est fausse.** Notre modèle local a deux milliards de paramètres. Il ne remplace pas un grand modèle. Comparez toujours à **qualité égale** sur *votre* tâche.

**Le coût n'est pas la seule raison.** Des données qui ne doivent pas sortir, un fonctionnement sans Internet, un délai garanti : ces raisons suffisent parfois. Dites-le alors ainsi, sans inventer une économie.

```{include="examples/09/exemples-cours/05_seuil.py" lignes="3-8"}
```

::: attention
**Une hypothèse cachée est une erreur.** Le débit vient de *notre* petite carte, pas d'une 4090. L'exploitation est une estimation. Changez une ligne, relancez, et regardez si la décision change. Si oui, c'est ce nombre-là qu'il faut mesurer.
:::

## L'énergie

**La question.** Combien d'électricité pour une réponse ?

Nous avons relevé la puissance de la carte pendant que des clients l'occupaient, avec autant de places que de clients :

| Clients simultanés | Requêtes par heure | Puissance | Pour 1 000 requêtes |
|---|---|---|---|
| 1 | 1 078 | 29,2 W | 27 Wh |
| 4 | 3 044 | 29,3 W | 10 Wh |
| 8 | 4 501 | 29,0 W | 6 Wh |
| 16 | 5 917 | 28,9 W | **5 Wh** |

: Q4_K_M, 408 jetons lus et 200 écrits par requête, carte graphique seule {#tbl:energie}

**La puissance ne bouge pas.** Occupée par une personne ou par seize, la carte consomme autant. L'énergie *par réponse* est donc divisée par cinq. Une machine à moitié vide gaspille deux fois : de l'argent et de l'électricité.

Au tarif réglementé français d'août 2026, 0,2001 € le kWh, mille réponses à huit clients coûtent environ 0,001 € d'électricité. L'électricité de la carte n'est pas votre problème de *coût* ; le loyer et le travail le sont. Ce chiffre exclut le processeur, le refroidissement et la fabrication du matériel.

::: question
**« Et si le serveur a plus de places que de clients ? »** Nous avons été surpris. Avec 16 places et le modèle Q8_0, huit clients obtenaient ensemble 49 à 89 jetons par seconde selon le passage, et seize clients 243 à 255. Nous n'avons pas établi la cause. Retenez la méthode : réglez `-np` sur votre charge réelle, et mesurez.
:::

# Architecture

| Pièce | Responsabilité | Où dans l'atelier |
|---------|-------------|---------|
| Identité | empreinte de la clé, équipe | `identifier` |
| Préparation | format, modèle permis, sortie bornée | `preparer` |
| Compte | quota, réservation, dépense | `Compte` |
| Routage | alias vers une liste de cibles | `choisir` |
| Repli | ordre, délai, repos | `essayer` |
| Relais | flux ligne à ligne, compteurs | `relayer` |
| Journal | une ligne par requête, sans texte | fin de `do_POST` |

: Les pièces d'une gateway {#tbl:pieces}

**Compter en entiers.** Additionner des millions de petits nombres à virgule accumule des erreurs. Nous comptons en **nanodollars** entiers. La somme des lignes du journal égale toujours le total.

**Un compteur absent n'est pas un zéro.** Dans un flux, le fournisseur n'envoie les compteurs que si l'on demande `include_usage`. La gateway l'ajoute elle-même. Et si le flux se coupe avant ? Elle facture la réservation. Mieux vaut surestimer qu'ignorer.

**Dans le fil rouge.** L'incrément 09 place cette gateway entre l'assistant et le modèle. L'application change trois variables, et pas une ligne de code.

# Workflow complet

**Dossier** : `examples/09/workflows/litellm`. LiteLLM devant deux faux fournisseurs, avec PostgreSQL pour les comptes. Aucun appel payant.

![Huit nœuds, de l'alias à la dépense enregistrée](diagrams/workflow.dot){#fig:workflow width=88%}

```bash
cd examples/09/workflows/litellm
cp .env.example .env            # puis remplacez les valeurs
docker compose up -d --build --wait
python3 essai.py
```

L'image pèse 1,75 Go, et la gateway occupait environ 900 Mo de mémoire chez nous.

```{include="examples/09/workflows/litellm/config.yaml" lignes="2-19"}
```

**Nœud 1, recevoir un alias.** *Entrée* : `standard`. *Erreur possible* : un nom inconnu. *Reprise* : refus, sans dire quels modèles existent.

**Nœud 2, identifier.** *Entrée* : une **clé virtuelle**, créée par la gateway pour une équipe. *Erreur possible* : clé inconnue, 401. *Reprise* : aucune. La clé du fournisseur, elle, ne quitte jamais la gateway.

**Nœud 3, vérifier le budget et le quota.** *Erreur possible* : budget épuisé. *Reprise* : attendre la nouvelle période, ou demander une hausse.

**Nœud 4, chercher dans le cache.** *Sortie* : la réponse déjà connue, à coût nul. Ici, chaque requête doit le demander (`default_off`). C'est le réglage prudent.

**Nœud 5, appeler le principal.** *Erreur possible* : panne ou délai. *Reprise* : un nouvel essai, puis le nœud 6.

**Nœud 6, se replier.** *Condition* : l'équipe a aussi droit au modèle de secours. Nous y revenons.

**Nœud 7, chiffrer.** *Entrée* : les compteurs et `model_info`. *Erreur possible* : un prix oublié. *Reprise* : aucune, la dépense vaut zéro *en silence*. Vérifiez un prix à la main.

**Nœud 8, enregistrer.** *Sortie* : une ligne en base, sans le texte (`turn_off_message_logging`). Les écritures se font par lots, donc avec quelques secondes de retard.

### Ce que l'essai révèle

```text
4. le fournisseur principal s'arrête
  200   8318 ms  groupe=secours  coût=8.800000000000001e-05  Écho : Question 0
  200   3052 ms  groupe=secours  coût=8.800000000000001e-05  Écho : Question 1
  200     78 ms  groupe=secours  coût=8.800000000000001e-05  Écho : Question 2
   la même panne, vue par une équipe qui n'a pas droit au modèle de secours
  429     22 ms  groupe=None  coût=0  No deployments available for selected model…
5. budget de l'équipe ventes : 0,0005 $
  200     42 ms  groupe=standard  coût=0.000664  Écho : Argumentaire 0 très dét
  422     27 ms  groupe=None  coût=None  Budget has been exceeded!…
```

**Le repli fonctionne**, et la mise au repos se voit : 8 secondes, puis 3, puis 78 millisecondes.

**Mais il a été sauté pour l'équipe ventes.** La configuration contient bien `fallbacks`. Pourtant, ventes n'a que le droit `standard`. Le journal de la gateway l'explique : *« Fallback to secours was skipped because the caller is not authorized to call it »*. C'est logique, et invisible jusqu'au jour de la panne. Le client, lui, ne voit qu'un 429 trompeur.

**Et le budget a été dépassé** : 0,000664 $ dépensés sur 0,0005. LiteLLM compare la dépense *passée*. La requête qui franchit la limite passe donc. Vous savez maintenant pourquoi notre atelier réserve.

![Le tableau de bord après l'essai : ventes a franchi son budget](images/equipes.png){#fig:equipes width=92%}

::: retenir
**Une panne se répète avant d'arriver.** Arrêtez un fournisseur un mardi matin, exprès, avec la clé de *chaque* équipe. Un repli jamais essayé est une supposition.
:::

# Technologies

Ce chapitre **pratique** LiteLLM, PostgreSQL, Docker Compose et une gateway écrite à la main. Les autres outils sont comparés d'après leur documentation.

<!-- acteurs gateway : Gateways et routeurs de modèles -->

| Situation | Choix raisonnable |
|----------------|-------------|
| Une application, un fournisseur | aucun outil : un client soigné |
| Plusieurs équipes, plusieurs fournisseurs | LiteLLM ou équivalent, chez vous |
| Une gateway d'API déjà en place | ses extensions IA, comme chez Kong |
| Aucune exploitation possible | un service hébergé, en acceptant que tout y passe |
| Comprendre ou auditer | trois cents lignes à vous, comme l'atelier, hors production |

**Une gateway concentre les clés.** Le chapitre 01 a étudié la compromission d'un paquet LiteLLM. Épinglez l'image par son empreinte, comme dans notre `compose.yaml`, et vérifiez sa signature : la page de chaque version donne la commande `cosign` (chapitre 03).

# Référence technique

## Formules

| Grandeur | Formule |
|----------------|---------------|
| Prix par jeton | 1 $ par million = 1 microdollar = 1 000 nanodollars |
| Coût d'une requête | (entrée − cache) × prix lu + cache × prix cache + sortie × prix écrit |
| Pire prix | octets reçus × prix lu + `max_tokens` × prix écrit |
| Seuil de rentabilité | coût fixe mensuel / prix distant d'une requête |
| Coût d'une cascade | petit + vérification + (1 − réussite) × grand |
| Énergie par requête | puissance × durée / requêtes servies |
| Coût utile | dépense totale / tâches **réussies** |

La dernière ligne est la plus importante. Un modèle deux fois moins cher, qui échoue une fois sur deux et fait recommencer, n'est pas moins cher.

## Où lire les compteurs

| | Chat Completions | Messages |
|--------|---------------|---------------|
| Lu | `prompt_tokens`, cache compris | `input_tokens`, cache **exclu** |
| Lu en cache | `cached_tokens`, dans `prompt_tokens_details` | `cache_read_input_tokens` |
| Écrit en cache | selon le fournisseur | `cache_creation_input_tokens` |
| Écrit | `completion_tokens` | `output_tokens` |
| En flux | dernier fragment, avec `include_usage` | `message_start`, puis `message_delta` |

## Prix relevés le 24 décembre 2026

Le traitement différé, ou *batch*, y est facturé moitié prix. Notez le seuil de Haiku 5.5 : au-delà de 100 000 jetons, **toute** la requête passe au tarif supérieur.

| Modèle | Lu | Écriture du cache | Lu en cache | Écrit |
|--------|---|---|---|---|
| Claude Haiku 5.5, jusqu'à 100 000 jetons | 0,10 | 0,125 | 0,01 | 0,50 |
| Claude Haiku 5.5, au-delà | 0,50 | 0,625 | 0,05 | 2,50 |
| Claude Sonnet 5.6 | 2,00 | 2,50 | 0,10 | 10,00 |
| Claude Opus 5.6 | 4,00 | 5,00 | 0,20 | 20,00 |

: Dollars par million de jetons, d'après la page d'Anthropic. Cache de cinq minutes {#tbl:prix}

## Réglages de LiteLLM utilisés

| Réglage | Effet |
|------------|---------------|
| `model_name` | l'alias vu par les applications |
| `num_retries` | nouveaux essais avant le repli |
| `fallbacks` | modèles de secours, par alias |
| `allowed_fails`, `cooldown_time` | mise au repos |
| `input_cost_per_token` | prix par jeton ; définissez aussi la sortie |
| `max_budget`, `budget_duration` | budget d'une équipe ou d'une clé |
| `rpm_limit`, `tpm_limit` | requêtes et jetons par minute |
| `context_window_fallbacks` | modèle à plus grand contexte |

## Symptômes et premières vérifications

| Symptôme | À vérifier d'abord |
|----------|-------------|
| Facture en hausse, trafic stable | part de cache, puis jetons écrits par requête |
| Coût nul pour un modèle | prix absent, ou flux sans `include_usage` |
| Repli configuré, panne visible | droits de l'équipe sur le modèle de secours |
| Budget dépassé | contrôle après coup, requêtes simultanées |
| Tout est lent pendant une panne | délai trop long, pas de mise au repos |
| Réponse d'une autre équipe | clé de cache sans l'équipe |
| Total différent de la facture | écriture du cache, arrondis, appels abandonnés |

# Sécurité

- **La gateway voit tout** : prompts, réponses et clés. Chiffrez les échanges, limitez l'accès à son administration, et n'enregistrez pas les textes par défaut.
- **Gardez l'empreinte des clés**, jamais les clés. Une fuite de la configuration ne donne alors aucun accès.
- **Le déni de portefeuille.** Un attaquant ne cherche pas toujours à faire tomber le service. Il peut chercher à vous faire *payer*. Les défenses sont celles du chapitre : sortie bornée, quota, budget ferme.
- **Un message d'erreur du fournisseur peut révéler** un nom de compte ou un modèle interne. Remplacez-le par le vôtre quand la panne n'est pas celle du client.
- **Le secours obéit-il aux mêmes règles ?** Un repli vers un autre pays ou un autre contrat peut violer vos engagements sur les données. Ce choix se fait avant la panne.

# Coûts et performance

**Dans quel ordre réduire une facture ?** Du plus sûr au plus risqué :

1. **Compter**, par équipe et par usage. Sans cela, le reste est du hasard.
2. **Réparer le cache** : préfixe stable, données changeantes à la fin.
3. **Raccourcir** le prompt, l'historique et la réponse.
4. **Supprimer des appels** inutiles, ou les différer en lot.
5. **Essayer un modèle moins cher** sur tout le trafic, avec une évaluation.
6. Alors seulement : routage, cascade, modèle local.

Les trois premières étapes ne changent pas le modèle. Sur des agents à plusieurs tours, une étude de 2026 mesure 41 à 80 % d'économie avec le seul cache de prompt [@lumer2026cache].

::: {.incident titre="La facture double sans hausse du trafic (30 min)"}
**Alerte.** La dépense passe de 4,38 $ à 8,83 $ en cinq jours, pour 751 requêtes puis 756. Le journal est dans `examples/09/incident/journal.csv`. Il est fabriqué, avec des prix réels.

1. Quelle équipe explique la hausse ? Méfiez-vous de celle dont le trafic a augmenté.
2. Quel compteur a changé, et lesquels sont stables ?
3. Qu'est-ce qui a changé ce jour-là ? Cherchez dans les colonnes.
4. Donnez deux causes possibles dans le code, et la façon de trancher.
5. Quelle alerte aurait prévenu le premier jour ?
:::

::: reponse
```text
équipe      requêtes         en cache       jetons écrits    coût
support      501 →  498    92% →   0%     149 →   152     1.37 →   5.74 $
ventes       148 →  161     0% →   0%     509 →   500     1.34 →   1.45 $
recherche    102 →   97    50% →  50%    1007 →  1068     1.66 →   1.65 $
```

Le support. Même trafic, mêmes longueurs, mais la part lue en cache tombe de 92 % à **zéro**, avec la version 2.4. Une valeur qui change à chaque appel a sans doute été placée en tête du prompt : une date avec l'heure, un identifiant de session. Autre cause possible : des outils envoyés dans un ordre variable. Comparez l'octet où deux prompts consécutifs diffèrent, comme au chapitre 07. Ventes a grossi, pour 0,11 $ seulement : c'est la fausse piste.

La bonne alerte ne porte pas sur le total, qui varie avec le trafic. Elle porte sur la **part de cache** et sur le **coût par requête**, par équipe et par version.
:::

# Étude de cas

**Cloudflare : de 2,43 $ à 0,77 $ par revue de code** [@skidmore2026inference].

**Contexte.** Cloudflare fait relire son code par un ensemble d'agents. Un article d'avril 2026 annonçait 1,19 $ par revue. Fin août, le coût avait doublé. L'équipe a cherché où partaient les jetons.

**Ce qu'elle a trouvé.** Ses prompts étaient presque identiques d'un dépôt à l'autre, mais le début différait. La *première* requête de chaque session lisait donc peu dans le cache : 14 à 26 %. Une fois le préfixe partagé, ce taux monte à plus de 91 %.

| Poste | Baisse par revue |
|-----------------------|------|
| Changements de code : préfixe commun, appels supprimés | 0,65 $ |
| Changements de modèle et d'effort de raisonnement | 1,06 $ |
| Total annoncé | 1,67 $ |

Les deux premières lignes donnent 1,71 $. L'article n'explique pas cet écart de quatre centimes.

**Ce qui rend ce récit précieux.** L'équipe a surveillé la *qualité* en même temps : 657 constats jugés à l'aveugle, et la part de remarques suivies par les auteurs du code. Elle reconnaît que ses comparaisons avant et après ne sont pas une expérience contrôlée. Et elle montre un revers : à effort moindre, le relecteur de performance a perdu de vrais problèmes.

**Un second récit va dans le même sens.** ProjectDiscovery a fait passer sa part de cache de 7 % à 84 % en déplaçant une mémoire changeante vers la *fin* du prompt. L'entreprise annonce 59 % d'économie [@projectdiscovery2026cache]. Ce chiffre se compare à un prix *théorique* sans aucun cache, pas à l'ancienne facture. Demandez toujours : « par rapport à quoi ? »

::: {.cas titre="À vous"}
1. Quelle mesure Cloudflare a-t-elle suivie, en plus du coût ? Que se serait-il passé sans elle ?
2. Pourquoi le taux de cache *global* pouvait-il sembler bon alors que la première requête allait mal ?
3. Chez vous, quelle est l'unité utile : la requête, la conversation, le dossier traité ?
:::

::: reponse
La qualité des remarques. Sans elle, la baisse de coût aurait aussi pu être une baisse d'utilité. Dans une session longue, les tours suivants relisent bien le début : la moyenne cache la première requête, la plus grosse. L'unité utile est celle que comprend votre métier : ici, une revue terminée.
:::

# Erreurs classiques

| Erreur | Conséquence | À faire |
|---------|---------|---------|
| Suivre le total mensuel | cause introuvable | coût par équipe, usage et version |
| Compter le cache deux fois | coût faux | lire la définition des champs |
| Vérifier, puis payer | dépassement en parallèle | réserver le pire |
| Répondre 429 pour un budget | clients qui insistent | un code sans nouvel essai |
| Se replier sur un 400 | deux erreurs au lieu d'une | seulement les pannes |
| Repli jamais essayé | panne visible le jour venu | exercice régulier |
| Cache sans l'équipe dans la clé | fuite de données | équipe, modèle, réglages |
| « Le local est gratuit » | machine vide et payée | calculer le seuil |
| Mesurer le coût sans la qualité | économie apparente | coût par tâche réussie |

# Synthèse

- Un prix se calcule **à la main** : 1 $ par million, c'est 1 microdollar par jeton.
- Le cache du fournisseur est souvent le **premier** gain, et le premier à se casser.
- Une gateway refuse du **moins cher au plus cher**, avant de dépenser.
- Un budget ferme se **réserve**. Un budget vérifié après coup se dépasse.
- Le repli concerne les **pannes**, pas les requêtes fautives. Il s'essaie avant.
- Le routage se **mesure** : il peut coûter plus et répondre moins bien.
- Local ou distant : un **seuil**, des hypothèses écrites, une qualité égale.

# Glossaire

<!-- glossaire -->

# Références en ligne

Consultées le 24 décembre 2026.

- Anthropic, tarifs : <https://platform.claude.com/docs/en/about-claude/pricing>
- RunPod, tarifs : <https://www.runpod.io/pricing>
- LiteLLM, fiabilité et repli : <https://docs.litellm.ai/docs/proxy/reliability>
- LiteLLM, clés virtuelles : <https://docs.litellm.ai/docs/proxy/virtual_keys>
- LiteLLM, prix personnalisés : <https://docs.litellm.ai/docs/proxy/custom_pricing>
- Cloudflare, réduire la facture d'inférence : <https://blog.cloudflare.com/obsessive-inference-optimization/>
- Selectra, tarif réglementé de l'électricité : <https://selectra.info/energie/electricite/prix/trv>
