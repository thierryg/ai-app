# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 11 h encadrées (cours 2 h, démonstration 2 h, pratique 6 h, évaluation 1 h) et 3 h personnelles |
| Prérequis | Chapitre 13 (agent codé sans framework) |
| Chapitres liés | 13 (architectures), 15 (mémoire), 17 (plusieurs agents), 20 (reprise durable), 22 (traces) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les abstractions de trois frameworks | Correspondance établie avec le code du chapitre 13 |
| Expliquer | Expliquer ce qu'un framework cache | Requêtes réellement envoyées, relevées et commentées |
| Développer | Développer le même agent dans trois frameworks | Les trois passent les mêmes tests |
| Diagnostiquer | Diagnostiquer un comportement propre à un framework | Cause trouvée dans le code ou les traces |
| Concevoir | Choisir un framework, ou aucun | Grille pondérée et argumentée |

# Le problème

Vous avez un agent qui fonctionne. Vous l'avez écrit avec un framework populaire, en une après-midi. Un collègue met les paquets à jour : la version passe de 1.8.1 à 1.9.0. Un petit chiffre au milieu, rien de grave.

Le lendemain, l'agent répond encore, vite, et sans une erreur dans les journaux. Voici sa réponse :

```text
Thought: je continue
Action: lire_etat
Action Input: {"service": "cache"}
```

Ce n'est pas une réponse. C'est une **intention**, rendue comme si le travail était fini. Aucun outil n'a tourné. Le service est toujours en panne. Personne n'a touché au programme, ni au modèle.

Ce cas est réel, vous le rejouerez dans l'incident du chapitre. Sa cause est invisible dans votre code, puisqu'elle est dans celui du framework.

**La question de ce chapitre** : que gagne-t-on à confier sa boucle à quelqu'un d'autre, que perd-on de vue, et comment choisir en connaissance de cause ?

::: attention
**Conditions des mesures.** LangGraph 1.3.6, Pydantic AI 2.84.0 et CrewAI 1.15.54, versions du 24 décembre 2026, chacune dans son propre environnement Python. Le monde simulé et les dix missions sont ceux du chapitre 13. Modèle : Qwen3.5 4B (4 bits), sur une carte de 4 Go, température 0. Ces frameworks publient plusieurs fois par mois : ce chapitre vous apprend surtout à **refaire** ces observations.
:::

# Concepts

## Trois façons de penser un agent

### Bibliothèque ou framework ?

**L'intuition.** Une bibliothèque est une caisse à outils : vous prenez le marteau quand vous voulez. Un **framework** est une cuisine de restaurant déjà installée. Les postes sont fixés, le chef de rang appelle, et vous préparez votre plat quand vient votre tour.

La différence technique tient en une question : **qui tient la boucle ?** Au chapitre 13, c'était vous. Ici, c'est lui. Il appelle vos fonctions quand il le décide.

Rien de magique là-dedans. Chaque pièce que vous avez écrite existe sous un autre nom :

| Chapitre 13 | LangGraph | Pydantic AI | CrewAI |
|------|--------|--------|--------|
| la boucle `while` | arêtes du graphe | `run_sync` | `kickoff` |
| `messages` | champ de l'état | tenu par l'agent | tenu par la tâche |
| un outil | nœud, ou outil lié | fonction décorée | `BaseTool` |
| `terminer` | outil, puis arête vers la fin | type de sortie | `result_as_answer` |
| `verifier` | dans un nœud | `output_validator` | `guardrail` |
| `Arret` | exception, ou champ de l'état | `UsageLimitExceeded` | `HookAborted` |
| budget de tours | `recursion_limit` | `request_limit` | `max_iter` |

