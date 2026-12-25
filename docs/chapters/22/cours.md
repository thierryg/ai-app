# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Expert |
| Durée | 9 h encadrées (cours 2 h, démonstration 1 h, pratique 5 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitre 03 (Docker Compose), chapitre 13 (agent) |
| Chapitres liés | 05 (cache du moteur), 21 (évaluer avant), 23 (sécurité), 28 à 30 (exploiter) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les signaux à collecter | Liste priorisée pour un agent |
| Expliquer | Expliquer une trace distribuée | Reconstituer un parcours depuis ses spans |
| Développer | Instrumenter une application de bout en bout | Chaque réponse reliée à sa trace et à son coût |
| Diagnostiquer | Diagnostiquer un incident à partir des signaux | Cause prouvée sans lire le code |
| Concevoir | Concevoir des alertes utiles | Chaque alerte appelle une action |

# Le problème

Jeudi, 11 heures. Trois messages arrivent au support : « L'agent est devenu lent. »

Karim ouvre le tableau de bord. Missions en échec : **0 %**. Il ouvre les journaux : aucune erreur. Il ouvre le code : personne n'y a touché depuis lundi. Il essaie lui-même. C'est lent, en effet.

Par où commencer ?

Un programme ordinaire fait toujours la même chose. Quand il ralentit, on cherche la fonction lente. Un agent, lui, **décide** de ce qu'il fait. Deux demandes semblables peuvent donner trois appels, ou dix. Il attend un modèle, qui tourne ailleurs. Il appelle des outils, écrits par d'autres. Et quand il se trompe, il le fait poliment, avec un code 200.

Nous avons rejoué cette panne avec un vrai modèle. Sa cause tient en une ligne. Vous la trouverez à la fin de ce chapitre, **sans ouvrir le code**.

![Un enregistreur de vol : on ne sait pas d'avance quelle question on lui posera](images/enregistreur.jpg){#fig:enregistreur width=46%}

Un avion n'attend pas l'accident pour s'équiper. Il enregistre toujours, peu de chose, bien choisi, et l'appareil survit au crash. Voilà le programme.

**La question de ce chapitre** : que faut-il enregistrer aujourd'hui pour répondre demain à une question que personne n'a encore posée ?

::: attention
**Versions et mesures.** Exécuté le 24 décembre 2026 : collecteur OpenTelemetry 0.167.0, Prometheus 3.17.0, Tempo 3.1.2, Loki 3.7.11, Grafana 13.4.1, Langfuse 4.105.0. Modèle : Qwen3.5 4B sur la carte du chapitre 05. Les conventions OpenTelemetry pour l'IA générative sont suivies dans leur version 0.1.0, au statut **« Development »** : leurs noms peuvent encore changer. LangSmith, Phoenix, OpenLLMetry, Alloy et Jaeger sont comparés d'après leur documentation.
:::

# Concepts

## Trois signaux, trois questions

![On descend du nombre à la cause : même heure, puis même numéro](diagrams/signaux.dot){#fig:signaux width=100%}

**L'intuition.** Vous avez mal au ventre. Le thermomètre dit que vous avez de la fièvre : c'est une **métrique**. La radio montre où : c'est une **trace**. Votre récit de la soirée dit pourquoi : c'est un **journal**. Aucun des trois ne suffit.

| Signal | Ce que c'est | Force | Faiblesse |
|----|-------|------|------|
| **Métrique** | un nombre, dans le temps | petite, gardée des mois | ne connaît aucune demande en particulier |
| **Trace** | les étapes d'**une** demande | montre où passe le temps | volumineuse |
| **Journal** | une ligne datée | dit tout ce que l'on veut | illisible sans fil conducteur |

Le fil conducteur, c'est le **numéro de trace**. Écrit dans chaque journal, il relie tout.

### Que collecter pour un agent ?

Le livre de Google sur la fiabilité propose quatre signaux d'or : latence, trafic, erreurs, saturation [@ewaschuk2016monitoring]. Un agent en demande quelques-uns de plus. Dans l'ordre où nous les ajouterions :

1. **L'issue de chaque mission** : réussie, ratée, abandonnée. Un code 200 ne le dit pas.
2. **Le coût** de chaque mission, en euros.
3. **L'attente du premier mot**, et la durée totale.
4. **Les tours et les appels d'outils**, avec leurs erreurs.
5. **Les jetons** : entrée, sortie, et part servie par le cache.
6. **Les versions** : modèle, consigne, application.
7. La qualité, sur un échantillon noté : c'est le chapitre 21, branché sur la production.

::: question
Vous n'avez droit qu'à une seule mesure. Laquelle ?
:::

::: reponse
L'issue. Un agent rapide et bon marché qui échoue ne sert à rien. Mais attention à qui la prononce : « résolu », dit par l'agent lui-même, est une **déclaration**, pas une preuve. Le chapitre 21 l'a montré.
:::

## Une trace est un arbre

![Six étapes d'une mission. L'agent est le parent, chaque étape est son enfant](diagrams/arbre.dot){#fig:arbre width=100%}

Un **span** est une étape : un nom, un début, une fin, un parent, des **attributs**. Une **trace** est l'ensemble des spans qui portent le même numéro.

Les spans arrivent dans le désordre, car une étape s'enregistre quand elle **finit**. Le parent finit donc en dernier. Peu importe : le numéro du parent suffit à reconstruire l'arbre (`01_arbre.py`).

```text
invoke_agent exploitation            9.0 s   propre  0.5 s
  chat                               1.2 s   propre  1.2 s
  execute_tool lire_journal          0.1 s   propre  0.1 s
  execute_tool redemarrer            6.3 s   propre  0.2 s
    POST /services/cache/redemarrer  6.1 s   propre  6.1 s
  chat                               0.9 s   propre  0.9 s
```

Regardez la colonne « propre » : la durée du span, moins celle de ses enfants. L'outil `redemarrer` semble coupable, avec 6,3 secondes. Il n'a travaillé que 0,2 seconde. Il **attendait** quelqu'un d'autre.

Voici maintenant une vraie mission, « la base ne répond plus » :

![Une mission réelle dans Grafana : 25 secondes, dont moins de 6 millisecondes dans les outils](images/trace.png){#fig:trace width=100%}

Une seconde de lecture, et la discussion « faut-il accélérer les outils ? » est close.

::: {.minilab titre="Créer un span et ses attributs (30 min)"}
Dossier `examples/22/mini-labs/1-span`. Écrivez le gestionnaire de contexte `span`. Il connaît son parent et note les erreurs sans les avaler.
:::

::: reponse
Le piège est dans la sortie en erreur. Sans `finally`, le span reste ouvert, et devient le parent de toutes les demandes suivantes : une trace qui ne finit jamais. Et l'on note `ValueError`, pas son message : « utilisateur jean@exemple.fr inconnu » finirait dans la télémétrie.
:::

## Le fil entre deux programmes

L'agent appelle un outil, sur une autre machine. Comment l'outil sait-il à quelle trace appartient son travail ? On le lui **dit**, dans un en-tête HTTP [@w3c2021trace] :

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             │  │                                │                └ gardée, peut-être
             │  │                                └ span qui appelle : 16 chiffres
             │  └ trace : 32 chiffres
             └ version du format
```

![Deux programmes, quatre spans, une seule histoire](diagrams/contexte.puml){#fig:contexte width=78%}

Trois règles, tirées de la norme :

- reçu et valide : on garde la trace, et l'on change le numéro du span ;
- absent ou faux : on **ignore**, et l'on ouvre une nouvelle trace. On ne refuse jamais une demande pour cela ;
- les lettres sont minuscules, et un numéro fait seulement de zéros est interdit.

**La panne la plus courante ne fait aucun bruit.** Un service, au milieu, oublie de transmettre l'en-tête. Essayez avec `04_traceparent.py` :

```text
agent      trace 4bf92f35…   suite de 00f0…
outils     trace 6030c2d2…   nouvelle trace
```

Deux demi-histoires, sans lien. Aucune erreur. On s'en aperçoit le jour de l'incident. Vérifiez donc que l'en-tête **traverse** vos gateways, vos files de messages et vos tâches de fond.

## Des noms communs : OpenTelemetry

Chaque outil a longtemps eu ses propres noms : `tokens_in`, `prompt_tokens`, `inputTokens`. Changer d'outil voulait dire tout réécrire.

**OpenTelemetry** fixe trois choses : des noms, des bibliothèques, et un protocole d'envoi, **OTLP**. Pour l'IA générative, les noms commencent par `gen_ai` [@otel2026genai] :

| Attribut | Exemple | Sert à |
|--------------|--------|--------|
| `gen_ai.operation.name` | `chat` | savoir de quelle étape il s'agit |
| `gen_ai.request.model` | `4b-q4_k_m` | comparer deux modèles |
| `gen_ai.usage.input_tokens` | `2873` | le coût |
| `gen_ai.usage.cache_read.input_tokens` | `2790` | le vrai coût, et la panne d'aujourd'hui |
| `gen_ai.response.time_to_first_chunk` | `0.46` | ce que ressent la personne |
| `gen_ai.conversation.id` | `c-12` | retrouver toute la conversation |
| `error.type` | `timeout` | compter les échecs par sorte |

### « Development » : que faut-il en penser ?

Ces conventions ont quitté le dépôt principal d'OpenTelemetry. Leur première version autonome, 0.1.0, date du 21 novembre 2026. Tout y porte encore le statut **Development** : un nom peut changer sans préavis. Ce n'est pas théorique. D'une version à l'autre :

| Avant | Maintenant |
|---------|---------|
| `gen_ai.client.token.usage` | `….inference.usage.input_tokens`, et `output_tokens` |
| `gen_ai.client.operation.duration` | `gen_ai.client.inference.duration` |
| `…cache_creation.input_tokens` | `…cache_write.input_tokens` |

Que se passe-t-il le jour où une bibliothèque adopte le nouveau nom ? L'application marche. Le graphique est **vide**. L'alerte, elle, ne sonnera plus jamais, puisqu'elle ne voit plus rien. Trois précautions :

1. **Notez la version suivie**, à côté du code, et figez celle des bibliothèques.
2. **Écrivez chaque nom à un seul endroit.** Pour une transition, traduisez dans le collecteur : les applications ne changent pas.
3. **Alertez sur le silence.** « Aucune mission depuis quinze minutes, en journée » attrape un nom changé, un collecteur mort et une application arrêtée.

Vos propres attributs portent votre propre préfixe : chez nous, `cursus.cout`. N'inventez pas de nom en `gen_ai` : il sera peut-être pris demain, avec un autre sens.

## Mesurer un appel de modèle

### Le premier mot

Une réponse s'affiche au fil de l'eau (chapitre 06). La personne ne ressent pas la durée totale. Elle ressent **l'attente avant le premier mot**. Ces deux temps ont deux causes différentes :

- l'attente : file d'attente, plus lecture de la consigne par le modèle ;
- l'écriture : un nombre de jetons, multiplié par une vitesse.

Le texte est lent à s'écrire ? Demandez une réponse plus courte. Il tarde à commencer ? Raccourcissez la consigne, ou regardez le cache.

::: {.minilab titre="Mesurer TTFT et jetons en continu (30 min)"}
Dossier `examples/22/mini-labs/2-premier-mot`. TTFT veut dire *time to first token* : c'est notre « premier mot ». Mesurez un flux sans le retarder d'une milliseconde.
:::

::: reponse
Trois pièges. Le premier morceau annonce le rôle, sans texte : il ne compte pas. Les jetons arrivent dans un dernier morceau **sans** choix. Et si la personne part au milieu, les jetons sont **inconnus** : écrire zéro ferait croire à une réponse gratuite.

Notre atelier, lui, mesure `time_to_first_chunk`, le nom de la convention : le premier morceau, quel qu'il soit. Un agent qui appelle un outil n'écrit aucun mot. Dites toujours laquelle des deux mesures vous affichez.
:::

### Moyenne, médiane, centiles

Cent personnes. Quatre-vingt-dix attendent 0,4 s. Dix attendent 6 s (`02_centiles.py`) :

```text
moyenne        0.96 s    personne n'a attendu ce temps-là
50% attendent moins de  0.40 s exactement, 0.50 s d'après les cases
95% attendent moins de  6.00 s exactement, 7.68 s d'après les cases
```

La moyenne décrit une personne qui n'existe pas. Montrez la **médiane**, qui dit l'habitude, et le **95e centile**, qui dit les plaintes.

Pourquoi « d'après les cases » ? Garder chaque durée coûterait trop cher. On range donc les mesures dans un **histogramme** : combien sous 0,64 s, combien sous 1,28 s… Le centile est ensuite **estimé**. Ici, l'erreur est de 28 %. C'est normal, et il faut le savoir : un centile qui passe de 5,1 à 7,7 s a parfois changé d'une seule case.

### Le coût

Trois tarifs, et deux erreurs classiques (`03_double_compte.py`) :

```text
tous les spans       18000 jetons d'entrée   0.00816 €
les appels seuls      9000 jetons d'entrée   0.00408 €
en oubliant le cache                          0.00840 €
```

- Le span de l'agent contient **déjà** la somme de ses appels. Tout additionner double la facture.
- Les jetons du cache sont **compris** dans l'entrée. On les retire du plein tarif, puis on les ajoute au leur.

```{include="examples/22/solution/python3/agent.py" lignes="213-215"}
```

Votre chiffre reste une **estimation**. La facture du fournisseur fait foi. Comparez les deux une fois par mois : un écart qui grandit révèle un appel que vous ne mesurez pas.

## Le piège des étiquettes

Une métrique porte des **étiquettes** : modèle, outil, type d'erreur. Chaque combinaison crée une **série**, gardée en mémoire. Ajoutons-en une de trop (`05_cardinalite.py`) :

```text
une métrique sans étiquette              17
× 3   valeurs de « modèle »              51
× 12  valeurs de « outil »              612
× 6   valeurs de « erreur »           3 672
× 5000 conversations par jour    18 360 000
```

Dix-huit millions de séries **par jour**. Le magasin de métriques tombe, et vous voilà aveugle au pire moment.

La règle : **une étiquette a peu de valeurs, et vous les connaissez toutes.** Le numéro de conversation va dans la trace et dans le journal. Un piège propre aux agents : le modèle **invente** parfois un nom d'outil. S'il devient une étiquette, le modèle écrit dans votre base. Le nôtre devient `inconnu`.

## Garder tout, ou choisir ?

Cent mille traces par jour, presque toutes identiques. On en garde une partie : c'est l'**échantillonnage**. Quand décider ? (`06_echantillon.py`, dix mille missions, 1 % en erreur)

```text
décision au début :  486 traces gardées,   6 erreurs sur 112
décision à la fin :  659 traces gardées, 112 erreurs sur 112
Attention : 17% d'erreurs parmi les traces gardées, 1% en vérité.
```

**Au début**, on ne sait encore rien : on jette 106 erreurs sur 112. **À la fin**, on sait. On garde tous les échecs, toutes les lenteurs, et une petite part du reste. Le prix : il faut attendre la fin de la trace en mémoire.

Deux conséquences que l'on oublie :

- **Ne calculez jamais un taux sur des traces triées.** Ici, 17 % au lieu de 1 %. Les taux viennent des métriques, qui comptent tout.
- **Tous les services doivent décider pareil.** S'ils tirent au sort chacun de leur côté, 5 % puis 5 % donnent 0,25 % de traces complètes. Le remède : la décision se calcule à partir du **numéro de trace**.

## Que faire du contenu ?

Pour comprendre une mauvaise réponse, il faut lire la question. Mais la question contient un nom, un salaire, une maladie. Et vos traces sont lues par toute l'équipe, et gardées des semaines.

**Par défaut, la convention n'enregistre aucun contenu.** Elle prévoit trois niveaux :

| Niveau | Ce qui est gardé | Quand |
|-----|--------|--------|
| **Rien** | durées, jetons, noms | par défaut |
| **Dans la trace** | questions, réponses, arguments d'outils | mise au point, données fictives |
| **À part** | la trace garde une **référence** ; le contenu va dans un stockage protégé | production, conseillé par la convention |

Le troisième sépare deux droits différents : voir qu'une demande a été lente, et lire ce qu'elle disait. Il permet aussi deux durées de conservation, et un effacement sur demande.

::: {.minilab titre="Masquer les données personnelles des traces (30 min)"}
Dossier `examples/22/mini-labs/3-masquer`. Retirez courriels, téléphones, cartes et secrets, sans détruire ce qui sert à l'enquête.
:::

::: reponse
Deux tests s'opposent : ce qui doit disparaître, et ce qui doit **rester**. Un masque trop large efface les numéros de commande et les dates : la trace ne sert plus. Et un mot de passe n'a pas de forme : « azerty » ne se reconnaît qu'à sa clé, `mot_de_passe`.

Un masque ne voit ni un nom propre, ni une adresse, ni « ma voisine du troisième ». C'est un filet, pas une garantie. La vraie protection : ne pas enregistrer.
:::

# Architecture

| Pièce | Rôle | Dans le dossier |
|-----|-------|-----------|
| Agent instrumenté | mesure, et envoie après la réponse | `solution/<langage>/` |
| Collecteur | reçoit, masque, trie, range | `workflows/plateforme/collecteur.yaml` |
| Tempo, Prometheus, Loki | traces, métriques, journaux | `workflows/plateforme/` |
| Grafana | un écran, trois sources, des liens entre elles | `grafana/` |
| Alertes | trois règles, et leurs tests | `regles.yaml`, `regles_test.yaml` |
| Langfuse, en option | les mêmes traces, lues comme des conversations | `workflows/langfuse/` |

**La règle d'or : la télémétrie ne gêne jamais.** Si le collecteur tombe, la personne doit avoir sa réponse, au même moment. Notre agent respecte quatre promesses, et chacune a son test :

1. il envoie **après** avoir répondu ;
2. il attend deux secondes au plus ;
3. il garde ce qui n'est pas parti, dans la limite de 512 spans ;
4. au-delà, il jette les plus anciens, et **compte** ce qu'il jette.

```{include="examples/22/solution/python3/agent.py" lignes="128-136"}
```

# Workflow complet

![De l'agent à l'alerte](diagrams/plateforme.dot){#fig:plateforme width=100%}

| Nœud | Il fait | Si cela tourne mal |
|------|---------|---------|
| 1. Agent | trois sortes de spans, six mesures, un journal | il garde, puis jette ; il répond toujours |
| 2. Limiter | refuse les envois si la mémoire manque | sans lui, le collecteur tombe et perd tout |
| 3. Masquer | seconde barrière : courriels, téléphones, clés | une application a oublié de le faire |
| 4. Trier | attend 10 s, garde les échecs et les lenteurs | une trace plus longue est jugée trop tôt |
| 5. Tempo | range les traces par numéro | plus de détail, mais les alertes marchent |
| 6. Prometheus | range les métriques, évalue les règles | **plus d'alerte** : surveillez-le de l'extérieur |
| 7. Loki | range les journaux | il refuse d'écrire si le disque est presque plein |
| 8. Grafana | passe d'un signal à l'autre d'un clic | les mesures continuent d'arriver |
| 9. Alerte | un symptôme, une action | un nom de métrique a changé : silence |

Le nœud 7 nous est arrivé pendant la rédaction. Notre disque était plein à 93 % ; Loki freine à 90 %. Un magasin d'observabilité est un programme comme un autre : il tombe, lui aussi.

Pourquoi un collecteur, au lieu d'envoyer directement ? L'application ne connaît qu'une adresse. On ajoute un magasin, on change un masque, on trie autrement **sans la redéployer**. C'est ce que fait notre branchement de Langfuse, en dix lignes :

```{include="examples/22/workflows/plateforme/langfuse.yaml" lignes="2-11"}
```

## Le tableau de bord

![Cent trente missions simulées. Le changement a lieu vers 20 h 45, heure affichée](images/tableau.png){#fig:tableau width=100%}

Il se lit de haut en bas, comme une astreinte pense :

1. **Les gens souffrent-ils ?** Échecs, premier mot, coût d'une mission.
2. **Où ?** L'attente, la part du cache, la durée, les outils.
3. **Montrez-moi.** Les dernières missions : un clic, et la trace s'ouvre.

Un tableau de quarante courbes ne répond à aucune question. Si une courbe n'a jamais servi à décider, retirez-la. Le nôtre est écrit par un programme, `tableau.py` : il se relit et se versionne, comme le reste.

## Des alertes qui appellent une action

Il est trois heures du matin. Le téléphone sonne : « Processeur à 80 %. » Que faites-vous ? Rien. La nuit suivante, vous ne vous réveillez plus.

Le livre de Google est net : « Every page should be actionable », chaque réveil doit appeler une action [@ewaschuk2016monitoring]. Et il conseille de guetter les **symptômes**, ce que vivent les gens, plutôt que les causes possibles, qui sont innombrables.

```{include="examples/22/workflows/plateforme/regles.yaml" lignes="5-14"}
```

Cinq choses font une bonne alerte :

- un **symptôme** : des missions échouent ;
- un **volume minimum** : la nuit, une mission ratée sur deux fait 50 %, et ne réveille personne ;
- une **durée**, `for: 5m` : un hoquet ne sonne pas ;
- une **gravité** : réveiller, ou attendre la journée ;
- une **action**, écrite dans l'alerte. Si vous ne savez pas l'écrire, supprimez l'alerte.

**Une alerte se teste**, sans attendre la panne. On décrit des mesures inventées, et l'instant où elle doit sonner. Le premier essai ci-dessous vérifie qu'elle **ne sonne pas** trop tôt :

```{include="examples/22/workflows/plateforme/regles_test.yaml" lignes="7-14"}
```

```text
$ docker compose exec prometheus promtool test rules /etc/prometheus/regles_test.yaml
  SUCCESS
```

# Technologies

<!-- acteurs observabilite-llm : Observer les modèles et les agents -->

<!-- acteurs metriques : Magasins de métriques -->

<!-- acteurs journaux : Journaux -->

<!-- acteurs visualisation : Écrans -->

<!-- acteurs collecte : Collecte -->

<!-- acteurs traces : Traces -->

| Besoin | Choisissez | Parce que |
|-------|------|--------|
| Une plateforme existe déjà | OpenTelemetry vers elle | l'équipe connaît déjà ses écrans |
| Lire des conversations, noter, comparer des consignes | Langfuse, LangSmith, Phoenix | ils parlent « modèle », pas « serveur » |
| Alerter | Prometheus et Alertmanager, ou l'équivalent du nuage | c'est leur métier |
| Instrumenter sans écrire de spans | OpenLLMetry, ou les bibliothèques officielles | elles se placent dans les clients existants |

Les deux familles ne s'opposent pas. L'une dit que le service va mal, l'autre montre une conversation ratée.

## Langfuse, sans changer l'agent

Langfuse reçoit l'OTLP [@langfuse2026otel]. Nous l'avons branché sur notre collecteur. Aucune ligne de l'agent n'a bougé :

![La même mission dans Langfuse : il reconnaît l'agent, les appels et les outils](images/langfuse.png){#fig:langfuse width=100%}

Voilà ce qu'achètent des noms communs. Deux limites constatées, version 4.105.0 : le coût reste vide tant qu'on ne déclare pas le prix du modèle, et nos messages, envoyés en objets structurés, s'affichent mal. Un standard jeune, c'est aussi cela.

# Référence technique

## Réglages de l'agent

| Variable | Rôle | Défaut |
|-----------------|---------|--|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | adresse du collecteur ; vide : aucune télémétrie | vide |
| `OTEL_SERVICE_NAME` | nom du programme | `agent` |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` | `SPAN_ONLY` enregistre le contenu, masqué | rien |
| `PRIX` | entrée, cache, sortie, en euros par million | `0,0,0` |
| `ECHANTILLON`, `LENT_S` | part gardée, seuil de lenteur | `1`, `30` |
| `FILE_MAX` | spans gardés si le collecteur est absent | `512` |

## Métriques émises

| Nom, et nom dans Prometheus | Étiquettes |
|------------|------|
| `gen_ai.invoke_agent.duration` : `gen_ai_invoke_agent_duration_seconds_*` | agent, erreur |
| `gen_ai.client.inference.duration` : `…_inference_duration_seconds_*` | modèle, fournisseur, erreur |
| `gen_ai.client.inference.time_to_first_chunk` : `…_time_to_first_chunk_seconds_*` | modèle, fournisseur |
| `gen_ai.client.inference.usage.*_tokens` : `…_tokens_total` | modèle, fournisseur |
| `gen_ai.execute_tool.duration` : `gen_ai_execute_tool_duration_seconds_*` | outil, erreur |
| `cursus.cout` : `cursus_cout_EUR_total` | agent, modèle |

Prometheus remplace les points par `_`, ajoute l'unité, puis `_total` pour un compteur.

## Requêtes à garder sous la main

| Question | PromQL |
|------|------------|
| Part d'échecs | `sum(rate(X_count{error_type!=""}[10m])) / sum(rate(X_count[10m]))` |
| 95e centile | `histogram_quantile(0.95, sum by (le) (rate(X_bucket[10m])))` |
| Part du cache | `sum(rate(…cache_read…_total[5m])) / sum(rate(…input_tokens_total[5m]))` |
| Dépense par heure | `3600 * sum(rate(cursus_cout_EUR_total[5m]))` |

| Question | TraceQL |
|------|------------|
| Missions en erreur | `{ name =~ "invoke_agent.*" && status = error }` |
| Un outil lent | `{ span.gen_ai.tool.name = "redemarrer" && duration > 5s }` |
| Une conversation | `{ span.gen_ai.conversation.id = "c-12" }` |

## OTLP en JSON, les trois surprises

- Les entiers de 64 bits voyagent **en texte** : `{"intValue": "2873"}`. Les dates aussi, en nanosecondes.
- Les numéros de trace et de span s'écrivent en hexadécimal, pas en base64.
- `service.instance.id` distingue deux copies du même programme. Sans lui, leurs compteurs se mélangent, et la courbe fait des bonds. Nous l'avions oublié ; un test le garde maintenant.

# Sécurité

- **La télémétrie est une copie de vos données**, hors des droits de l'application. Mêmes règles : accès, chiffrement, durée, effacement.
- **Les secrets s'y glissent** : en-têtes, adresses complètes, arguments d'outils. Masquez dans l'application **et** dans le collecteur.
- **Une trace peut contenir une attaque.** Un texte piégé, gardé dans une trace, puis lu par un modèle qui « résume les incidents », devient un ordre. Le chapitre 23 y revient.
- **Un `traceparent` venu d'Internet** n'est pas de confiance. À l'entrée publique, ouvrez votre propre trace.
- **Un service hébergé** reçoit vos données : contrat, pays, durée. C'est la question à poser avant d'installer la bibliothèque.
- L'écran de l'atelier n'a pas de mot de passe. Il n'écoute que sur votre machine. Ne l'exposez jamais ainsi.

# Coûts et performance

- **Pour la personne : rien.** L'envoi a lieu après la réponse.
- **Le stockage.** Vingt-quatre missions réelles ont produit 565 Ko de JSON, soit environ **24 Ko par mission**, sans contenu ni compression. À cent mille missions par jour : 2,4 Go par jour. D'où le tri.
- **La plateforme** occupe environ 500 Mo de mémoire au repos, Langfuse 1,3 Go de plus.
- **Le contenu** pèse bien plus que les durées : chaque appel recopie toute la conversation. Une raison de plus de le ranger à part.
- Gardez les métriques longtemps, elles sont petites. Quinze à trente jours suffisent souvent aux traces.

# Étude de cas

::: {.cas titre="Anthropic, août et septembre 2025 : trois défauts, une seule plainte"}
En août 2025, des utilisateurs disent que Claude répond moins bien. Le 17 septembre, Anthropic publie son enquête [@anthropic2025postmortem].

**Trois défauts se chevauchaient.** Des demandes envoyées par erreur vers des serveurs prévus pour de très longs textes : 0,8 % des demandes à Sonnet 4 le 5 août, puis jusqu'à 16 % à la pire heure du 31 août, après un changement de répartition de charge. Une mauvaise configuration, qui faisait parfois surgir des mots sans rapport. Et une erreur de compilation, qui écartait parfois le meilleur mot.

**Pourquoi était-ce si long à voir ?** L'équipe le dit elle-même :

- ses évaluations ne montraient pas ce que décrivaient les gens, en partie parce que le modèle se rattrape bien d'une erreur isolée ;
- elle s'appuyait trop sur des évaluations bruitées ;
- les règles de confidentialité limitaient l'accès aux conversations, donc aux exemples à étudier ;
- chaque défaut produisait des symptômes différents, sur des plateformes différentes. Ensemble, ils semblaient se contredire.

**Ce qu'elle a changé** : des évaluations plus sensibles, jouées en continu **sur la vraie production**, et des outils pour enquêter plus vite sans sacrifier la vie privée.
:::

Trois leçons pour nous.

- **Une moyenne cachait tout.** Une fois égarée, une demande l'était souvent encore ensuite : l'aiguillage gardait ses habitudes. Certaines personnes voyaient donc toujours la panne, d'autres jamais. Découpez vos mesures par serveur, par version, par région.
- **Un problème peut en cacher deux autres.** Si votre cause n'explique pas **tous** les symptômes, continuez.
- **La vie privée et l'enquête se préparent ensemble**, avant l'incident : un contenu à part, un accès accordé par la personne, une durée courte.

# Erreurs classiques

| Erreur | Ce que l'on voit | Correction |
|-------|--------|--------|
| Envoyer la trace avant de répondre | collecteur lent, utilisateurs lents | envoyer après, avec une limite de temps |
| Additionner tous les spans | facture estimée au double | compter les appels `chat` seuls |
| Afficher la moyenne | « tout va bien », et des plaintes | médiane et 95e centile |
| Numéro de conversation en étiquette | le magasin de métriques tombe | l'écrire dans la trace |
| Calculer un taux d'erreur sur des traces triées | 17 % au lieu de 1 % | le lire dans les métriques |
| Écrire 0 quand on ne sait pas | des réponses « gratuites » | laisser la valeur absente |
| `traceparent` non transmis | des moitiés d'histoires | tester la traversée de chaque service |
| Alerter sur une cause | des réveils pour rien | alerter sur un symptôme, avec une action |
| Garder le contenu partout | une fuite de données bien rangée | rien par défaut, ou à part |

## L'incident : lent, et sans une seule erreur

Revenons à jeudi, 11 heures. Vous avez les signaux de vingt-quatre missions, dans `examples/22/incident`. Cherchez trente minutes avant de lire la suite.

::: {.incident titre="Le premier mot se fait attendre"}
Trois plaintes, 0 % d'échec, aucune livraison de l'agent depuis lundi. Quelle est la cause ? Prouvez-la, sans lire le code.
:::

![L'enquête : on élimine, on ne devine pas](diagrams/enquete.dot){#fig:enquete width=82%}

**1. Quand ?** Après la mission 12. L'attente du premier mot passe d'un coup de 0,46 à 2,63 secondes.

**2. Où ?** Comparons les médianes, avant et après :

| Mesure | Avant | Après | |
|--------|--|--|---|
| durée d'une mission | 31,7 s | 44,1 s | × 1,4 |
| temps dans les outils | 0,01 s | 0,01 s | innocents |
| appels au modèle | 6 | 7 | à surveiller |
| **attente du premier mot** | **0,46 s** | **2,63 s** | **× 5,7** |
| écriture, par jeton | 70 ms | 59 ms | innocente |
| jetons d'entrée, par appel | 2 819 | 2 876 | presque égaux |
| **part servie par le cache** | **97 %** | **30 %** | **effondrée** |

Un appel de plus en médiane : est-ce la cause ? Non. Les missions « boutique » font dix appels avant **et** après, et leur attente quintuple aussi.

**3. Quoi d'autre ?** Le modèle reçoit autant de texte, mais il en **relit** 70 % au lieu de 3 %. Souvenez-vous du chapitre 05 : le cache ne sert que le début **identique** de deux consignes. Il s'arrête au premier caractère différent.

Quelque chose, au début de la consigne, change donc à chaque appel. Dans les 30 % restants, on trouve la liste des outils, placée avant la consigne. La coupure est juste après.

**4. La cause**, trouvée ensuite dans la **gateway**, pas dans l'agent. Quelqu'un avait voulu rendre service :

```{include="examples/22/workflows/plateforme/trafic.py" lignes="38-39"}
```

« Nous sommes le 24/12/2026, 22:17:03.412. » Une date à la microseconde, tout en haut. Le modèle répond juste. Aucun test ne casse. Et chaque mission coûte **3,9 fois plus cher** : 0,014 € au lieu de 0,004 €, aux tarifs de l'exercice.

**La correction** : ce qui change va à la **fin** du dernier message. Si le jour suffit, n'écrivez que le jour.

**Pour que cela ne revienne pas** :

- la part du cache est sur le tableau de bord, et dans l'alerte `PremierMotLent` comme première piste ;
- la gateway note sa **version** dans chaque trace. Avec cet attribut, l'enquête aurait duré une minute.

::: arret
Fermez le cours. Un collègue dit : « L'agent est lent. » Écrivez vos quatre premières questions, et le signal qui répond à chacune.
:::

# Synthèse

::: retenir
- Métrique : est-ce que cela va mal ? Trace : où ? Journal : pourquoi ?
- Le numéro de trace relie tout. Un seul service qui l'oublie coupe l'histoire en deux.
- La télémétrie ne gêne jamais : après la réponse, avec des limites.
- Peu d'étiquettes, aucun contenu par défaut, les échecs toujours gardés.
- Les noms `gen_ai` sont utiles, et encore mouvants : notez la version, alertez sur le silence.
- Une alerte sans action se supprime.
- Zéro erreur ne veut pas dire que tout va bien.
:::

**Dans le fil rouge**, l'incrément 22 observe l'API sans toucher au domaine ni aux adaptateurs : un seul fichier, placé aux deux portes du programme. Chaque réponse porte son `X-Trace-Id`.

**Au chapitre suivant.** Nous voyons maintenant ce que fait l'agent. Et si quelqu'un cherchait à lui faire faire **autre chose** ? C'est le sujet du chapitre 23.

# Glossaire

<!-- glossaire -->

# Références en ligne

Les adresses ont été consultées le 24 décembre 2026.
