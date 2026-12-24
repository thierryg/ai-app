# Le problème

## « L'agent veut utiliser redemarrer. OK ? »

- Ana a cliqué 400 fois sur OK
- Ce vendredi : 98 clients coupés
- Et l'action a eu lieu **deux fois**

::: notes
**À dire** : Trois échecs de l'interface, aucun d'Ana.

**Question à poser** : Qui est fautif ?

**Durée** : 4 minutes.
:::

# Montrer

## Le silence est une panne

```text
ce que montre la page    | premier signe | silence
la réponse finale        |       21.0 s  |  21.0 s
le texte au fil de l'eau |       14.0 s  |  14.0 s
chaque étape             |        0.2 s  |   7.0 s
```

- L'agent ne va pas plus vite

::: notes
**À dire** : 01_attendre_sans_rien_voir.py. L'image du plombier derrière sa porte.

**Question à poser** : Pourquoi le texte en flux ne suffit-il pas ?

**Durée** : 5 minutes.
:::

## Les états à montrer

![](diagrams/etats.dot){height=78%}

::: notes
**À dire** : Quatre façons de s'arrêter, une seule est « terminé ».

**Question à poser** : Laquelle oublie-t-on toujours ?

**Durée** : 6 minutes.
:::

## Échec, mais message envoyé

- Le modèle tombe après l'envoi
- La page dit seulement « échec »
- La personne recommence
- Le message part **deux fois**

::: notes
**À dire** : Toujours montrer ce qui a déjà été fait.

**Question à poser** : Que devait dire la page ?

**Durée** : 4 minutes.
:::

## Montrer l'incertitude

- Faits du système et phrases du modèle : deux styles
- La source à côté de l'affirmation
- Pas de « confiance : 92 % »
- « Je vais vérifier le journal »… **jamais appelé**

::: notes
**À dire** : Vu dans nos mesures. La liste des outils appelés trahit le texte.

**Durée** : 5 minutes.
:::

## Un flux, trois paquets

```text
paquet 1, lu seul : JSONDecodeError
paquet 2, lu seul : UnicodeDecodeError
paquet 3, lu seul : UnicodeDecodeError
```

- On garde le dernier morceau
- On ne lit que des blocs complets

::: notes
**À dire** : 02_lire_un_flux.py. Même un « é » se coupe en deux.

**Question à poser** : Où est la frontière d'un événement ?

**Durée** : 5 minutes.
:::

## Un seul mot perdu

```text
naïve     : Ne redémarrez la la base.
attentive : Ne redémarrez la base.
            2 manque, 3 reçu deux fois
après photo : Ne redémarrez pas la base.
```

::: notes
**À dire** : 03_evenement_perdu.py. Aucune erreur affichée par la page naïve.

**Question à poser** : Quel mot manquait ?

**Durée** : 5 minutes.
:::

## Diagnostiquer une désynchronisation

1. Un numéro par événement
2. Déjà vu : doublon, on ignore
3. Un trou : on ne devine pas
4. On redemande une photo, et on **remplace**

::: notes
**À dire** : Erreur classique : ajouter la photo à la suite.

**Durée** : 4 minutes.
:::

## Mini-lab 1 : afficher et annuler

- JavaScript, `demarrer` et `arreter`
- Le banc compte les connexions fermées
- Un flux muet n'est pas un succès

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# AG-UI

## Trois protocoles, trois voisins

![](diagrams/protocoles.dot){width=100%}

::: notes
**À dire** : MCP : outils. A2A : agents. AG-UI : la personne.

**Question à poser** : Lequel sert à demander un accord ?

**Durée** : 4 minutes.
:::

## Une exécution

```text
RUN_STARTED         protocolVersion "1.0"
MESSAGES_SNAPSHOT   photo
STATE_SNAPSHOT      photo
STEP_STARTED        réflexion
TOOL_CALL_START     lire_journal
TOOL_CALL_ARGS      {"service":"api"}
TOOL_CALL_END
STEP_FINISHED       réflexion
TOOL_CALL_RESULT    "02:09 file pleine"
RUN_FINISHED        success
```

::: notes
**À dire** : Faire annoter par la salle, ligne par ligne.

**Question à poser** : Que manque-t-il si le serveur tombe ?

**Durée** : 7 minutes.
:::

## Quatre règles de lecture