: Les mêmes pièces, quatre vocabulaires {#tbl:pieces}

Gardez ce tableau sous les yeux. Devant un nouveau framework, votre premier travail est d'y ajouter une colonne.

### LangGraph : un graphe d'états

**L'intuition.** Un plan de métro. Des stations, des lignes, et parfois un aiguillage. Un voyageur porte un sac : c'est l'**état**. À chaque station, on ajoute ou on change quelque chose dans le sac.

Un **nœud** est une fonction : elle reçoit l'état, elle rend ce qu'elle change. Une **arête** dit où aller ensuite. Une **arête conditionnelle** pose la question à une fonction.

```{include="examples/14/exemples-cours/01_graphe_minimal.py" lignes="12-32"}
```

```text
{'redemarrer': {'essais': 1}}
{'relire': {'marche': False}}
{'redemarrer': {'essais': 2}}
{'relire': {'marche': True}}
```

Lisez cette sortie : elle **est** le journal que vous écriviez à la main. Chaque ligne nomme le nœud, puis ce qu'il a changé.

::: {.minilab titre="Dessiner puis coder un graphe à trois nœuds (30 min)"}
**Dossier** : `examples/14/mini-labs/1-graphe`. Dessinez d'abord sur papier : diagnostiquer, réparer, vérifier, et deux aiguillages.

**Observez** : un service peut avoir deux causes de panne. Où passe la flèche du retour ?
:::

::: reponse
De « vérifier » vers « diagnostiquer », pas vers « réparer ». La seconde cause n'est pas la première : il faut relire le journal. Et sans le compteur d'essais, ce cycle ne finirait jamais.
:::

### Le réducteur, ou l'oubli silencieux

Que se passe-t-il quand un nœud rend `{"messages": [nouveau]}` ? Par défaut, la nouvelle valeur **remplace** l'ancienne. Le même graphe, avec et sans **réducteur** :

```text
SansReducteur ['redémarré, après avoir vu 1 message(s)']
AvecReducteur ['Répare le cache.', 'état : en panne', 'redémarré, après avoir vu 2 message(s)']
```

La différence dans le code : `messages: list` contre `messages: Annotated[list, add]`. Un seul mot, et l'agent perd la mémoire de sa mission. Aucune erreur n'est levée. Quand un agent LangGraph « oublie » la demande, regardez là en premier.

### Pydantic AI : un agent typé

**L'intuition.** Un guichet administratif. Le formulaire a des cases, et le guichetier refuse un dossier incomplet. Il vous dit quelle case corriger, et vous le représentez.

Ici, la sortie de l'agent est une **classe Python**. Le modèle doit la remplir. S'il se trompe, le framework lui renvoie la liste des erreurs.

```{include="examples/14/exemples-cours/04_sortie_typee.py" lignes="12-15"}
```

Voici ce que le modèle a reçu, après avoir répondu `issue="à peu près"` et `minutes=90` :

```text
{"error":[{"type":"literal_error","loc":["issue"],
           "msg":"Input should be 'resolu' or 'impossible'","input":"à peu près"},
          {"type":"less_than_equal","loc":["minutes"],
           "msg":"Input should be less than or equal to 60","input":90}]}
```

![Une sortie refusée, puis acceptée](diagrams/refus.puml){#fig:refus width=62%}

La forme est garantie. **La vérité ne l'est pas.** « resolu » est une valeur permise, même si le service est en panne. Pour cela, il faut votre validateur, celui qui relit le journal :

```{include="examples/14/solution/pydantic_ai/agent.py" lignes="51-56"}
```

L'autre idée forte est la **dépendance injectée**. L'agent ne fabrique pas sa connexion à la base : on la lui donne au lancement. Un test lui en donne une fausse. Un utilisateur sans droit en reçoit une bridée.

::: {.minilab titre="Injecter une dépendance et tester sans modèle (30 min)"}
**Dossier** : `examples/14/mini-labs/2-dependance`. Un modèle qui récite, un monde en mémoire, aucun réseau.

**Observez** : le test pose `ALLOW_MODEL_REQUESTS = False`. À quoi sert cette ligne ?
:::

::: reponse
Si un test oublie de remplacer le modèle, l'appel échoue au lieu de partir vers un service payant. C'est un disjoncteur : posez-le dans tous vos projets.
:::

### CrewAI : une équipe de rôles

**L'intuition.** Une petite entreprise. L'enquêteur cherche, le rédacteur écrit. Chacun a une fiche de poste : un rôle, un but, une histoire. On leur donne des tâches, dans l'ordre.

Que se disent-ils vraiment ? L'exemple `05` le montre. Voici la **deuxième** requête, celle du rédacteur, telle qu'elle part :

```text
[system] You are Rédacteur. Vous écrivez court.
Your personal goal is: Écrire la consigne
[user] Current Task: Écris la consigne de réparation.

This is the expected criteria for your final answer: Deux gestes
you MUST return the actual complete content as the final answer, not a summary.

This is the context you're working with:
Le disque du cache est plein.
```

![Une équipe : la réponse du premier est copiée dans la requête du second](diagrams/equipe.dot){#fig:equipe width=100%}

Regardez bien : **les agents ne se parlent pas**. Le texte du premier est collé dans la requête du second. Le mot « équipe » décrit la façon d'écrire, pas ce qui circule. Remarquez aussi l'anglais, que vous n'avez jamais tapé.

## Ce que le framework fait à votre place

### La seule vérité est la requête

Un modèle ne connaît ni graphe, ni équipe, ni type. Il reçoit un texte et des réglages, par HTTP. Tout ce qu'un framework fait finit là. Pour savoir ce qu'il cache, **lisez ce qu'il envoie**.

![Entre votre code et le modèle, une couche écrit à votre place](diagrams/couches.dot){#fig:couches width=88%}

Prenons le plus petit agent possible : une consigne de 28 caractères, un outil, une question. Cinq frameworks, première requête :

| Framework | Caractères envoyés | Consigne reçue par le modèle | Réglages ajoutés |
|------|---|--------|--------|
| LangGraph | 432 | la vôtre, 28 caractères | aucun |
| Pydantic AI | 497 | la vôtre, 28 caractères | `tool_choice: auto` |
| OpenAI Agents SDK | 504 | la vôtre, 28 caractères | aucun |
| CrewAI | 732 | 80 caractères, en partie en anglais | `stop`, `tool_choice` |
| smolagents | **4 356** | **3 500 caractères**, en anglais | `stop`, `tool_choice: required` |

: La même question, posée par cinq frameworks (`mesures/minimal.py`) {#tbl:minimal}

Dix fois plus de texte entre le premier et le dernier. Ce texte n'est pas inutile : smolagents y explique comment enchaîner des outils. Mais vous le payez à **chaque appel**, il peut contredire votre consigne, et il change avec les versions.

::: {.minilab titre="Intercepter les requêtes d'un framework (30 min)"}
**Dossier** : `examples/14/mini-labs/3-interception`. Écrivez un relais : il note chaque requête, la transmet, et rend la réponse.

**Décidez** : la requête contient votre clé d'API. Que mettez-vous dans le journal ?
:::

::: reponse
Trois étoiles. Un journal est copié, envoyé, joint à un ticket. Une clé qui y entre est une clé perdue. Gardez en revanche le corps **entier** : c'est lui que vous êtes venu voir.
:::

### Un refus, trois traitements

Notre agent annonce « résolu » trop tôt. Le contrôle refuse. Que devient l'historique de la mission ? Nous avons relevé la requête suivante dans les trois solutions de l'atelier :

| Framework | Ce que le modèle reçoit après le refus | Messages |
|------|----------|--|
| LangGraph | tout l'historique, puis notre message | 8 |
| Pydantic AI | tout l'historique, puis `{"error": …}` | 8 |
| CrewAI | la demande, et « Previous attempt failed validation » | **2** |

: Après une fin refusée, première requête suivante {#tbl:refus}

Avec CrewAI, l'agent a **tout oublié** : l'état lu, la réparation faite. Il ne lui reste que son compte rendu et la raison du refus. Il repart presque de zéro, et peut refaire une réparation déjà faite. Ce n'est pas un défaut caché : pour une tâche de rédaction, recommencer à neuf est souvent bien. Pour une tâche qui **agit sur le monde**, c'est un piège.

### Les erreurs qui disparaissent

Vous posez un garde-fou : au-delà du budget, une exception. Voici la même garde, avec deux exceptions différentes, dans CrewAI :

```text
RuntimeError   1 appel(s) payé(s)   C'est réparé.
HookAborted    0 appel(s) payé(s)   arrêté par HookAborted
```

La première est affichée, puis **ignorée**. L'appel part, et la mission continue. Seule l'exception prévue par le framework l'arrête. Un frein écrit de bonne foi ne freinait rien.

C'est la leçon la plus coûteuse de ce chapitre : **un frein se teste en le déclenchant**. Pas en le relisant.

::: {.panne titre="Le cache qui ment"}
Dans CrewAI 1.15.0, un outil appelé deux fois avec les mêmes arguments n'est exécuté qu'une fois. Nous lisons l'état, nous réparons, nous relisons :

```text
version 1.15.0     lire_etat, reparer               le modèle relit « en panne »
version 1.15.54    lire_etat, reparer, lire_etat    le modèle relit « en marche »
```

Le service marche, et le modèle lit le contraire. Notre contrôle de fin refuserait une mission réussie.

**La correction** : `cache_function=lambda *_: False` sur chaque outil qui lit un état vivant. Notre solution la garde, même si la version récente se comporte bien : elle dit notre intention.
:::

### Attendre une personne, survivre à une coupure

Voici ce qu'un framework fait vraiment mieux que nos 179 lignes. L'agent veut redémarrer la paie. Il faut l'accord d'une personne. Elle dort. Que fait le programme ?

Au chapitre 13, il attendrait, en mémoire. Une coupure, et tout est perdu. LangGraph enregistre l'état après chaque nœud, avec un **checkpointer**. `interrupt` arrête le graphe. Le programme peut s'éteindre. Demain, un autre processus rouvre la base et continue.

```{include="examples/14/workflows/accord/graphe.py" lignes="51-54"}
```

Attention à ce que « reprendre » veut dire. Le programme tombe au milieu d'un nœud :

```text
panne   : coupure de courant
reprise : {'cause': 'disque plein'} → prochain nœud ('reparer',)
effets  : ['diagnostic', 'purge du disque', 'purge du disque']
```

Le diagnostic n'est pas refait. **La purge, si.** Le nœud entier est rejoué depuis sa première ligne.

![Le nœud interrompu est rejoué en entier](diagrams/reprise.dot){#fig:reprise width=100%}

Trois règles en découlent, que la documentation de LangGraph donne aussi : un effet par nœud ; rien avant `interrupt` ; et des actions que l'on peut répéter sans dommage. Le chapitre 20 y revient longuement.

::: {.panne titre="Notre propre erreur"}
Notre premier nœud faisait `suivi["tours"] += 1` sur l'état **reçu**. Tout marchait. Puis nous avons coupé le programme pendant que le modèle réfléchissait. L'état enregistré comptait un tour qui n'avait jamais fini. **Parfois**, sur cinq essais :

```text
en place  async  [0, 1, 0, 1, 0]
en place  sync   [0, 0, 0, 0, 0]
copie     async  [0, 0, 0, 0, 0]
```

Par défaut, LangGraph enregistre en arrière-plan, pendant que le nœud suivant travaille. Il photographie un objet que nous sommes en train de changer. Selon qui arrive le premier, la photo est juste ou fausse (`mesures/etat_modifie.py`). Un défaut qui ne se montre qu'une fois sur deux est le pire à trouver.

**La règle** : l'état reçu se lit, il ne se modifie pas. Un nœud rend un **nouvel** objet. `copy.deepcopy` en tête de nœud suffit.
:::

::: question
« Alors le framework garantit que tout sera fait une seule fois ? » Non, et aucun ne le peut seul. Entre l'action et son enregistrement, il y a toujours un instant. Seul l'outil peut reconnaître une demande déjà traitée, grâce à une clé. C'était la leçon du chapitre 08.
:::

## Choisir, ou s'en passer

### Dix missions réelles

Même banc qu'au chapitre 13 : dix missions, 24 tours au plus, le vrai modèle, et l'état du monde relu à la fin. Le framework change-t-il le résultat ?

| Dix missions, Qwen3.5 4B | Réussies | Succès annoncés à tort | Tours | Jetons par mission |
|--------|--|--|--|---|
| Sans framework (chapitre 13) | 7 | 0 | 10,0 | 16 458 |
| LangGraph | 7 | 0 | 10,0 | 16 458 |
| Pydantic AI | 8 | 0 | 10,8 | 18 145 |
| CrewAI | 8 | 0 | 10,1 | 15 123 |

: Le même modèle, les mêmes règles, quatre programmes. Un seul passage par mission {#tbl:reel}

**Sept ou huit sur dix, partout.** Une mission d'écart, sur un seul passage, ne classe personne. Le framework ne rend pas le modèle plus malin : la panne la plus longue, « chaine-disque », met les quatre programmes en échec.

**Zéro faux succès, partout.** Voilà le chiffre qui compte. Il ne vient d'aucun framework : il vient de `verifier`, dans nos 125 lignes communes.

Les chemins diffèrent pourtant. LangGraph envoie les mêmes requêtes que notre agent, et il suit le même chemin : même nombre de tours, mêmes jetons au total, à trois près sur deux missions. CrewAI ajoute son texte de rôle, et le modèle prend d'autres décisions : il réussit la mission « saine », que LangGraph rate, et rate la mission « certificat », que LangGraph réussit. **Quelques mots ajoutés à la consigne déplacent les échecs.** Mesurez avant et après tout changement de framework.

### Ce que coûte une dépendance

| Solution | Lignes à vous | Paquets installés | Place | Une mission récitée |
|-------|---|---|---|---|
| sans framework (chapitre 13) | 179 | 0 | 0 | 0,1 s |
| Pydantic AI | 73 + 125 | 26 | 110 Mo | 3,1 s |
| LangGraph | 88 + 125 | 46 | 136 Mo | 2,5 s |
| CrewAI | 88 + 125 | 89 | 706 Mo | 14,7 s |

: Les 125 lignes sont les règles communes : budget, preuves, boucles {#tbl:cout}

Surprise : **les frameworks ne nous ont pas fait gagner de lignes**. Ils portent la boucle, soit une trentaine de lignes. Nos règles, elles, restent à écrire. La dernière colonne compte le démarrage du programme, avec un modèle qui répond aussitôt. Dans un serveur qui reste allumé, elle ne se paie qu'une fois. Dans une fonction lancée à chaque demande, elle se paie toujours.

Chaque paquet est aussi du code que vous exécutez sans l'avoir lu, et qu'il faudra mettre à jour le jour d'une faille.

### La version, cette inconnue

::: {.incident titre="Une mise à jour mineure du framework change le comportement (30 min)"}
**Alerte.** Depuis la mise à jour de CrewAI de 1.8.1 à 1.9.0, l'agent rend des phrases étranges et ne répare plus rien. Aucune erreur. Le relevé réel est dans `examples/14/incident/releve.jsonl` : le même programme, quatre versions, deux façons de répondre.

1. Comparez la première requête des deux versions. Où sont décrits les outils ?
2. Pourquoi un modèle qui écrit ses actions en toutes lettres marchait-il avant, et plus après ?
3. Cherchez la ligne de la note de version qui l'annonçait.
4. Quel test, sans modèle réel, aurait bloqué cette mise à jour ?
:::

::: reponse
**1.** En 1.8.1, les outils sont décrits **dans la consigne**, avec un format à respecter : « Action : … Action Input : … ». En 1.9.0, ils partent dans le champ `tools` du protocole. La consigne n'en parle plus.

**2.** La version 1.8.1 cherchait « Action : » dans le texte. La 1.9.0 attend un appel d'outil du protocole. Un texte est donc pris pour une réponse finale. Et l'inverse est vrai : un modèle qui utilisait les appels natifs **échouait** en 1.8.1.

**3.** « Improve tool calling mechanisms ». Une ligne, parmi les nouveautés. Elle est exacte : c'est bien un progrès. Elle ne dit pas que certains montages cessent de marcher.

**4.** Un test avec un modèle récité, qui vérifie **l'état du monde** et la liste des outils exécutés. Notre relevé montre 0 outil au lieu de 2 : le test échoue en une seconde.

**Correction durable.** Épingler la version exacte. Lire la note de version **et** comparer les requêtes, avant et après. Monter de version dans une branche, seule, avec les tests communs.
:::

LangChain et Pydantic AI publient une politique claire : pas de rupture volontaire dans une version mineure. Pydantic AI ajoute une réserve honnête : corriger un défaut peut casser un code qui s'appuyait dessus. Un comportement que vous n'avez pas testé n'est couvert par aucune promesse.

### La grille

Ne demandez pas « quel est le meilleur ? ». Demandez « le meilleur **pour quoi** ? », et donnez des poids avant de donner des notes. Voici la nôtre, pour l'agent d'exploitation :

| Critère | Poids | Sans | LangGraph | Pydantic AI | CrewAI |
|---------|--|--|--|--|--|
| contrôle de chaque appel | 5 | 5 | 5 | 4 | 2 |
| tests sans modèle | 4 | 5 | 4 | 5 | 2 |
| reprise et accord humain | 4 | 1 | 5 | 3 | 2 |
| dépendances et mises à jour | 3 | 5 | 3 | 4 | 1 |
| lisible pour un nouveau venu | 2 | 3 | 4 | 4 | 4 |
| **total sur 90** | | **70** | **78** | **72** | **37** |

: Notre grille, de 1 à 5. Vos poids donneront un autre gagnant {#tbl:grille}

Ces notes sont **les nôtres**, pour **ce** besoin. Refaites le calcul pour un prototype de rédaction à montrer vendredi : la lisibilité passe à 5, la reprise à 1, et CrewAI remonte. Une grille ne donne pas la vérité. Elle oblige à dire ce qui compte, avant d'avoir un favori.

![Quatre questions avant de choisir](diagrams/choix.dot){#fig:choix width=74%}

::: arret
Votre agent a une boucle simple, trois outils, et doit tourner dans une petite fonction lancée à chaque demande. Quel framework ?
:::

::: reponse
Probablement aucun. La boucle tient en trente lignes, le démarrage se paie à chaque demande, et vous n'avez ni attente ni reprise. Gardez vos tests : ils vous diront si vous vous trompez, le jour où le besoin grandira.
:::

::: retenir
- Un framework porte la boucle. Vos règles restent à écrire.
- La seule vérité est la requête envoyée : interceptez-la.
- Un frein se teste en le déclenchant.
- La version s'épingle, et se change seule.
- Des poids d'abord, des notes ensuite.
:::

# Architecture

Les trois solutions partagent un socle et ne diffèrent que par leur habillage :

| Pièce | Rôle | Fichier |
|-------|------------|-------|
| Métier | budget, preuves, boucles, outils ; aucun framework | `commun/metier.py` |
| Habillage | traduire ces règles dans un framework | `<framework>/agent.py` |
| Tests | 13 comportements, identiques pour tous | `tests/test_frameworks.py` |
| Intercepteur | relever les requêtes | `mesures/intercepter.py` |

**Le métier ne connaît pas le framework.** `metier.py` n'importe que la bibliothèque standard. Changer de framework coûte alors moins de cent lignes, et non un projet. C'est la meilleure assurance contre un éditeur qui disparaît.

**Tout le suivi est un dictionnaire JSON.** LangGraph peut donc l'enregistrer sans rien savoir de lui.

**Les tests jugent un comportement, pas un texte.** Ils vérifient l'état du monde, l'ordre des étapes et le nombre d'appels payés. Chaque framework écrit ses messages à sa façon.

**Dans le fil rouge.** L'assistant garde sa boucle du chapitre 13 : trois outils, aucun accord à attendre. La grille ci-dessus le confirme. Le chapitre 20 rouvrira la question, avec des opérations longues.

# Workflow complet

**Dossier** : `examples/14/workflows/accord`. L'agent répare, mais demande la permission avant chaque geste. Un bouton coupe le programme : la mission lui survit.

```bash
examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0
cd examples/14/workflows/accord
docker compose up -d --build --wait
xdg-open http://127.0.0.1:8115
docker compose down                                  # l'état reste dans un volume
docker compose down --volumes                        # cette fois, tout est effacé
```

![Le graphe de l'accord : trois nœuds, un état enregistré après chacun](diagrams/graphe.dot){#fig:graphe width=100%}

**Départ.** *Entrée* : la demande. *Sortie* : l'état initial, et un identifiant de **fil** (*thread*) qui suivra la mission. *Reprise* : aucune, rien n'a commencé.

**Nœud 1, décider.** *Entrée* : tout l'historique, relu depuis l'état. *Condition* : il reste du budget. *Sortie* : un message du modèle, ajouté par le réducteur. *Erreur possible* : modèle injoignable, le graphe s'arrête avant le nœud. *Reprise* : ce nœud est rejoué, donc l'appel est repayé.

**Aiguillage.** Une lecture va droit à « agir ». Une réparation passe par « approuver ». Le modèle ne choisit pas ce chemin : le champ `effet` de l'outil décide.

**Nœud 2, approuver.** *Entrée* : les réparations demandées. *Sortie* : oui ou non. *Condition* : `interrupt` arrête tout, sans occuper de calcul ni de mémoire. *Reprise* : `Command(resume=True)`, une minute ou une semaine plus tard, dans n'importe quel processus.

**Nœud 3, agir.** *Entrée* : les appels d'outils et l'accord. *Sortie* : les résultats, ou « refusé par une personne », rendu au modèle comme une erreur ordinaire. *Erreur possible* : coupure après l'effet, avant l'enregistrement. *Reprise* : l'action est rejouée. Redémarrer deux fois est sans danger. Payer deux fois, non.

**Fin.** *Entrée* : une fin prouvée par le journal, ou un arrêt. *Sortie* : le dernier état, que l'on peut relire des mois après.

![L'agent attend un accord. Aucun calcul n'est en cours. Capture du cours, 24 décembre 2026](images/accord.png){#fig:accord width=78%}

**Une mission réelle.** Demande : « La base ne répond plus ». Nous avons coupé le programme en plein calcul, au premier tour. Il est revenu en trois secondes, a retrouvé la mission et l'a continuée. L'agent a demandé deux accords, pour purger puis pour redémarrer. Bilan : `resolu` en 9 tours et 13 598 jetons. Un détail compte : l'appel interrompu a été **refait**, et ses premiers jetons n'apparaissent nulle part. Votre fournisseur, lui, les facture.

Trois choix à remarquer dans le serveur. Au démarrage, il **cherche les missions coupées** et les continue. Il refuse un second accord pour la même demande : deux clics ne valent pas deux autorisations. Et la page ne garde qu'un identifiant : on peut la fermer, elle aussi.

# Technologies

Quatre familles, à ne pas confondre : le graphe, l'agent typé, l'équipe de rôles, et le SDK d'un fournisseur.

<!-- acteurs framework-agent : Frameworks d'agents suivis par le cursus -->

AutoGen et NeMo Agent Toolkit y figurent encore, avec leur mention d'archivage. Un projet archivé marche toujours, mais personne n'y corrigera plus une faille. Vérifiez cette ligne **avant** de comparer les fonctions.

Les trois frameworks de l'atelier parlent à notre moteur local par le protocole de discussion habituel. Un SDK de fournisseur donne accès plus tôt aux nouveautés de ses modèles, et vous attache davantage à lui.

# Référence technique

À garder ouvert pendant l'atelier.

## LangGraph

| Besoin | Écriture |
|--------|------------|
| état et réducteur | `messages: Annotated[list, add_messages]` |
| aiguillage | `add_conditional_edges("noeud", fonction, ["a", END])` |
| voir chaque nœud | `application.stream(entree, stream_mode="updates")` |
| garder l'état | `compile(checkpointer=SqliteSaver…)` |
| nommer la mission | `{"configurable": {"thread_id": "m-42"}}` |
| attendre une personne | `interrupt(question)`, puis `Command(resume=reponse)` |
| continuer après une panne | `application.invoke(None, reglage)` |
| lire l'état enregistré | `application.get_state(reglage)`, champs `values` et `next` |
| dessiner | `application.get_graph().draw_mermaid()` |

`create_react_agent`, très présent dans les tutoriels, est déprécié depuis la version 1.0. Il a déménagé dans `langchain.agents`, sous le nom `create_agent`.

## Pydantic AI

| Besoin | Écriture |
|--------|------------|
| sortie stricte | `Agent(modele, output_type=Bilan)` |
| contrôle métier | `@agent.output_validator`, puis `raise ModelRetry("…")` |
| dépendances | `deps_type=Contexte`, lues par `ctx.deps` |
| outil depuis un schéma JSON | `Tool.from_schema(…)` |
| budget | `UsageLimits(request_limit=12, total_tokens_limit=40000)` |
| test sans modèle | `FunctionModel`, `TestModel` |
| interdire les vrais appels | `models.ALLOW_MODEL_REQUESTS = False` |

Il valide aussi la **réponse du serveur**. Un moteur local qui oublie `id` ou `object` est refusé, là où d'autres clients ferment les yeux.

## CrewAI

| Besoin | Écriture |
|--------|------------|
| relier deux tâches | `Task(…, context=[tache_1])` |
| contrôle de fin | `Task(…, guardrail=fonction, guardrail_max_retries=3)` |
| finir sur un outil | `result_as_answer=True` |
| relire un état vivant | `cache_function=lambda *_: False` |
| freiner avant un appel | crochet `before_llm_call`, avec `HookAborted` |
| fenêtre du modèle local | `LLM(…, context_window_size=12288)` |
| couper la télémétrie | `CREWAI_DISABLE_TELEMETRY=true` |

Il écrit ses cadres sur la **sortie standard**. Si votre programme y rend du JSON, détournez-les vers l'erreur standard, avec `redirect_stdout` du module `contextlib`.

## Dix questions à poser à un framework

1. Que contient la première requête, au caractère près ?
2. Que devient l'historique après un refus, ou une erreur ?
3. Une exception de mon outil arrête-t-elle la mission ?
4. Une exception de mon garde-fou l'arrête-t-elle ?
5. Un résultat d'outil peut-il venir d'un cache ?
6. Que fait-il quand le contexte est plein ?
7. Combien de fois rejoue-t-il un appel, et le dit-il ?
8. Qu'envoie-t-il à son éditeur ?
9. Puis-je tester sans modèle ?
10. Qu'a changé la dernière version mineure ?

Aucune de ces réponses ne se trouve sur la page d'accueil. Toutes se trouvent en une heure, avec l'intercepteur du mini-lab 3.

## Diagnostiquer

| Symptôme | Cause fréquente | Où regarder |
|--------|---------|--------|
| l'agent oublie la demande | réducteur absent | définition de l'état |
| il relit toujours l'ancien état | cache d'outils | nombre d'exécutions réelles |
| il recommence tout | historique perdu après un refus | `messages` de la requête suivante |
| il rend une intention | protocole d'outils changé | champ `tools`, version |
| le budget ne l'arrête pas | exception avalée | nombre d'appels payés |
| action faite deux fois | nœud rejoué | effets avant l'enregistrement |
| JSON illisible en sortie | bavardage sur la sortie standard | flux de sortie |

# Sécurité

**La télémétrie, d'abord.** CrewAI envoie par défaut des mesures d'usage à son éditeur, dont le **rôle** des agents et le **nom** des outils. Sa documentation précise que consignes et réponses n'en font pas partie, sauf option contraire. Le SDK d'agents d'OpenAI, lui, active par défaut le **traçage** des exécutions vers son tableau de bord. Rien de malveillant, mais votre client doit le savoir. Notre image Docker coupe les deux.

- **Lisez la requête sortante** avant de mettre des données réelles : elle seule fait foi.
- **Un accord humain se place dans le graphe**, pas dans la consigne. Le modèle ne peut pas contourner une arête.
- **L'état enregistré est une copie de tout** : demandes, journaux, données personnelles. Chiffrez, limitez la durée, prévoyez l'effacement.
- **Chaque paquet est une porte** : versions exactes, et une alerte sur les failles connues.
- **N'ouvrez pas un état venu d'ailleurs** : relire des objets sérialisés peut exécuter du code.

# Coûts et performance

Le prix d'un framework se compte en **jetons ajoutés**, en **appels cachés** et en **temps de démarrage**.

1. **Mesurez la première requête**, puis multipliez par vos appels. 3 500 caractères de consigne en plus, ce sont environ 900 jetons, à chaque tour.
2. **Comptez les appels réels** au niveau HTTP, pas ceux que le framework annonce. Les reprises automatiques n'y figurent pas toujours.
3. **Gardez le programme allumé** : une à plusieurs secondes d'import se paient à chaque démarrage.
4. **Un état long coûte deux fois** : au modèle qui le relit, à la base qui l'enregistre après chaque nœud.

# Étude de cas

**Octomind : une équipe qui a retiré son framework** [@both2024langchain].

**Contexte.** Octomind écrit et répare des tests de sites web avec des agents. L'équipe adopte LangChain début 2023, et l'utilise en production pendant plus de douze mois.

**Ce qui aidait.** Au début, beaucoup. Les besoins étaient simples et correspondaient aux usages prévus.

**Ce qui a coincé.** Les besoins ont grandi. Fabian Both, qui signe l'article, donne deux exemples : passer d'un agent unique à des sous-agents qui échangent, et changer la liste des outils pendant l'exécution. Le framework de l'époque ne permettait pas d'observer l'état d'un agent de l'extérieur. L'équipe a donc **réduit son ambition** pour tenir dans le cadre. Un autre signe l'a alertée : elle passait autant de temps à comprendre le framework qu'à écrire des fonctions.

**La décision.** Retirer LangChain en 2024, et le remplacer par des briques simples : un client pour le modèle, des fonctions, une base vectorielle, un outil d'observation.

**Ce que l'article ne dit pas.** Il ne donne **aucun chiffre** : ni lignes, ni délais, ni pannes. C'est un témoignage, pas une mesure. Il décrit le LangChain de 2023. LangGraph, publié début 2024, répond justement à la critique sur l'état observable. Et l'auteur le reconnaît : commencer sans framework demande plus de travail au départ.

::: {.cas titre="À vous"}
1. Quel signal, dans votre projet, vous dirait que le framework coûte plus qu'il n'apporte ?
2. L'équipe a-t-elle eu tort de commencer avec un framework ?
3. Qu'auriez-vous séparé dès le premier jour, pour rendre ce retrait facile ?
:::

::: reponse
Un signal mesurable : la part du temps passée dans le code des autres, ou une fonction abandonnée « parce que le framework ne sait pas ». Commencer avec un cadre n'était pas une faute, il a fait gagner les premiers mois. Séparez les règles du métier, les outils et les tests de comportement : ce sont eux qui survivent.
:::

# Erreurs classiques

La plupart naissent d'une confiance placée trop tôt.

| Erreur | Conséquence | À faire |
|--------|---------|--------|
| Choisir d'après la popularité | mauvais outil, bien noté | grille, avec des poids |
| Commencer par le framework | on ne sait pas ce qu'il fait | la boucle à la main, une fois |
| Règles métier dans un décorateur | impossible de partir | un module sans framework |
| Freins jamais déclenchés en test | aucun frein | tester la panne |
| Versions flottantes | panne un lundi matin | version exacte |
| Croire la forme validée | sortie parfaite et fausse | validateur sur les faits |
| Modifier l'état reçu | état enregistré faux après une coupure | en rendre un nouveau |
| Un effet avant `interrupt` | effet répété | effet dans le nœud suivant |
| Comparer sur une démonstration | tout le monde gagne | dix missions, les mêmes |

# Synthèse

- Graphe d'états, agent typé, équipe de rôles : trois façons de décrire la même boucle.
- Le framework ajoute du texte, des réglages, des reprises et des caches. La requête le montre.
- La forme d'une sortie se valide. Sa vérité se prouve, et c'est votre travail.
- La reprise rejoue un nœud entier : un effet par nœud, et répétable.
- Une version mineure peut changer un protocole. Vos tests de comportement sont votre filet.
- Garder les règles hors du framework rend le choix réversible.

**Pour la suite.** L'état de notre agent tient désormais dans une base. Que doit-il y garder, pour combien de temps, et qu'a-t-il le droit d'oublier ? C'est le sujet du chapitre 15.

# Glossaire

<!-- glossaire -->

# Références en ligne

Consultées le 24 décembre 2026.

- LangGraph, interruptions : <https://docs.langchain.com/oss/python/langgraph/interrupts>
- LangChain, politique de versions : <https://docs.langchain.com/oss/python/release-policy>
- Pydantic AI : <https://ai.pydantic.dev>
- Pydantic AI, politique de versions : <https://ai.pydantic.dev/version-policy/>
- CrewAI, notes de version : <https://docs.crewai.com/en/changelog>
- CrewAI, télémétrie : <https://docs.crewai.com/en/telemetry>
- OpenAI Agents SDK, traçage : <https://openai.github.io/openai-agents-python/tracing/>
- smolagents : <https://huggingface.co/docs/smolagents>
