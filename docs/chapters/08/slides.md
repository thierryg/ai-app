# Le problème

## Sans outil, il ne sait pas

![](images/sans-outil.png){height=70%}

::: notes
**À dire** : Réponse honnête, et inutile. Le modèle ne voit ni le serveur, ni l'heure.

**Question à poser** : Qui, dans votre système, connaît la réponse ?

**Durée** : 3 minutes.
:::

## Des mains, pas les clés

- Un outil : le modèle peut demander l'état d'un service
- Fin avril 2026 : une base supprimée en **un appel**
- Comment donner des mains sans donner les clés ?

::: notes
**À dire** : Annoncer l'étude de cas, sans la raconter.

**Question à poser** : Quel droit donneriez-vous en premier ?

**Durée** : 3 minutes.
:::

# Le modèle ne fait que demander

## Le bon de commande

- Vous remplissez le bon, vous n'entrez pas en cuisine
- Le serveur vérifie, la cuisine prépare
- Le modèle écrit le bon
- **Votre programme** fait le reste

::: notes
**À dire** : Limite de l'image : un client sait ce qu'il veut. Le modèle écrit le bon le plus probable.

**Durée** : 3 minutes.
:::

## L'aller-retour

![](diagrams/sequence.puml){height=78%}

::: notes
**À dire** : Faire montrer du doigt l'endroit où quelque chose s'exécute.

**Question à poser** : Où tourne la fonction ?

**Durée** : 5 minutes.
:::

## Quatre messages

```text
1 user       Quelle heure est-il à Tokyo ?
2 assistant  {'name': 'heure', 'arguments': '{"ville": "Tokyo"}'}
3 tool       {"heure": "22:05"}
4 assistant  Il est 22 h 05 à Tokyo.
```

- La ligne 2 est du **texte**
- `arguments` : une chaîne à vérifier

::: notes
**À dire** : Exécuter 01_messages.py. L'id relie la demande et le résultat.

**Question à poser** : Que se passe-t-il si je ne réponds pas à la ligne 2 ?

**Durée** : 5 minutes.
:::

# Le contrat d'outil

## Ce que le modèle connaît

| Élément | Question |
|---|---|
| nom | que fait-il ? |
| description | quand, et quand **pas** ? |
| paramètres | avec quoi, dans quelles bornes ? |
| `required` | quoi d'obligatoire ? |
| `additionalProperties` | et le reste ? refusé |

::: notes
**À dire** : Il ne voit jamais le code. Test : une personne arrivée hier saurait-elle s'en servir ?

**Durée** : 4 minutes.
:::

## Une description se mesure

| Contrat | Bon outil |
|---|---|
| `outil_1`, texte vague | 6 / 18 |
| nom clair, texte pauvre | 15 / 18 |
| nom clair, texte précis | **18 / 18** |

::: notes
**À dire** : Mêmes outils, même modèle. 6 sur 18, c'est ce que donne le hasard.

**Question à poser** : Que corriger en premier ?

**Durée** : 4 minutes.
:::

## Trop d'outils ?

| Outils envoyés | Bon outil | Jetons |
|---|---|---|
| 3 | 18 / 18 | 526 |
| 12 | 18 / 18 | 1 182 |
| 30 | 18 / 18 | **2 529** |

Et « Bonjour ! » déclenche un appel…

::: notes
**À dire** : Payés à chaque appel. Une consigne « sans outil » n'a rien changé : le code peut ne pas envoyer les outils.

**Question à poser** : Pourquoi « Bonjour » appelle-t-il un outil ?

**Durée** : 4 minutes.
:::

## Mini-lab 1 : écrire un contrat

- Un relecteur automatique de contrats
- Corriger un mauvais contrat
- Affaiblir une description, et mesurer

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# La boucle

## Deux sorties de secours

![](diagrams/boucle.dot){height=78%}

::: notes
**À dire** : Suivre le chemin avec « Pourquoi le site est-il lent ? ». Montrer la limite de tours, puis la répétition.

