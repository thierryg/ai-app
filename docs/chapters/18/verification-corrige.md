# Barème

| Partie | Points |
|--------|--|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | C | Sans événement de fin, ni le succès ni l'arrêt ne sont prouvés. |
| 2 | B | L'agent n'écrit qu'après ses outils. Sa vitesse ne change pas. |
| 3 | A | Recommencer sans savoir ce qui est fait peut doubler une action. |
| 4 | D | Outils : MCP. Autre agent : A2A. |
| 5 | B | Rien ne reste ouvert : la réponse peut venir une heure après. |
| 6 | A | Ajouter doublerait la conversation. |
| 7 | C | Le 5 est doublé, le 6 et le 7 manquent. |
| 8 | B | Écrite après, une coupure ferait une action sans décision connue. |
| 9 | D | Les autres changent d'un essai à l'autre, ou servent à plusieurs actions. |
| 10 | A | C'est définitif. Les autres se défont, ou ne changent rien. |

# Questions ouvertes

**11.** En cours, attend une décision, terminé, arrêté, en échec, connexion perdue (0,15 chacun, soit 0,9). « Arrêté » : l'issue est connue, une personne l'a voulue. « Connexion perdue » : l'agent travaille peut-être encore, on ne sait pas ce qui a été fait (0,6).

**12.** Début, photo de l'état, ouverture d'un appel d'outil, ses arguments, sa fermeture, puis fin avec une question (0,75). La requête suivante porte le même `threadId`, un nouveau `runId`, et `resume` avec une réponse pour chaque interruption (0,5). Le résultat (`TOOL_CALL_RESULT`) apparaît dans cette **nouvelle** exécution, avec le `toolCallId` d'origine (0,25).

**13.** La situation a changé entre l'affichage et l'accord (0,5). L'accord doit porter l'empreinte de l'aperçu affiché. Le serveur refait l'aperçu juste avant d'agir, compare, et redemande si cela diffère (1).

**14.** Non : les personnes acceptent peut-être sans lire (0,5). Mesurer le temps de réponse, la part de modifications, le taux d'arrêt sur des actions fautives glissées exprès, avec l'accord de l'équipe, et les regrets : actions acceptées puis défaites (0,5 par mesure pertinente, 1 au plus).

# Exercice de code

**15.** Une solution :

```python
def decider(demande, reponse, apercu, maintenant, noter, agir):
    if demande["etat"] != "en attente":
        return "déjà traitée"
    if maintenant >= demande["expire"]:
        demande["etat"] = "expirée"
        return "expirée"
    if not reponse["accord"]:
        noter(f"{demande['id']} refusée par {reponse['par']}")
        demande["etat"] = "refusée"
        return "refusée"
    actuelle = apercu()
    if reponse["empreinte"] != actuelle:
        demande["empreinte"] = actuelle
        return "à relire"
    noter(f"{demande['id']} approuvée par {reponse['par']}, vu {actuelle}")
    demande["etat"] = "approuvée"
    agir(demande["id"])
    return "approuvée"
```

| Critère | Points |
|-----------------|--|
| Une demande déjà traitée ou expirée ne fait rien | 1 |
| L'empreinte **de la réponse** est comparée à l'actuelle | 1 |
| Registre et état écrits avant `agir` | 1 |
| La clé est le numéro de la demande, et `agir` n'est appelée qu'une fois | 1 |

Avec plusieurs fils, la lecture de l'état et son changement devraient tenir sous un même verrou.

# Diagnostic

**16.**

1. Le numéro 13 (0,5). Il contenait sans doute « pas » (0,5).
2. Le trou dans les numéros, de 12 à 14 (0,5). Et le numéro 1 qui suit le 12, avec une photo : la page devait repartir de cette photo, au lieu de continuer son ancien texte (0,5).
3. Serveur : rejouer **tous** les événements depuis le début de l'exécution, et non à partir de l'instant de la reconnexion (0,5). Page : remplacer à chaque photo, signaler tout trou et redemander le flux, sans jamais recoller (0,5).

# Conception

**17.** Une réponse attendue :

1. Lire : sans accord. Déplacer ou annuler touche un patient, et le message envoyé ne se reprend pas : accord. Une règle possible : un rendez-vous déplacé **à la demande** du patient, dans un créneau qu'il a choisi, se fait sans question. Si les deux tiers des 200 actions sont dans ce cas, il reste environ 65 questions, une vingtaine par secrétaire et par jour. Accepter toute estimation dont l'hypothèse est écrite.
2. Titre donné par le système : « Annule 10 rendez-vous du docteur Martin, le 12 mars. 10 patients seront prévenus. » Retour : « créneaux récupérables, messages non ». La liste des dix, avec les cas urgents en tête. La raison de l'agent, écrite comme telle. Boutons : « Annuler les 10 rendez-vous », « Choisir », « Refuser ». Recopier « 10 » est justifié.
3. Le silence est un refus : la demande expire, rien n'est annulé, et la personne d'accueil est prévenue. À surveiller : temps de réponse, part de refus et de modifications, demandes expirées. Une part de refus nulle avec deux secondes de lecture montre que la validation ne sert plus.
