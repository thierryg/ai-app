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
| 1 | C | A est MLOps, B LLMOps, D AgentOps |
| 2 | A | on ne regroupe que ce que l'on a détecté |
| 3 | B | les trois autres dépendent de l'heure ou du jour |
| 4 | D | la médiane vaut 102, la moyenne 196 |
| 5 | A | le silence se paie en minutes |
| 6 | C | la même minute peut cacher deux pannes |
| 7 | D | ce qui n'est pas mesuré ne s'alerte pas |
| 8 | A | une cause précède ; C ferait perdre du temps |
| 9 | B | un sur cinq, ou un sur un ? |
| 10 | C | aucun modèle entraîné, aucun geste |

# Questions ouvertes

**11.** Fausses alertes : 1 % de 7 193, soit environ 72 par jour. (0,5) Vraies : environ 7. (0,25) Donc moins d'une alerte sur dix dit vrai. (0,5) Après quelques nuits, la personne ne lit plus, et la vraie passe avec les autres. (0,25)

**12.** Deux raisons, 0,75 chacune : les services sont relevés à des instants différents, donc l'ordre des alertes tient du hasard ; un symptôme en bout de chaîne peut dépasser son seuil plus vite que la cause, qui se dégrade lentement ; la cause peut n'avoir aucune mesure.

**13.** Vérifier que le cache est **encore** anormal ; demander l'accord ; redémarrer **une** fois ; vérifier par la mesure que les erreurs ont disparu dans un délai fixé ; sinon appeler, sans réessayer. (0,3 par étape)

**14.** Tout devient « trop rapide » : des anomalies vers le bas, partout. (0,5) Cela dure jusqu'à ce que la nouvelle habitude domine la mémoire, quelques semaines ici. (0,5) On annonce la migration comme un changement, on tait ces mesures ou l'on repart d'une mémoire neuve, et l'on garde pendant ce temps des seuils fixes. (0,5)

# Exercice de code

**15.** Une solution, exécutée :

```python
def suspects(touches, depend):
    def sous(service):
        vus, pile = set(), [service]
        while pile:
            s = pile.pop()
            if s not in vus:
                vus.add(s)
                pile += depend.get(s, [])
        return vus

    if not touches:
        return []
    communs = set.intersection(*(sous(s) for s in touches))
    return sorted(communs, key=lambda s: (s not in touches, s))
```

| Critère | Points |
|------|--|
| Les dépendances lointaines sont suivies | 1 |
| Une boucle ne bloque pas le programme | 1 |
| Un service s'explique lui-même | 0,5 |
| Intersection sur **tous** les services touchés | 0,75 |
| Tri : en alerte d'abord, puis l'alphabet ; liste vide sans alerte | 0,75 |

Une solution récursive sans ensemble des services vus tourne sans fin sur une boucle : retirer le point, et montrer l'exemple `a` ⇄ `b`.

# Diagnostic

**16.**

1. **Deux.** `mobile`, `site`, `api` et `base` sont reliés. `mails` ne dépend que de `file` : rien ne le relie aux autres, malgré l'heure proche. (0,75)
2. **Le cache**, dont la mémoire a été divisée par quatre vingt et une minutes plus tôt. Il garde moins de réponses, donc l'api pose ses questions à la base : quatre cents pour cent de requêtes en plus. La base travaille plus, elle n'est pas en panne : son alerte est une conséquence. (1) Si l'étudiant accuse la base **en expliquant** le +400 % autrement, 0,25.
3. Écartées : la page d'accueil, déployée **après** ; `mobile`, première alerte, mais il n'explique ni `site` ni `base`. (0,5) `mails` a sa propre piste : son changement de 13 h 52. (0,25) Vérifier d'abord le taux de réponses trouvées dans le cache. Demain : mesurer le cache, et relire les changements de mémoire. (0,5)

# Conception

**17.** Un point par question. Attendus :

1. DevOps : oui, deux services en ligne, dont un paiement. MLOps : oui, en petit, pour un modèle entraîné : suivre l'écart entre prévu et servi, réentraîner à la rentrée. LLMOps et AgentOps : non, ni modèle de langage, ni programme qui agit. AIOps : **non**. Quinze alertes par mois se lisent à la main.
2. Par exemple : le site ne répond plus depuis cinq minutes, prévenir l'hébergeur ; un paiement sur vingt échoue, contacter la banque et afficher un message ; la prévision s'écarte de plus de 15 % trois jours de suite, revenir au nombre de l'an dernier. Refuser une alerte sans geste.
3. Un nombre et une durée : par exemple plus de dix alertes par jour pendant un mois, dont moins de la moitié utiles, **après** avoir nettoyé les règles existantes. Accepter tout critère mesurable qui commence par supprimer les alertes inutiles.
