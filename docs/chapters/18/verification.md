Durée : 1 heure. QCM 15 minutes, questions ouvertes 15 minutes, code, diagnostic et conception 30 minutes. Total : 20 points.

# QCM

Une seule bonne réponse par question, 0,4 point chacune.

**1.** Le flux s'arrête sans événement de fin. La page affiche : *(objectif : connaître)*

- A. terminé
- B. arrêté par vous
- C. issue inconnue, et propose une reprise
- D. rien de particulier

**2.** Pour un agent qui appelle trois outils, puis répond, le texte au fil de l'eau seul : *(objectif : connaître)*

- A. suffit
- B. laisse la page muette pendant les outils
- C. accélère l'agent
- D. remplace le registre

**3.** Après une erreur, la page montre au minimum : *(objectif : connaître)*

- A. la raison et les actions déjà faites
- B. un bouton Recommencer
- C. la trace technique complète
- D. la confiance du modèle

**4.** AG-UI relie l'agent : *(objectif : expliquer)*

- A. à ses outils
- B. à un autre agent
- C. à son modèle
- D. à la personne, à travers une interface

**5.** L'agent a besoin d'un accord. En AG-UI, l'exécution : *(objectif : expliquer)*

- A. se met en pause, flux ouvert
- B. se termine avec l'issue `interrupt`
- C. échoue avec `RUN_ERROR`
- D. continue sans attendre

**6.** Une photo (`MESSAGES_SNAPSHOT`) arrive. La page : *(objectif : diagnostiquer)*

- A. remplace ce qu'elle avait
- B. ajoute les messages à la fin
- C. l'ignore si elle a déjà du texte
- D. relance l'exécution

**7.** Les événements reçus portent les numéros 4, 5, 5, 8. Il y a : *(objectif : diagnostiquer)*

- A. un doublon seulement
- B. un événement perdu seulement
- C. un doublon et deux événements perdus
- D. rien d'anormal

**8.** La décision est écrite dans le registre : *(objectif : développer)*

- A. après l'action, avec le résultat
- B. avant l'action
- C. en fin de journée
- D. seulement si l'action échoue

**9.** La clé d'idempotence d'une action approuvée est : *(objectif : développer)*

- A. tirée au sort à chaque essai
- B. l'heure du clic
- C. le nom de la personne
- D. le numéro de l'appel d'outil proposé

**10.** Quelle action mérite le plus une question ? *(objectif : concevoir)*

- A. effacer des journaux sans sauvegarde
- B. relancer un service que personne n'utilise
- C. lire l'état des services
- D. chercher dans la documentation

# Questions ouvertes

**11.** (1,5 point) Citez les six états qu'une interface d'agent doit distinguer. Pourquoi « arrêté » et « connexion perdue » ne sont-ils pas la même chose ? *(objectif : connaître)*

**12.** (1,5 point) Annotez cette suite : `RUN_STARTED`, `STATE_SNAPSHOT`, `TOOL_CALL_START`, `TOOL_CALL_ARGS`, `TOOL_CALL_END`, `RUN_FINISHED` avec `interrupt`. Que contient la requête suivante, et où apparaîtra le résultat de l'outil ? *(objectif : expliquer)*

**13.** (1,5 point) Ana accepte un redémarrage qui coupe 41 personnes. Il en coupe 98. Expliquez, et donnez la protection. *(objectif : développer)*

**14.** (1,5 point) Une équipe accepte 97 % des demandes. Est-ce la preuve que l'agent propose bien ? Que mesureriez-vous en plus ? *(objectif : concevoir)*

# Exercice de code

**15.** (4 points) Écrivez `decider(demande, reponse, apercu, maintenant, noter, agir)`. *(objectif : développer)*

- `demande` est un dictionnaire : `id`, `etat` (`"en attente"` au départ), `expire`, `empreinte`.
- `reponse` contient `accord` (booléen), `empreinte` et `par`. `apercu()` rend l'empreinte de la situation actuelle.
- Demande déjà traitée : rendez `"déjà traitée"`, sans rien faire.
- Trop tard (`maintenant >= expire`) : l'état devient `"expirée"`.
- Refus : l'état devient `"refusée"`.
- Accord sur une autre situation que l'actuelle : rendez `"à relire"`, la demande reste en attente avec sa nouvelle empreinte.
- Sinon, l'état devient `"approuvée"`, puis `agir(cle)` est appelée une fois.
- `noter(texte)` inscrit tout refus et tout accord, **avant** d'agir.

La fonction rend le nouvel état, ou l'une des deux phrases ci-dessus. Un seul fil d'exécution.

# Diagnostic

**16.** (3 points) Des personnes se plaignent : « La réponse se contredit. » Voici ce qu'a reçu une page après une coupure de deux secondes : *(objectif : diagnostiquer)*

```text
seq 11  TEXT_MESSAGE_CONTENT  "Le disque est plein. "
seq 12  TEXT_MESSAGE_CONTENT  "Ne purgez "
        — coupure, puis reconnexion —
seq 0   RUN_STARTED
seq 1   MESSAGES_SNAPSHOT     (deux messages)
seq 14  TEXT_MESSAGE_CONTENT  "les journaux."
seq 15  TEXT_MESSAGE_CONTENT  " Prévenez l'astreinte."
```

La page affiche : « Le disque est plein. Ne purgez les journaux. Prévenez l'astreinte. »

1. Quel événement manque, et que contenait-il sans doute ?
2. La page avait deux façons de s'en apercevoir. Lesquelles ?
3. Donnez la correction du côté du serveur et du côté de la page.

# Conception

**17.** (3 points) Une clinique veut un agent qui prépare les rendez-vous : lire l'agenda, déplacer un rendez-vous, annuler, écrire au patient. Trois secrétaires, environ 200 actions par jour. *(objectif : concevoir)*

1. Quelles actions demandent un accord ? Donnez une règle, et estimez le nombre de questions. (1 point)
2. Dessinez la demande d'accord pour « annuler dix rendez-vous du docteur Martin ». (1 point)
3. Que se passe-t-il si personne ne répond ? Quel nombre surveillez-vous pour savoir si la validation sert à quelque chose ? (1 point)