**Durée** : 5 minutes.
:::

## Quatre règles

1. Rendre le message du modèle **tel quel**
2. Un résultat par appel, même en échec
3. Fin `length` : ne rien exécuter
4. Compter les tours, repérer les répétitions

::: notes
**À dire** : Règle 3 : des arguments coupés peuvent rester du JSON valable.

**Erreur fréquente** : oublier un résultat, et recevoir une erreur 400 au tour suivant.

**Durée** : 4 minutes.
:::

## Outil exact, récit faux

- Journal : *database system is shut down*
- Modèle : « a été redémarré »
- L'outil a dit vrai
- Montrer les **faits bruts** à côté du résumé

::: notes
**À dire** : Sortie réelle de notre agent.

**Question à poser** : Comment la personne peut-elle vérifier ?

**Durée** : 3 minutes.
:::

## Ensemble, mais dans l'ordre

```text
à la suite  0.6 s [web, base, cache]
ensemble    0.3 s [web, base, cache]
```

- Lectures : en parallèle
- Écritures : à la suite, sauf certitude

::: notes
**À dire** : 04_parallele.py. On n'attend que la plus lente.

**Question à poser** : Créer un dossier et écrire dedans : en parallèle ?

**Durée** : 3 minutes.
:::

# Vérifier

## Quatre questions avant d'agir

![](diagrams/filtres.dot){width=100%}

::: notes
**À dire** : Chaque refus rend une erreur et un conseil.

**Durée** : 3 minutes.
:::

## La forme ne dit pas le sens

```text
{'lignes': True}                  → integer attendu
{'ligne': 5}                      → ligne : inconnu
{'fichier': '../../etc/passwd'}   → conforme
```

- Le schéma vérifie la **forme**
- La liste fermée vérifie le **sens**

::: notes
**À dire** : Laisser la salle découvrir la dernière ligne. Sortie abrégée de 02_validation.py.

**Question à poser** : Le mode strict vous protège-t-il ici ?

**Durée** : 5 minutes.
:::

## Jamais de shell

```text
avec un shell : ['état de web', 'PIRATÉ']
sans shell    : ['état de web; echo PIRATÉ']
liste fermée  : refusé avant tout lancement
```

::: notes
**À dire** : 03_shell.py. Un argument devient une commande, ou reste un argument.

**Erreur fréquente** : échapper les caractères à la main au lieu de supprimer le shell.

**Durée** : 4 minutes.
:::

# Parler au modèle

## Qui lit votre message d'erreur ?

| Message rendu | Se corrige |
|---|---|
| pile d'appels | **0** / 12 |
| « argument invalide » | **0** / 12 |
| erreur et valeurs permises | **7 ou 8** / 12 |

::: notes
**À dire** : Douze erreurs, même modèle. Un message sans information nouvelle ne change rien.

**Question à poser** : Que répondriez-vous à un stagiaire ?

**Durée** : 5 minutes.
:::

## Une bonne erreur

- Que s'est-il passé ?
- Que faire maintenant ?
- Faut-il réessayer ?
- Ni chemin, ni SQL, ni pile d'appels

::: notes
**À dire** : Les détails vont dans nos journaux.

**Erreur fréquente** : rendre le texte brut de l'exception.

**Durée** : 3 minutes.
:::

## Mini-lab 2 : traduire une panne

- Proposer des valeurs proches
- Borner la liste
- Dire quand ne pas insister

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Incident : la même question, douze fois

```text
réponse vide        12 appels, 1 différent
« aucun résultat »   1 appel
« numéro suivant »  12 appels, 12 différents
état daté            1 appel
```

::: notes
**À dire** : 30 minutes, sans modèle : les traces sont enregistrées.

**Question à poser** : Quel frein arrête chaque version ?

**Durée** : 4 minutes.
:::

## Rien trouvé, ou pas fait ?