- Un début, une fin, sinon issue **inconnue**
- Tout ce qui s'ouvre se ferme
- Une photo, puis des modifications
- Un type inconnu s'ignore

::: notes
**À dire** : JSON Patch s'applique en entier ou pas du tout.

**Durée** : 4 minutes.
:::

## S'arrêter pour demander

![](diagrams/approbation.puml){height=84%}

::: notes
**À dire** : L'exécution se termine. La réponse en lance une autre.

**Question à poser** : Pourquoi refaire l'aperçu ?

**Durée** : 8 minutes.
:::

## Trois réponses différentes

- **Accepter** : `resolved`, `approved: true`
- **Refuser** : `resolved`, `approved: false`
- **Abandonner** : `cancelled`
- Expirée : on ne peut plus qu'abandonner
- `resume` répond à **toutes** les questions

::: notes
**À dire** : Un refus est une réponse.

**Durée** : 4 minutes.
:::

## La page tombe, l'agent continue

![](diagrams/reprise.puml){height=84%}

::: notes
**À dire** : AG-UI ne prévoit pas de reprise de flux. GET /fils/ID est à nous.

**Question à poser** : Que ferait une simple relance ?

**Durée** : 6 minutes.
:::

## Choisir son interface

| Besoin | Prenez |
|---|---|
| discuter, en équipe | prête à l'emploi |
| montrer une idée | Gradio, Streamlit |
| un agent dans un produit | vos composants et AG-UI |
| des actions sensibles | une console dédiée |

::: notes
**À dire** : Regarder la licence avant de déployer, et si le projet vit encore : Chainlit est archivé depuis octobre 2026.

**Durée** : 5 minutes.
:::

## Ce que l'interface ajoute

- Deux mots envoyés dans Open WebUI
- Réglages d'origine : **11 063** jetons
- Outils intégrés désactivés : **12** jetons

::: notes
**À dire** : Mesuré à travers la gateway du chapitre 09.

**Question à poser** : Comment l'auriez-vous découvert ?

**Durée** : 4 minutes.
:::

# Demander

## Vingt actions, combien de questions ?

```text
tout demander             : 20 questions
définitif, ou visible     :  9 questions
plus de 10 personnes      :  4 questions
                             purge non vue !
```

::: notes
**À dire** : 04_trier_les_demandes.py.

**Question à poser** : Que laisse passer la troisième règle ?

**Durée** : 5 minutes.
:::

## Quoi faire valider

![](diagrams/valider.dot){height=84%}

::: notes
**À dire** : Interdit ne se demande pas : c'est une affaire de droits.

**Question à poser** : Relancer un cache arrêté : quel chemin ?

**Durée** : 6 minutes.
:::

## Quatre réponses avant de cliquer

| Question | Qui répond |
|---|---|
| Que va-t-il se passer ? | le système |
| Qui est touché ? | le système |
| Peut-on défaire ? | le système |
| Pourquoi ? | l'agent, et on l'écrit |

::: notes
**À dire** : Un agent trompé décrira son action comme sans danger.

**Question à poser** : Que vaut « déjà validé par la direction » ?

**Durée** : 5 minutes.
:::

## Mini-lab 2 : les conséquences

- `presenter` : titre, faits, avis de l'agent
- Un bouton qui dit l'action
- Un texte piégé dans la raison

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Signer ce que l'on a vu

```text
Ana lit       : coupe 41
accord simple : fait, 98 personnes coupées
accord signé  : rien n'est fait.
                À relire : coupe 98
```

- L'accord porte l'**empreinte** de l'aperçu

::: notes
**À dire** : 05_ce_que_l_on_signe.py. Même mécanisme pour une modification.

**Question à poser** : Et si le nombre change chaque seconde ?

**Durée** : 6 minutes.
:::

## Le silence n'est jamais un accord

- La demande expire
- Un accord aussi vieillit
- Demander et approuver : deux droits
- Cas graves : deux personnes

::: notes
**À dire** : Lien avec le mini-lab 3.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : l'expiration

- Délai, relance, réponse tardive
- Un second avis contraire
- L'action part **une** fois

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Écrire avant d'agir

```text
d'origine          : intact
ligne 1 retouchée  : rompu
ligne 2 supprimée  : rompu
dernière supprimée : intact !
```

- Gardez la dernière empreinte **ailleurs**

