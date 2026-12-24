Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Les missions sont lentes depuis 11 heures. Quel signal dit **dans quelle étape** passe le temps ? *(objectif : connaître)*

- A. Une métrique
- B. Une trace
- C. Un journal
- D. Un tableau de bord

**2.** Que contient `traceparent` ? *(objectif : connaître)*

- A. La question de l'utilisateur, chiffrée
- B. Le nom des deux services
- C. Le numéro de la trace et celui du span appelant
- D. La durée de l'appel précédent

**3.** Un agent reçoit un `traceparent` mal écrit. Que fait-il ? *(objectif : expliquer)*

- A. Il l'ignore et ouvre une nouvelle trace
- B. Il refuse la demande avec le code 400
- C. Il le corrige
- D. Il arrête d'envoyer des traces

**4.** Un service, au milieu de la chaîne, ne transmet pas l'en-tête. Que voit-on ? *(objectif : expliquer)*

- A. Une erreur dans chaque span
- B. Une trace vide
- C. Une seule trace, plus lente
- D. Deux traces sans lien

**5.** Pour chaque span `chat` et pour le span de l'agent, vous additionnez les jetons. Le total est : *(objectif : expliquer)*

- A. juste
- B. le double de la vérité
- C. trop petit, à cause du cache
- D. impossible à calculer

**6.** Quelle étiquette ne doit **jamais** aller dans une métrique ? *(objectif : développer)*

- A. Le modèle
- B. Le type d'erreur
- C. Le numéro de conversation
- D. Le nom de l'outil

**7.** Le collecteur ne répond plus. Que fait un agent bien instrumenté ? *(objectif : développer)*

- A. Il s'arrête, car on ne voit plus rien
- B. Il garde toutes les traces jusqu'au retour du collecteur, sans limite
- C. Il attend trente secondes avant de répondre
- D. Il répond comme d'habitude, et garde un nombre limité de traces

**8.** La décision de garder une trace est prise à la fin. Quel est l'avantage ? *(objectif : développer)*

- A. Les échecs et les lenteurs sont toujours gardés
- B. Le programme va plus vite
- C. Le volume est plus petit qu'avec une décision au début
- D. Les traces gardées ont la même part d'erreurs que la réalité

**9.** Le premier mot arrive en 2,6 s au lieu de 0,5 s. Le débit d'écriture n'a pas changé, ni les jetons d'entrée. Que regardez-vous ? *(objectif : diagnostiquer)*

- A. La longueur des réponses
- B. Les outils
- C. La part servie par le cache
- D. Le nombre de tours

**10.** Laquelle est une bonne alerte de nuit ? *(objectif : concevoir)*

- A. « Processeur à 80 % »
- B. « Plus d'une mission sur cinq échoue depuis cinq minutes »
- C. « Une mission a échoué »
- D. « Nouvelle version livrée »

# Questions ouvertes

**11.** (1,5 point) Métrique, trace, journal : à quelle question répond chacun ? Qu'est-ce qui permet de passer du deuxième au troisième ?

**12.** (1,5 point) Pourquoi la moyenne des temps d'attente trompe-t-elle ? Que montrez-vous à la place, et que perd-on avec un histogramme ?

**13.** (1,5 point) Les conventions OpenTelemetry pour l'IA générative ont le statut « Development ». Qu'est-ce que cela change pour vous ? Donnez deux précautions.

**14.** (1,5 point) Faut-il enregistrer les questions et les réponses dans les traces ? Donnez un argument pour, un argument contre, et votre réglage en production.

# Exercice de code

**15.** (4 points) Écrivez `bilan(spans)`. *(objectif : développer)*

Chaque span est un dictionnaire : `trace`, `parent` (`None` pour la racine), `nom`, `debut` et `fin` en secondes, `attributs`. Ils arrivent **dans le désordre**, plusieurs traces mélangées. Rendez, pour chaque trace :

- `cout` : la dépense, arrondie à six décimales, **sans double compte** ;
- `duree` : celle de la racine, ou `None` si la racine n'est pas arrivée ;
- `attente` : la somme des `gen_ai.response.time_to_first_chunk` ;
- `erreur` : la **première dans le temps** parmi les étapes, sous la forme `"execute_tool lire : outil"`, ou `None`.

Le coût est dans `cursus.cout`, l'erreur dans `error.type`. La racine porte le total de ses appels, et elle est en erreur quand la mission échoue.

# Diagnostic

**16.** (3 points) Un agent de support répond à des clients. Mardi à 14 heures, la dépense par heure est multipliée par quatre. *(objectif : diagnostiquer)*

| Mesure, médianes | 13 h | 15 h |
|---|--|--|
| Missions par heure | 410 | 395 |
| Durée d'une mission | 9 s | 31 s |
| Appels au modèle, par mission | 4 | 13 |
| Premier mot | 0,6 s | 0,6 s |
| Jetons d'entrée, par appel | 2 900 | 4 700 |
| Part du cache | 91 % | 93 % |
| Outils en erreur | 1 % | 1 % |
| Missions en échec | 2 % | 3 % |

Une trace de 15 heures : `chat`, `chercher_client`, `chat`, `chercher_client`, `chat`, `chercher_client`… onze fois. Chaque appel d'outil réussit, en 40 ms, et rend `[]`.

1. Quelles hypothèses les chiffres écartent-ils ? Citez-en deux, avec la mesure.
2. Que fait l'agent ? Pourquoi aucune alerte d'erreur n'a-t-elle sonné ?
3. Que faites-vous dans l'heure ? Quelle mesure ajoutez-vous pour le voir plus tôt ?

# Conception

**17.** (3 points) Un hôpital utilise un assistant qui résume des dossiers : 6 000 résumés par jour, quarante services, un fournisseur de modèle externe. Le support doit pouvoir expliquer une mauvaise réponse signalée le lendemain. Concevez l'observabilité : les signaux gardés et leur durée, le contenu, l'échantillonnage, les étiquettes, et trois alertes avec leur action. *(objectif : concevoir)*