- Outil : « aucun résultat »
- Modèle : « La sauvegarde **n'a pas été effectuée** »
- L'outil n'a jamais dit cela
- Écrire : « L'état reste **inconnu** »

::: notes
**À dire** : Le piège le plus grave de l'incident, parce qu'il est silencieux.

**Durée** : 3 minutes.
:::

# Agir sans danger

## La réponse s'est perdue

```text
sans clé : 2 tickets créés
avec clé : 1 ticket créé
```

- L'action a peut-être eu lieu
- Clé d'idempotence, fabriquée par le **programme**

::: notes
**À dire** : 05_idempotence.py. Le modèle inventerait une nouvelle clé.

**Question à poser** : Peut-on relancer une lecture ? Une écriture ?

**Durée** : 4 minutes.
:::

## La matrice des outils

| Outil | Annulable | Contrôle |
|---|---|---|
| `lire_journal` | oui | automatique |
| `creer_ticket` | oui | clé |
| `redemarrer_service` | oui | une personne |
| `envoyer_courriel` | non | une personne |
| `supprimer_volume` | non | **pas d'outil** |

::: notes
**À dire** : Le meilleur contrôle d'un outil dangereux est son absence.

**Question à poser** : Où placez-vous vos propres outils ?

**Durée** : 5 minutes.
:::

## Quatre habitudes

- Outils étroits : jamais `executer_commande`
- Clés étroites : un compte en lecture seule
- Secrets hors de portée de l'outil
- Droits et risques écrits par une personne

::: notes
**À dire** : Montrer le test « la clé ne sort pas ».

**Durée** : 3 minutes.
:::

## Enfermer ce que l'on ne peut pas vérifier

![](diagrams/isolation.dot){width=96%}

::: notes
**À dire** : Résultats réels : réseau coupé, écriture refusée, 400 Mo arrêtés, boucle infinie tuée.

**Erreur fréquente** : monter docker.sock dans le bac à sable.

**Durée** : 4 minutes.
:::

## Mini-lab 3 : un conteneur sans réseau

- Couper, retirer, limiter
- Essayer quatre programmes hostiles
- Vérifier que rien ne reste en marche

::: notes
**À dire** : 30 minutes. Docker nécessaire pour les essais réels.

**Durée** : 2 minutes.
:::

# Une personne décide

## Le guichet d'approbation

![](diagrams/workflow.dot){height=72%}

::: notes
**À dire** : Parcourir les huit nœuds. Le modèle reçoit un numéro, jamais un résultat.

**Durée** : 5 minutes.
:::

## Les états d'une demande

![](diagrams/etats.puml){height=78%}

::: notes
**À dire** : « en_cours » est noté avant d'agir. « inconnue » : une personne va voir.

**Question à poser** : Pourquoi ne pas réessayer automatiquement ?

**Durée** : 4 minutes.
:::

## Étude de cas : le jeton pouvait tout faire

- Un agent trouve un jeton sur le disque
- Portée : **tout le compte**
- `volumeDelete`, sans délai par l'API
- L'interface, elle, laissait 48 heures
- Données retrouvées par l'hébergeur

::: notes
**À dire** : Railway, 29 avril 2026. Une consigne n'aurait rien empêché.

**Question à poser** : Quelle protection aurait suffi ?

**Durée** : 6 minutes.
:::

## À retenir

- Le modèle demande, le programme décide
- Deux freins : tours et répétitions
- Schéma pour la forme, liste pour le sens
- Une erreur contient un conseil
- Un outil dangereux ne s'écrit pas

::: notes
**À dire** : Faire reformuler chaque ligne par une personne différente.

**Durée** : 3 minutes.
:::

## L'atelier

- Un outil, un aller-retour
- La boucle et ses limites
- Trois outils en lecture seule
- Parallélisme et délais

::: notes
**À dire** : 23 tests, sept langages. Présenter les codes de sortie.

**Durée** : 2 minutes.
:::