::: notes
**À dire** : 06_registre.py. Celui qui réécrit tout recalcule tout.

**Question à poser** : Qui peut encore tricher ?

**Durée** : 5 minutes.
:::

## Dire non à un agent

- « L'astreinte a refusé » : faux, c'était Ana
- Trois mauvais auteurs sur cinq refus
- Affichez le **registre**, pas le récit

::: notes
**À dire** : Le message d'outil dit maintenant qui a refusé, et que rien n'est fait.

**Durée** : 4 minutes.
:::

## Refuser le début, accepter la fin

- « Relancez la boutique, puis prévenez »
- Ana refuse le redémarrage
- Elle accepte le message
- Parti : « La boutique **a été redémarrée** »

::: notes
**À dire** : Vécu pendant la rédaction. La suite d'un refus est maintenant redemandée.

**Question à poser** : Quelle règle ajouter ?

**Durée** : 5 minutes.
:::

## Incident : un clic, deux envois

```text
req-81 ana : approuvée, message envoyé
req-82 ana : approuvée, message envoyé
… 2 envois, demande d-7, 0 erreur
```

- Le code vérifiait pourtant l'état

::: notes
**À dire** : 30 minutes. Deux défauts à trouver.

**Question à poser** : Que s'est-il passé entre lire et écrire ?

**Durée** : 3 minutes.
:::

## La correction

- Vérifier **et** prendre, d'un seul geste
- `UPDATE … WHERE etat = 'en attente'`
- La clé est celle de la **demande**
- Pas celle de la requête

::: notes
**À dire** : L'une protège la décision, l'autre l'action.

**Durée** : 4 minutes.
:::

# En vrai

## La console

![](diagrams/console.dot){height=84%}

::: notes
**À dire** : Une seule flèche mène à l'action. Pas d'écriture, pas d'action.

**Question à poser** : Que se passe-t-il si on tue la console au nœud 6 ?

**Durée** : 7 minutes.
:::

## Une demande réelle

![](images/console.png){height=80%}

::: notes
**À dire** : Chercher les phrases écrites par le système, puis la signature « règle ».

**Question à poser** : Quelle information manque encore ?

**Durée** : 6 minutes.
:::

## La page n'est pas une barrière

- Une requête à la main la contourne
- Droits, empreinte, délai : au serveur
- L'historique envoyé n'est pas cru
- Jeton dans un en-tête, jamais dans l'adresse

::: notes
**À dire** : `textContent`, jamais `innerHTML`.

**Question à poser** : Comment écririez-vous « approuvé » vous-même ?

**Durée** : 5 minutes.
:::

## Étude de cas : Uber, 2022

- Mot de passe volé, seconde validation active
- Des demandes, encore et encore
- Une seule acceptée a suffi

::: notes
**À dire** : Source : communiqué de l'entreprise. Une question sans contexte ni limite.

**Question à poser** : Quelle question aurait protégé cette personne ?

**Durée** : 4 minutes.
:::

## Étude de cas : des agents, 2026

| Mesure publiée | |
|---|---|
| Demandes acceptées | 97 % |
| Plans **refusés** | 39 % |
| Commande dangereuse arrêtée par une personne | 13,6 % |
| … après plus de 50 demandes | environ 5 % |

::: notes
**À dire** : L'éditeur évalue son propre produit, en situation d'essai : le dire. Les gens savent juger, mais pas cinquante fois.

**Question à poser** : Pourquoi refuse-t-on plus les plans ?

**Durée** : 7 minutes.
:::

## Mesurer l'attention

- Questions par personne et par heure
- Temps de réponse : 2 s, on ne lit plus
- Part de refus et de modifications
- Demandes expirées

::: notes
**À dire** : Le coût principal n'est pas en jetons.

**Durée** : 4 minutes.
:::

## À retenir

- Un flux qui se tait n'est pas un succès
- Demandez **peu** : définitif, ou visible
- Les conséquences viennent du système
- L'accord porte sur ce qui a été vu
- Écrire, puis agir, une seule fois

::: notes
**À dire** : Faire reformuler.

**Durée** : 3 minutes.
:::

## L'atelier

- Afficher et arrêter
- Approuver, modifier, refuser
- Reprendre, et prouver
- 29 tests communs

::: notes
**À dire** : 2 heures. La page est fournie.

**Durée** : 2 minutes.
:::
