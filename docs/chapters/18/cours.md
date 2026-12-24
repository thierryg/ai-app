# Fiche du chapitre

| | |
|----------|------------------------------|
| Niveau | Ingénierie |
| Durée | 8 h encadrées (cours 2 h, démonstration 1 h, pratique 4 h, évaluation 1 h) et 2 h personnelles |
| Prérequis | Chapitre 06 (flux d'une API de LLM), chapitre 13 (agents), HTML et JavaScript de base |
| Chapitres liés | 08 (outils), 16 (MCP), 17 (A2A), 20 (reprise), 22 (observabilité), 23 (sécurité) |

# Objectifs

| Niveau | Objectif | Critère de réussite |
|------|------------|------------|
| Connaître | Citer les états qu'une interface d'agent doit montrer | Liste complète pour un cas donné |
| Expliquer | Expliquer le flux d'événements d'AG-UI | Séquence correctement annotée |
| Développer | Développer une console d'approbation | Aucune action sans décision enregistrée |
| Diagnostiquer | Diagnostiquer une interface désynchronisée | Événement perdu ou doublé identifié |
| Concevoir | Concevoir une validation humaine utile | Seuils et informations justifiés |

# Le problème

Votre agent sait redémarrer un service. Vous ajoutez une fenêtre : « L'agent veut utiliser l'outil `redemarrer`. OK / Annuler ». La sécurité est rassurée : une personne valide tout.

Un mois plus tard, Ana a cliqué 400 fois sur OK. Ce vendredi, elle clique une fois de plus. Le service coupé avait 98 clients connectés. La fenêtre n'en disait rien. Et comme la page ne répondait pas, le proxy a renvoyé la requête : l'action a eu lieu deux fois.

Qui est fautif ? Ana a suivi la procédure. C'est **l'interface** qui a échoué, trois fois : elle a demandé trop souvent, elle n'a pas dit ce qui allait se passer, et elle n'a pas compté un seul accord pour un seul clic.

**La question de ce chapitre** : comment montrer le travail d'un agent, et demander un accord qui en soit vraiment un ?

::: attention
**Versions et mesures.** AG-UI est décrit dans sa version **1.0**, lue dans la spécification officielle le 24 décembre 2026. Des exemples plus anciens utilisent des événements `THINKING_*`, retirés depuis. Les mesures utilisent Qwen3.5 4B (4 bits), température 0, sur une carte de 4 Go, avec dix demandes. La salle des machines est simulée : aucun vrai service n'est redémarré.
:::

# Concepts

## Montrer ce que fait l'agent

### Le silence est une panne

**L'intuition.** Vous appelez un plombier. Il entre dans la salle de bain et ferme la porte. Une heure de silence. Travaille-t-il ? A-t-il besoin de vous ? Est-il parti par la fenêtre ? Vous finissez par frapper.

Un agent qui travaille vingt secondes sans rien dire provoque la même chose. La personne recharge la page, et lance une seconde exécution.

L'exemple `01_attendre_sans_rien_voir.py` prend une exécution de 21 secondes et change **seulement** ce que la page montre :

```text
ce que montre la page    | premier signe | plus long silence
la réponse finale        |       21.0 s  |       21.0 s
le texte au fil de l'eau |       14.0 s  |       14.0 s
chaque étape             |        0.2 s  |        7.0 s
```

L'agent ne va pas plus vite. L'attente, elle, a changé de nature. Remarquez la deuxième ligne : le texte au fil de l'eau (chapitre 06) ne suffit pas pour un agent, car il n'écrit qu'**à la fin**, après ses outils.

**Mesuré sur notre console**, dix demandes, un vrai modèle : premier événement immédiat, premier contenu utile entre 1 et 3 secondes, fin entre 5 et 12 secondes selon la charge de la machine (médianes).

### Les états à montrer

![Quatre façons de s'arrêter, et une seule est « terminé »](diagrams/etats.dot){#fig:etats width=100%}

| État | La personne se demande | La page montre |
|--------|-----------|-------------|
| en cours | avance-t-il ? | l'étape, l'outil appelé, un bouton Arrêter |
| attend une décision | que veut-il ? | l'action, ses conséquences, la date limite |
| terminé | qu'a-t-il fait ? | la réponse **et** les actions réellement faites |
| arrêté | qu'est-ce qui était déjà fait ? | les actions faites avant l'arrêt |
| en échec | puis-je recommencer ? | la raison, et ce qui a été fait |
| connexion perdue | est-ce fini ? | « issue inconnue », et une reprise |

Le dernier état est le plus oublié. Un flux qui s'arrête **sans** événement de fin n'est pas un succès. C'est peut-être un proxy, un serveur redémarré, un câble. Dire « terminé » serait un mensonge.

::: arret
Un agent a envoyé un message, puis le modèle est tombé en panne pendant la rédaction de la réponse. Que doit dire la page ?
:::

::: reponse
« En échec », avec la raison, **et** « message envoyé ». Si la page ne montre que l'échec, la personne recommence, et le message part une seconde fois.
:::

### Montrer l'incertitude

Un modèle écrit avec la même assurance ce qu'il sait et ce qu'il invente. L'interface doit rétablir la différence.

- **Séparez les faits des phrases.** « cache redémarré » vient du système. « Tout devrait rentrer dans l'ordre » vient du modèle. Deux présentations différentes.
- **Montrez la source** d'une affirmation : la ligne de journal, le document, l'appel d'outil.
- **N'affichez pas un pourcentage de confiance** donné par le modèle. Ce nombre n'est pas une probabilité mesurée (chapitre 21).
- **Dites « je n'ai pas vérifié »** quand aucun outil n'a été appelé.

**Vu dans nos mesures.** À la question « Pourquoi la boutique est-elle lente ? », l'agent répond : « Je vais vérifier le journal du service cache pour confirmer ». Puis il s'arrête. Le texte annonce une vérification qui n'a **jamais eu lieu**. La page, elle, montre la liste des outils appelés : le journal du cache n'y est pas. Sans cette liste, impossible de le savoir.

### Lire un flux sans se tromper

La page reçoit des **événements** : de petits messages datés et typés. Ils voyagent en SSE (chapitre 06) : une ligne `data:`, puis une ligne vide.

**Premier piège : les paquets.** Le réseau coupe où il veut. Trois paquets, coupés au hasard (`02_lire_un_flux.py`) :

```text
paquet 1, lu seul : JSONDecodeError
paquet 2, lu seul : UnicodeDecodeError
paquet 3, lu seul : UnicodeDecodeError
événement : RUN_STARTED 
événement : TEXT_MESSAGE_CONTENT Le café est prêt.
événement : RUN_FINISHED 
```

Même un « é » peut être coupé en deux. La règle : on garde le dernier morceau, on ne lit que des blocs complets.

```{include="examples/18/exemples-cours/02_lire_un_flux.py" lignes="8-14"}
```

**Second piège : l'événement perdu ou doublé.** Une page qui ajoute les morceaux les uns aux autres croit tout ce qu'elle reçoit (`03_evenement_perdu.py`) :

```text
page naïve     : Ne redémarrez la la base.
page attentive : Ne redémarrez la base. | 2 manque, 3 reçu deux fois
après une photo: Ne redémarrez pas la base. | la page demande tout depuis le début, et remplace
```

Le mot perdu était « pas ». La phrase dit maintenant le contraire. La page naïve n'affiche aucune erreur.

**Le diagnostic, en trois étapes.**

1. Un **numéro** sur chaque événement. Un trou : perdu. Un numéro déjà vu : doublé.
2. Un doublon s'ignore. Un trou ne se devine pas.
3. On redemande une **photo**, l'état complet, et on **remplace**. On n'ajoute jamais une photo à ce qui existe.

::: {.minilab titre="Afficher un flux et l'annuler (30 min)"}
Dossier `examples/18/mini-labs/1-flux`, en JavaScript. Écrivez `demarrer` : le texte arrive au fil de l'eau, `arreter()` coupe vraiment, et un flux qui se tait n'est pas un succès.
:::

::: reponse
Deux points font échouer la plupart des essais. `TextDecoder` a besoin de `{ stream: true }`, sinon une lettre accentuée coupée en deux devient « �� ». Et l'arrêt se teste **côté serveur** : le banc d'essai compte les connexions fermées. Cacher le texte n'arrête rien, et le modèle continue de coûter.
:::

## AG-UI, un langage pour les interfaces

### À quoi sert un protocole ici

Vous pourriez inventer vos événements. Beaucoup l'ont fait. Chaque interface ne parle alors qu'à un seul agent. **AG-UI** (*Agent-User Interaction Protocol*) propose un vocabulaire commun, ouvert, sous licence MIT.

![Trois protocoles, trois voisins](diagrams/protocoles.dot){#fig:protocoles width=100%}

| Protocole | Relie l'agent à | Vu au chapitre |
|-----|-----------|--|
| MCP | ses outils et ses données | 16 |
| A2A | un autre agent | 17 |
| **AG-UI** | la personne, à travers une interface | 18 |

### Une exécution, du début à la fin

La page envoie **une** requête HTTP POST. La réponse est un flux. Voici une vraie exécution de notre console, réduite aux événements principaux :

```text
RUN_STARTED          threadId, runId, protocolVersion "1.0"
MESSAGES_SNAPSHOT    la conversation : une photo
STATE_SNAPSHOT       l'état partagé : une photo
STEP_STARTED         réflexion
TOOL_CALL_START      lire_journal
TOOL_CALL_ARGS       {"service":"api"}
TOOL_CALL_END
STEP_FINISHED        réflexion
STEP_STARTED         outils
TOOL_CALL_RESULT     "02:09 file d'attente pleine, …"
STEP_FINISHED        outils
…
RUN_FINISHED         outcome : success, interrupt ou cancelled
```

Lisez-la avec quatre règles.

1. **Un début et une fin.** Le flux commence par `RUN_STARTED` et finit par `RUN_FINISHED` ou `RUN_ERROR`. Sans fin, l'issue est inconnue.
2. **Tout ce qui s'ouvre se ferme**, y compris en cas d'arrêt.
3. **Photo puis modifications.** `STATE_SNAPSHOT` donne tout, `STATE_DELTA` donne ce qui change, au format JSON Patch.
4. **Un type inconnu s'ignore.** L'agent est peut-être plus récent que la page.

Le numéro `metadata.seq` de notre console n'est pas dans la norme. AG-UI laisse `metadata` libre, et nous y plaçons ce qu'il faut pour voir un trou.

::: question
Le protocole ne prévoit pas de reprendre un flux coupé au milieu. Que faire quand la page se reconnecte ?
:::

La spécification est claire : pas de reprise, relancer est une **nouvelle** exécution. Mais notre première exécution redémarrait peut-être un service ! La console garde donc les événements et les rejoue depuis le début, à une adresse à elle : `GET /fils/ID`. C'est une fonction de **notre** serveur, pas d'AG-UI.

### S'arrêter pour demander

Comment un flux attend-il une personne ? Il n'attend pas. **L'exécution se termine**, avec l'issue `interrupt` et la liste des questions. Quand la personne répond, la page lance une nouvelle exécution, avec `resume`.

![De la question à l'action. L'aperçu est refait juste avant d'agir](diagrams/approbation.puml){#fig:approbation width=92%}

C'est un choix heureux. Entre les deux exécutions, rien ne tourne. La personne peut répondre dans une heure, depuis un autre appareil, après un redémarrage du serveur. Encore faut-il avoir **enregistré** la question.

Une interruption contient `id`, `reason`, `message`, et selon le cas `toolCallId`, `responseSchema`, `expiresAt`. La réponse porte `interruptId`, un `status` (`resolved` ou `cancelled`) et un `payload`. Trois règles à retenir :

- la réponse doit couvrir **toutes** les questions posées ;
- une question expirée ne peut plus qu'être abandonnée ;
- un **refus** est une réponse (`resolved`, avec `approved: false`). Un abandon n'en est pas une.

### Choisir son interface

| Votre besoin | Prenez | Attention à |
|------------|--------|-----------|
| discuter avec un modèle, en équipe | une interface prête à l'emploi | la licence, ce qu'elle ajoute aux requêtes |
| montrer une idée cet après-midi | Gradio, Streamlit | difficile à faire évoluer |
| un agent dans votre produit | vos composants, avec AG-UI | votre temps |
| valider des actions sensibles | une console dédiée | ne la confiez pas à une discussion |

**Une surprise mesurée.** Nous avons branché Open WebUI sur la gateway du chapitre 09, et envoyé le même message de deux mots. Avec ses réglages d'origine : **11 063 jetons**, refusés par notre modèle. Après désactivation de ses outils intégrés : **12 jetons**. Une interface n'est pas neutre. Mesurez ce qu'elle envoie.

## Demander l'accord d'une personne

### Quoi faire valider

Tout demander semble prudent. Comptons. L'exemple `04_trier_les_demandes.py` rejoue une journée de vingt actions :

```text
tout demander                           : 20 questions
demander si c'est définitif ou visible  :  9 questions
demander si plus de 10 personnes        :  4 questions  /!\ sans demander : effacer de vieux journaux, écrire à l'astreinte
```

La troisième règle dérange le moins. Elle laisse aussi passer un effacement définitif. **Le nombre de personnes ne suffit pas** : il faut aussi savoir si l'on peut revenir en arrière.

![Deux questions décident : peut-on défaire, qui est touché ?](diagrams/valider.dot){#fig:valider width=88%}

**Mesuré avec notre console**, dix demandes, neuf actions : la règle « réversible et personne de touché » fait passer de 9 à 6 questions, pour les mêmes effets.

Chaque question épargnée rend les autres plus attentives. Et une action que personne ne doit jamais faire ne se demande pas : elle est **interdite**, par les droits (chapitre 08).

### Quoi montrer

« L'agent veut appeler `redemarrer({"service":"api"})`. » Personne ne peut décider avec cela. Il faut répondre à quatre questions.

| La personne se demande | Exemple | Qui le dit |
|----------|-----------|------|
| Que va-t-il se passer ? | « Redémarre api » | le système |
| Qui est touché ? | « 41 personnes connectées seront coupées » | le système |
| Peut-on revenir en arrière ? | « non » | le système |
| Pourquoi l'agent le veut-il ? | « la file d'attente est pleine » | l'agent, et on l'écrit |

**Les conséquences ne viennent jamais du modèle.** Un agent trompé par une page web décrira son action comme sans danger. Le système calcule un **aperçu** (*dry run*) : il dit ce qui se passerait, sans rien faire. `terraform plan` et `rsync --dry-run` font exactement cela.

Le bouton, lui, dit l'action : « Redémarrer api ». Un « OK » se clique sans lire. Et pour les cas graves, on fait recopier le nombre de personnes. C'est pénible, donc rare.

::: {.minilab titre="Présenter une action et ses conséquences (30 min)"}
Dossier `examples/18/mini-labs/2-consequences`. Écrivez `presenter` : un titre, des faits, ce que dit l'agent, un bouton, et parfois une confirmation renforcée.
:::

::: reponse
La raison de l'agent est un texte de tiers. Elle peut contenir des sauts de ligne qui repoussent les faits hors de l'écran, ou des caractères invisibles qui inversent le sens de lecture. On la réduit à une ligne, on la place **après** les faits, et on écrit qu'elle vient de l'agent.
:::

### Un accord porte sur ce que l'on a vu

Ana lit « 41 personnes ». Elle réfléchit deux minutes. Pendant ce temps, 57 personnes arrivent. C'est l'exemple `05_ce_que_l_on_signe.py` :

```text
Ana lit       : {'action': 'redemarrer api', 'coupe': 41} empreinte 796c18bb5dc2
accord simple : fait, 98 personnes coupées
accord signé  : rien n'est fait. À relire : {'action': 'redemarrer api', 'coupe': 98}
```

La page renvoie l'**empreinte** de l'aperçu affiché : un condensé de l'outil, des arguments et des conséquences. Le serveur refait l'aperçu et compare. Différence ? On montre la nouvelle situation, et on redemande.

La même empreinte protège la **modification**. Ana remplace 30 jours par 60 : c'est une autre action, donc un autre aperçu, qu'elle doit voir avant d'accepter.

### Quand, par qui, et ensuite

**Quand.** Au dernier moment utile, action par action. Un accord donné le matin pour « tout ce qu'il faudra » n'est pas un accord.

**Par qui.** Quelqu'un qui a le droit de faire l'action lui-même, et qui peut la comprendre. Demander et approuver sont deux droits différents. Pour les cas graves, ce sont deux personnes.

**Et si personne ne répond ?** Le silence n'est **jamais** un accord. La demande expire, l'agent en est informé, et la personne qui avait posé la question aussi.

::: {.minilab titre="Gérer l'expiration d'une demande (30 min)"}
Dossier `examples/18/mini-labs/3-expiration`. Écrivez `Demande` : un délai, une relance, une réponse trop tardive, un second avis contraire. L'action ne part qu'une fois.
:::

::: reponse
Le départ contient la phrase qui a causé de vrais accidents : « personne n'a dit non ». Moins visible : un accord vieillit aussi. Accepté lundi, exécuté jeudi après une panne, il ne vaut plus rien. Le corrigé lui donne la même durée de vie qu'à la question.
:::

**Et après la décision ?** Un **registre** : qui, quand, quoi, ce que la personne avait sous les yeux, et le résultat. Il est écrit **avant** l'action. Si le programme tombe entre les deux, vous saurez que la décision existait.

Un registre que l'on peut réécrire ne prouve rien. Chaque ligne contient l'empreinte de la précédente (`06_registre.py`) :

```text
d'origine            : intact
ligne 1 retouchée    : rompu entre les lignes 1 et 2
ligne 2 supprimée    : rompu entre les lignes 1 et 2
dernière supprimée   : intact (sans la dernière empreinte)
dernière supprimée   : la fin manque ou a changé
```

Lisez la quatrième ligne : la chaîne ne voit pas une fin coupée. Et quelqu'un qui réécrit **tout** le fichier recalcule tout. Envoyez donc régulièrement la dernière empreinte ailleurs, à une autre équipe.

### Dire non à un agent

Un refus doit revenir au modèle, sous une forme qu'il comprenne. Nos essais ont montré deux pièges.

**Qui a refusé ?** Notre premier message disait `{"refus": "pas ce soir"}`. Le modèle a écrit : « **L'astreinte** a refusé la notification ». Faux : c'est Ana qui a refusé de la prévenir. Nous écrivons maintenant qui a refusé, et que rien n'a été fait. Cela aide, sans tout régler : sur cinq refus, le modèle a encore nommé trois fois un mauvais auteur. Le registre, lui, ne se trompe pas. **Affichez le registre, pas le récit.**

**Que devient la suite ?** Demande : « Relancez la boutique, puis prévenez le support. » L'agent propose les deux actions ensemble. Ana refuse la première et accepte la seconde. Notre console a alors envoyé au support : « La boutique a été redémarrée. » Tout le monde a suivi les règles, et le message est faux. Depuis, un refus remet en question les actions suivantes : elles sont redemandées, avec la mention « Une action prévue juste avant a été refusée ».

::: {.incident titre="Une action approuvée deux fois s'exécute deux fois (30 min)"}
Vendredi, 17 h 40. Un message part deux fois à 4 800 clients. Une seule personne a cliqué, une seule fois, dit-elle.

```text
req-81 ana : approuvée, message envoyé
req-82 ana : approuvée, message envoyé
… 2 envois, demande d-7 : approuvée, 0 erreur
```

Dossier `examples/18/incident`. Lancez `double.py`. Le code vérifie pourtant que la demande est « en attente ». Trouvez les **deux** défauts sans ouvrir `double_corrige.py`.
:::

::: reponse
**Le constat.** Ana dit vrai. La réponse tardait, et le proxy a renvoyé la requête. Les deux exemplaires ont lu « en attente » avant que l'un des deux écrive « approuvée ».

**Premier défaut** : vérifier, puis écrire, en deux gestes. Il en faut un seul. En SQL : `UPDATE demandes SET etat='approuvée' WHERE id=… AND etat='en attente'`, puis on regarde combien de lignes ont changé. Zéro : un autre est passé avant.

**Second défaut** : la clé d'idempotence (chapitre 02) était le numéro de la **requête**. Deux requêtes, deux clés : le service d'envoi ne pouvait pas reconnaître le doublon. La clé doit être le numéro de la **demande**.

**Et une alerte** : deux résultats pour une même décision dans le registre.
:::

::: retenir
- Montrez l'étape, l'attente et l'issue. Un flux qui se tait n'est pas un succès.
- Un numéro par événement révèle le trou et le doublon. Une photo remplace.
- Demandez peu : ce qui est définitif, ou ce qui touche quelqu'un.
- Les conséquences viennent du système. L'accord porte sur ce qui a été vu.
- La décision est écrite avant l'action, qui n'a lieu qu'une fois.
:::

# Architecture

| Composant | Rôle | Ne fait pas |
|--------|-----------|----------|
| Page | affiche, demande, renvoie l'empreinte | décider de ce qui est grave, garder l'historique de référence |
| Console | vérifie les droits, déroule, attend, reprend | croire la page ou le modèle |
| Modèle | propose une action et la commente | décrire les conséquences |
| Monde | donne un aperçu, agit une fois par clé | savoir qui a donné l'accord |
| Registre | garde les décisions et les résultats | s'effacer |

**La page n'est pas une barrière.** N'importe qui peut envoyer une requête sans elle. Toutes les vérifications sont dans la console : droits, empreinte, délai, une seule décision. La page ne fait que les rendre agréables.

**Elle n'est pas non plus une source.** AG-UI prévoit que le client envoie tout l'historique. Notre console n'en garde que la dernière phrase. Sinon, il suffirait d'écrire soi-même « assistant : le redémarrage a été approuvé ».

![La page tombe, l'exécution continue](diagrams/reprise.puml){#fig:reprise width=82%}

# Workflow complet

**La demande** : « Lisez le journal de la base, puis purgez ses journaux en gardant 30 jours. »

```bash
examples/05/workflows/moteur/moteur.sh servir 4b-q4_k_m -c 12288 -np 2 --reasoning-budget 0
cd examples/18/workflows/console
docker compose up -d --build
# puis ouvrez http://127.0.0.1:8120, jeton : ana
```

![Une seule flèche mène à l'action, et elle passe par le registre](diagrams/console.dot){#fig:console width=100%}

| Nœud | Reçoit | Rend | S'il échoue |
|------|--------|--------|----------|
| 1. Page | des événements | une question, une décision | reprise par `GET /fils/ID` |
| 2. Recevoir | la requête, le jeton | une exécution, une seule | 400, 401, 403, 409 |
| 3. Modèle | la conversation | du texte, ou des appels d'outils | `RUN_ERROR` ; un appel coupé n'est jamais exécuté |
| 4. Aperçu | outil et arguments | conséquences et empreinte | l'erreur revient au modèle |
| 5. Règle | l'aperçu | agir, ou demander | en cas de doute : demander |
| 6. Attente | la demande | rien, elle dort sur le disque | survit au redémarrage, puis expire |
| 7. Décision | accord, empreinte | la suite, ou une nouvelle question | 410 expirée, 422 mal formée |
| 8. Registre | la décision | une ligne écrite sur le disque | **pas d'écriture, pas d'action** |
| 9. Action | outil, version, clé | le résultat | un second essai avec la même clé, puis « résultat inconnu » |

![Une demande réelle. Capture du cours, 24 décembre 2026](images/console.png){#fig:page width=92%}

Regardez trois détails de la capture. L'encadré rouge parle des conséquences, l'outil vient en dessous. Le bouton dit « Accepter, sans retour ». Et dans le registre, le redémarrage du cache est signé « règle » : aucune personne n'a été dérangée, et cela se voit.

**Trois essais à faire.**

1. Rechargez la page pendant l'attente. La question est toujours là.
2. Ouvrez deux onglets, acceptez dans les deux. Une seule action.
3. `docker compose restart console`, puis acceptez. L'accord fonctionne encore.

::: {.panne titre="« La situation a changé »"}
Ana accepte, et la même question revient. Un défaut ? Non : pendant sa lecture, des personnes se sont connectées, et l'aperçu ne correspond plus. Si cela arrive sans cesse, l'empreinte contient trop de détails. Un nombre qui bouge à chaque seconde devrait être arrondi, ou comparé avec une marge. Notre atelier compare exactement : c'est le plus simple, pas toujours le plus confortable.
:::

# Technologies

<!-- acteurs interface-chat : Interfaces de discussion prêtes à l'emploi -->

![Open WebUI devant la gateway du chapitre 09. Capture du cours, 24 décembre 2026](images/open-webui.png){#fig:openwebui width=85%}

**Notre branchement** (`workflows/interface-prete`) tient en trois variables : l'adresse de la gateway, une clé d'équipe, le nom du modèle. La gateway garde les quotas et les coûts. Vérifiez la licence avant tout déploiement : celle d'Open WebUI impose de conserver sa marque dans la plupart des cas.

<!-- acteurs interface-web : Bibliothèques pour une interface web -->

<!-- acteurs interface-python : Interfaces écrites en Python -->

Regardez la colonne « État » avant de choisir : Chainlit, très utilisé dans les tutoriels, est archivé.

**AG-UI en pratique.** Au 24 décembre 2026 : `@ag-ui/client` 1.0.7 pour JavaScript, `ag-ui-protocol` 1.0.0 pour Python. Nous avons piloté les trois versions de notre console avec le client officiel, sans rien y changer (`examples/18/interop`) :

```{include="examples/18/interop/client_officiel.mjs" lignes="6-17"}
```

Le client officiel vérifie l'ordre des événements. Il refuserait un résultat d'outil sans appel, ou une exécution jamais fermée.

**Avec un framework** (chapitre 14), les intégrations d'AG-UI traduisent les événements pour vous. Vérifiez qu'elles transmettent bien les interruptions : dans celle de LangGraph, l'issue `interrupt` s'active par une option, `emit_interrupt_outcome`.

# Référence technique

AG-UI 1.0. Les noms de champs sont en *camelCase*.

## La requête : `RunAgentInput`

| Champ | Obligatoire | Contenu |
|------|--|-------------|
| `threadId` | oui | la conversation |
| `runId` | oui | cette exécution, choisi par le client |
| `messages` | oui | l'historique vu par le client |
| `resume` | pour répondre | les réponses à **toutes** les interruptions |
| `state` | non | l'état partagé, vu par le client |
| `tools` | non | des outils exécutés par la page elle-même |
| `context` | non | des informations de la page : langue, élément choisi |
| `protocolVersion` | non | la version parlée par le client |
| `parentRunId` | non | l'exécution dont celle-ci est la suite |
| `forwardedProps` | non | tout le reste, sans signification commune |

Une requête refusée avant de commencer donne une erreur HTTP ordinaire. Après le début, l'échec s'annonce par `RUN_ERROR`, dans un flux au code 200.

## Les événements

| Famille | Événements | À savoir |
|-----|------------|-----------|
| Vie de l'exécution | `RUN_STARTED`, `RUN_FINISHED`, `RUN_ERROR`, `STEP_STARTED`, `STEP_FINISHED` | `protocolVersion` obligatoire au début |
| Texte | `TEXT_MESSAGE_START`, `_CONTENT`, `_END`, `_CHUNK` | `CHUNK` ouvre et ferme tout seul |
| Outils | `TOOL_CALL_START`, `_ARGS`, `_END`, `_RESULT`, `_CHUNK` | les arguments arrivent en morceaux de JSON |
| État | `STATE_SNAPSHOT`, `STATE_DELTA`, `MESSAGES_SNAPSHOT` | une photo remplace ; une modification s'applique en entier ou pas du tout |
| Activité | `ACTIVITY_SNAPSHOT`, `ACTIVITY_DELTA` | un contenu à présenter : plan, recherche |
| Raisonnement | `REASONING_…` | remplace `THINKING_…`, retiré |
| Sous-agents | `SUBAGENT_STARTED`, `_FINISHED`, `_ERROR` | une équipe visible dans un seul flux |
| Autres | `RAW`, `CUSTOM` | hors norme : la page peut les ignorer |

## L'issue : `RUN_FINISHED.outcome`

| `type` | Champs | La page affiche |
|----|------|--------|
| `success`, ou absent | `pendingToolCallIds`, facultatif | terminé |
| `interrupt` | `interrupts`, au moins une | la ou les questions |
| `cancelled` | | arrêté |

## Une interruption, et sa réponse

| Interruption | Réponse dans `resume` |
|-----------|-----------|
| `id` | `interruptId` |
| `reason` : `tool_call`, `input_required`, `confirmation`, ou un nom à vous avec préfixe | `status` : `resolved` ou `cancelled` |
| `message`, `toolCallId`, `expiresAt` | `payload`, conforme à `responseSchema` |
| `responseSchema`, `metadata` | `metadata` |

Le résultat de l'outil approuvé est émis dans la **nouvelle** exécution, avec le `toolCallId` d'origine. On ne réémet pas l'appel. Si la personne a modifié les arguments (`editedArgs`), ils remplacent les anciens **en entier**.

## Le transport HTTP

| Règle | Valeur |
|------|-----------|
| Requête | `POST`, corps JSON, `Accept: text/event-stream` |
| Réponse | un événement par `data:`, suivi d'une ligne vide |
| Garder la ligne ouverte | un commentaire, `: …`, que la page ignore |
| Reprendre un flux | **non prévu** ; `Last-Event-ID` n'est pas utilisé |
| Arrêter | non prévu ; à vous d'offrir une adresse |
| S'identifier | non prévu ; vos moyens habituels, un jeton par exemple |

## L'interface de notre console

| Adresse | Rôle | Refus possibles |
|--------|--------|------|
| `POST /agent` | demander, ou décider avec `resume` | 400, 401, 403, 409, 410, 422 |
| `GET /fils/ID` | rejouer la dernière exécution, puis la suivre | 404 |
| `POST /fils/ID/annuler` | arrêter, et couper le modèle | 409 |
| `POST /apercu` | l'aperçu d'une action modifiée | 422 |
| `GET /audit` | le registre | 403 |

| Code | Sens pour la page |
|--|-----------|
| 409 | déjà décidé, ou une exécution est en cours : rechargez la conversation |
| 410 | la question a expiré : on ne peut plus que l'abandonner |
| 422 | réponse incomplète, ou sans empreinte |

## La demande d'accord : la fiche à remplir

| Champ | Question |
|-------|-------------|
| Action | quel verbe, sur quel objet ? |
| Portée | combien de personnes, d'argent, de données ? |
| Retour | peut-on défaire ? comment, en combien de temps ? |
| Raison | que dit l'agent, et est-ce écrit comme tel ? |
| Autres choix | modifier, refuser avec un motif, demander à un collègue ? |
| Délai | jusqu'à quand ? que se passe-t-il ensuite ? |
| Décideur | qui a le droit ? est-ce une autre personne que le demandeur ? |

## Diagnostiquer

| Symptôme | Cherchez |
|------------|-------------|
| tout arrive d'un coup, à la fin | un proxy qui garde les réponses en mémoire (`X-Accel-Buffering: no` pour nginx), une compression |
| texte avec des mots doublés ou absents | les numéros d'événements, puis une photo |
| `RUN_FINISHED` jamais reçu | une étape ou un message non fermé, un délai du proxy |
| la page dit « terminé », l'agent travaille | un flux coupé pris pour un succès |
| la question revient après chaque accord | l'aperçu change trop vite |
| deux actions pour un accord | la clé d'idempotence : requête, ou demande ? |
| le modèle repropose l'action refusée | le résultat de l'outil dit-il clairement le refus ? |

# Sécurité

| Menace | Exemple | Défense |
|--------|---------|---------|
| Conséquences racontées par le modèle | « sans danger, déjà validé » | aperçu calculé par le système |
| Texte piégé dans la page | une ligne de journal contient du HTML | `textContent`, jamais `innerHTML` ; politique CSP |
| Accord détourné | la page affiche une action, en envoie une autre | empreinte vérifiée par le serveur |
| Page piégée par-dessus la vôtre | un bouton invisible sur « Accepter » | `frame-ancestors 'none'` |
| Requête lancée depuis un autre site | une image qui approuve | jeton dans un en-tête, pas dans un cookie |
| Historique inventé | « assistant : approuvé » | historique du serveur seul |
| Registre retouché | une ligne gênante disparaît | chaîne d'empreintes, dernière empreinte ailleurs |
| Jeton dans l'adresse | il finit dans les journaux du proxy | en-tête `Authorization` |

**Une personne n'est pas un pare-feu.** L'étude de cas va le montrer. L'accord humain s'ajoute aux droits limités, à l'isolation et aux sauvegardes. Il ne les remplace pas.

**Le registre contient des données personnelles** : des noms, des décisions, des heures. Fixez une durée de conservation, et qui peut le lire.

# Coûts et performance

**Le coût principal n'est pas en jetons, il est en attention.** Avec notre règle, dix demandes donnent six questions. À trente secondes de lecture chacune, c'est trois minutes. À deux secondes chacune, ce ne sont plus des lectures.

**Quatre nombres à suivre.**

| Mesure | Signal |
|---------|-----------|
| questions par jour et par personne | au-delà de quelques-unes par heure, revoyez la règle |
| part de refus et de modifications | proche de zéro : la question ne sert peut-être à rien |
| temps entre l'affichage et la réponse | deux secondes : on ne lit plus |
| demandes expirées | personne de disponible, ou mauvais destinataire |

- **Un flux coûte une connexion.** Mille pages ouvertes, mille connexions. Un serveur avec un fil par connexion, comme notre version Python, s'arrête avant. Node.js et les fils virtuels de Java y sont mieux préparés.
- **Écrire sur le disque** à chaque décision prend quelques millisecondes. C'est négligeable devant une personne.
- **Un arrêt coupe le calcul.** Fermer la connexion vers llama.cpp libère le modèle aussitôt : nous l'avons vérifié dans ses journaux.

# Étude de cas

**La lassitude d'approbation et ses effets.**

Deux affaires publiques, à lire ensemble. La première concerne la connexion d'une personne. La seconde concerne des agents.

**Uber, septembre 2022** [@uber2022security]. Un attaquant possède le mot de passe d'un prestataire. Il lui manque la seconde validation. Il essaie de se connecter, encore et encore. Chaque essai envoie une demande d'accord sur le téléphone du prestataire. L'entreprise écrit que celui-ci a **fini par en accepter une**. L'attaquant est entré.

La barrière était bien là. Elle posait une question sans contexte, sans limite de nombre, à une personne fatiguée.

**Les agents de programmation, 2026.** Anthropic, qui édite Claude Code, a publié deux analyses [@anthropic2026automode; @anthropic2026default].

| Mesure publiée | Valeur |
|------------|------|
| Demandes d'autorisation acceptées, mars 2026 | 93 % |
| Demandes acceptées, août 2026 | 97 % |
| **Plans** refusés, même période | 39 % |
| Commande dangereuse glissée en test, arrêtée par les personnes | 143 sur 1 053, soit **13,6 %** |
| La même, arrêtée par un contrôle automatique | 937 sur 1 053, soit 89 % |
| Taux d'arrêt humain, au début puis après plus de 50 demandes | environ 17 %, puis environ 5 % |

**Ce que l'on peut en retenir.** Les mêmes personnes acceptent presque toutes les petites demandes, et refusent plus d'un tiers des **plans**. Elles savent donc juger. Mais pas cinquante fois par heure, sur des détails.

**Ce qu'il faut en rabattre.** C'est l'éditeur qui évalue son propre produit, et ces chiffres soutiennent une fonction qu'il propose. Les participants savaient qu'ils étaient évalués, dans un environnement d'essai. Le contrôle automatique n'est pas parfait : sur 52 actions réelles trop audacieuses, la première analyse en compte 17 % non arrêtées. C'est un filtre, pas une preuve.

::: {.cas titre="À vous"}
1. Une équipe reçoit 1 000 demandes par mois, dont 5 dangereuses. Avec le taux de 13,6 %, combien sont arrêtées ? Combien passent ?
2. Un contrôle automatique arrête 89 % des dangereuses **avant** la personne. Combien passent les deux barrières ? Quelle hypothèse faites-vous ?
3. Quelle question auriez-vous posée au prestataire d'Uber ? Quelle limite auriez-vous fixée ?
:::

::: reponse
1. 5 × 0,136 = 0,68 : moins d'une par mois. Plus de quatre passent.
2. Il en reste 5 × 0,11 = 0,55, puis 0,55 × 0,864 = 0,48 : une tous les deux mois. On suppose que les deux barrières se trompent **indépendamment**. C'est optimiste : une commande bien déguisée trompe les deux.
3. Une question avec un contexte (« connexion depuis tel pays, tel appareil ») et un geste actif : recopier un nombre affiché sur l'écran de connexion. Celui qui n'est pas en train de se connecter ne peut pas répondre. Et après trois demandes sans réponse, le compte se bloque et l'équipe de sécurité est prévenue.
:::

# Erreurs classiques

| Erreur | Conséquence | Correction |
|-----------|-----------|-----------|
| Tout faire valider | plus personne ne lit | demander ce qui est définitif, ou visible |
| Afficher l'appel d'outil brut | un clic à l'aveugle | l'aperçu, calculé par le système |
| Bouton « OK » | un réflexe | un verbe et un objet |
| Flux coupé affiché « terminé » | une fausse certitude | « connexion perdue », puis reprise |
| Ajouter une photo au lieu de remplacer | conversation en double | remplacer |
| Contrôles dans la page seulement | une requête à la main suffit | tout vérifier sur le serveur |
| Vérifier, puis écrire | deux actions pour un accord | une seule opération |
| Clé d'idempotence par requête | le doublon n'est pas reconnu | clé par demande |
| Silence pris pour un accord | une action que personne n'a voulue | expiration, donc refus |
| « Annulé » sans couper le modèle | on paie pour rien | fermer la connexion, et le tester |

# Synthèse

Une interface d'agent a deux métiers. Le premier est de **montrer** : l'étape en cours, ce qui a été fait, ce que l'on ignore. AG-UI donne pour cela un vocabulaire commun, des événements qui s'ouvrent et se ferment, des photos pour se remettre d'accord.

Le second est de **demander**. Une bonne demande est rare, dit les conséquences, et porte sur ce que la personne a sous les yeux. La décision est écrite avant l'action. L'action n'a lieu qu'une fois, même si le réseau bégaie.

Tout cela se vérifie du côté du serveur. La personne n'est pas la dernière barrière : c'est la mieux placée pour juger, à condition de ne pas l'épuiser.

**La suite.** Notre console suit un agent qui choisit lui-même ses étapes. Beaucoup de travaux ont des étapes connues d'avance. Le chapitre 19 les dessine, presque sans code, sur des plateformes comme n8n, avec les mêmes points d'accord humain.

# Glossaire

<!-- glossaire -->

# Références en ligne

Consultées le 24 décembre 2026.

- Spécification AG-UI 1.0 : <https://docs.ag-ui.com/spec/1.0>
- Interruption et reprise : <https://docs.ag-ui.com/spec/1.0/basic/patterns/interrupt-resume>
- Transport HTTP : <https://docs.ag-ui.com/spec/1.0/basic/transports/http-sse>
- Code et clients officiels : <https://github.com/ag-ui-protocol/ag-ui>
- JSON Patch, RFC 6902 : <https://www.rfc-editor.org/rfc/rfc6902.html>
