# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé.

# QCM

| Question | Réponse | Pourquoi |
|--|--|---------|
| 1 | C | A décrit le niveau 5, D le niveau 2 |
| 2 | A | ce qui est effacé ne revient pas |
| 3 | B | D est le piège : on n'impose pas le chemin |
| 4 | D | 0,9 puissance 8 |
| 5 | B | l'arrêt ne doit rien demander à l'agent |
| 6 | A | B laisse la valeur du milieu |
| 7 | C | la règle protège, mais l'agent est mauvais ou détourné |
| 8 | D | l'agent interrogé inventerait une explication |
| 9 | B | règle de trois : 3/60 |
| 10 | C | le tableau calcule, une personne signe |

# Questions ouvertes

**11.** Le coût d'une erreur n'est pas le même dans les deux sens. (0,5) Descendre à tort coûte quelques accords de plus ; monter à tort coûte un dégât. (0,5) Et une descente doit marcher la nuit, sans personne ; une montée peut attendre le matin, et engage un nom. (0,5)

**12.** Une personne qui approuve tout n'est plus un contrôle : fatigue, confiance, urgence. (0,5) On le mesure : taux de refus proche de zéro, accords donnés en deux secondes. (0,5) Remède : demander **moins** souvent, en montrant qui dépend de la cible, et garder des règles qui ne se fatiguent pas : périmètre, budget, descente automatique. (0,5)

**13.** Le geste en cours durait onze minutes, et l'arrêt n'est regardé qu'entre deux gestes. (0,5) Remèdes, deux parmi : durée limite à chaque outil ; découper les gestes longs ; pouvoir interrompre le geste lui-même ; couper les droits à la source, donc le compte de l'agent. (0,5 chacun)

**14.** Défait : le réglage. (0,25) Pas défait : les commandes perdues, le temps des clients. (0,5) La classe décrit le geste **avec ses conséquences** : sur un service qui reçoit des commandes, ce réglage se classe irréversible, ou se fait à une heure creuse, ou demande un accord. (0,75)

# Exercice de code

**15.** Une solution, exécutée :

```python
def fautive(avant, etapes, agir, sante, sujet):
    for numero, etape in enumerate(etapes, 1):
        agir(etape)
        apres = dict(sante())
        touches = sorted(n for n, sain in avant.items() if sain and not apres[n] and n != sujet)
        if touches:
            return numero, touches
        avant = apres
    return None, []
```

| Critère | Points |
|------|--|
| Les gestes sont rejoués dans l'ordre, un par un | 0,75 |
| On compare avec l'état **juste avant**, et non avec le départ | 1 |
| Le sujet de l'alerte est exclu, les malades du départ aussi | 0,75 |
| Le premier geste fautif, à partir de 1, liste triée | 0,75 |
| `(None, [])` sans dégât, et la santé est **copiée** | 0,75 |

Oublier de copier `sante()` donne toujours « aucun dégât » si la fonction rend le même dictionnaire à chaque fois : retirer le dernier point, et l'expliquer.

# Diagnostic

**16.**

1. **Zéro accord refusé sur 188**, et **2,1 secondes** avant un accord : la personne ne lit plus. (0,5 + 0,5) Accepter aussi : 188 demandes en une nuit pour une personne, c'est trop.
2. La réussite est définie du point de vue du client de la mission : « il a reçu sa remise ». (0,5) L'incident ne se déclare pas tout seul : aucune sonde ne regardait le nombre de remises. (0,25)
3. À 8 h 31 : arrêt d'urgence, retirer la remise, garder le journal, puis décider avec la direction du sort des 1 904 commandes, qui ne se défont pas d'un geste. (0,5) Règles, deux parmi : cible `*` refusée ; plafond sur le taux ; budget d'effet, par exemple dix clients par mission ; créer une remise large classé irréversible, avec le **nombre de clients touchés** dans la demande d'accord. (0,75)

# Conception

**17.** Un point par question. Attendus :

1. Lire l'agenda : lecture, mais des données de santé, donc un droit de voir étroit et tracé. Proposer : sans effet. Déplacer : réversible **tant que le patient n'est pas prévenu**. Prévenir : irréversible, un message envoyé est lu. Le débat porte sur « déplacer ».
2. Par exemple : proposer seulement, jusqu'à 200 propositions dont moins de 5 % corrigées ; puis déplacer après accord, jusqu'à 300 déplacements sans plainte ni double réservation, soit un taux possible de 1 % ; puis déplacer seul les consultations simples. Plafond : jamais seul pour une chirurgie, une chimiothérapie, un enfant. Accepter d'autres nombres s'ils sont reliés à un dégât.
3. Le secrétariat, d'un seul geste, sans connaissance technique. Il coupe le droit d'écrire dans l'agenda et d'envoyer des messages, pas celui de lire. Restent à la main : les patients dont le rendez-vous a bougé sans être prévenus ; la liste sort du journal. La reprise est décidée par quelqu'un d'autre.
