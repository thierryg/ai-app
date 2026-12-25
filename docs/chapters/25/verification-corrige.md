# Barème

| Partie | Points |
|---|---|
| QCM, 10 questions | 4 |
| Questions ouvertes, 4 questions | 6 |
| Code | 4 |
| Diagnostic | 3 |
| Conception | 3 |

Accepter toute formulation juste, même éloignée du corrigé. Un mauvais nom d'objet avec une bonne idée garde la moitié des points.

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|--|--|--------------|
| 1 | B | le Deployment maintient des copies, il n'a pas d'adresse |
| 2 | D | ni plus rapide, ni chiffré ; il ne sauvegarde rien |
| 3 | A | il lit Git et n'y écrit pas ; il n'attend personne |
| 4 | C | la vitesse n'est pas l'enjeu ; Git devient au contraire la seule vérité |
| 5 | B | A ferait tuer une API qui n'a rien ; c'est la sonde « prêt » qui doit échouer |
| 6 | A | personne ne prévient, et c'est le danger |
| 7 | D | il n'a pas démarré : il n'a donc aucun journal |
| 8 | A | B, C et D donnent d'autres états |
| 9 | C | la réplique copie aussi les erreurs |
| 10 | C | à deux, la perte d'un seul supprime la majorité ; quatre n'apporte rien de plus que trois |

# Questions ouvertes

**11.** Commander : « ajoute une chaise ». Décrire : « il faut toujours douze chaises dans la salle ». Quelqu'un vérifie, et en remet une si elle manque. (0,75) Avantage : la panne se répare seule, et l'état voulu est écrit. Inconvénient : une correction faite à la main est annulée ; il faut apprendre à modifier la description ; une description fausse est appliquée partout. (0,75)

**12.** Deux raisons parmi : le voyant parle peut-être encore de la version **précédente** ; les sondes ne disent que « il répond », pas « il répond juste » ; vingt demandes réussies ne prouvent rien ; un défaut peut n'apparaître qu'à grande taille. (0,75 chacune)

**13.** Un modèle met une ou deux minutes à charger : l'aide arrive après la vague. La mesure habituelle, le processeur, ne dit rien d'un travail fait sur la carte. (0,75) Remèdes, deux parmi : garder des copies d'avance ; mesurer la file d'attente ; prévoir les heures de pointe ; limiter les demandes et afficher l'attente ; garder le modèle sur un disque proche ; déborder vers un fournisseur externe. (0,75)

**14.** Base64 est un codage : n'importe qui le lit, sans clé. (0,5) Aujourd'hui, dans l'ordre : **changer** les secrets, car ils ont été lus par tous ceux qui ont le dépôt ; retirer le fichier ; ranger les nouveaux hors de Git. (0,75) Effacer l'historique ensuite, sans compter dessus : des copies existent. (0,25)

# Exercice de code

```python
def bilan(ecritures, sauvegardes, sinistre, retour, rpo, rto):
    bonnes = [s["debut"] for s in sauvegardes if s["fin"] <= sinistre and s["relue"] and s["lieu"] == "dehors"]
    depuis = max(bonnes, default=None)
    perdues = sum(e <= sinistre and (depuis is None or e > depuis) for e in ecritures)
    recul = None if depuis is None else sinistre - depuis
    arret = retour - sinistre
    return {"perdues": perdues, "recul": recul, "arret": arret, "tenus": recul is not None and recul <= rpo and arret <= rto}
```

```python
S = [{"debut": 0, "fin": 5, "relue": True, "lieu": "dehors"},
     {"debut": 50, "fin": 55, "relue": True, "lieu": "cluster"},
     {"debut": 60, "fin": 65, "relue": False, "lieu": "dehors"},
     {"debut": 90, "fin": 101, "relue": True, "lieu": "dehors"}]
E = [0, 10, 40, 95, 100, 120]
assert bilan(E, S, 100, 200, 100, 100) == {"perdues": 4, "recul": 100, "arret": 100, "tenus": True}
assert bilan(E, S, 101, 200, 11, 99) == {"perdues": 2, "recul": 11, "arret": 99, "tenus": True}
assert bilan(E, S, 101, 201, 11, 99)["tenus"] is False
assert bilan(E, S[1:3], 100, 200, 999, 999) == {"perdues": 5, "recul": None, "arret": 100, "tenus": False}
assert bilan([], [], 1, 2, 9, 9)["tenus"] is False
```

- Les trois conditions d'une sauvegarde utilisable : 1,5 point.
- Le **début**, et non la fin : 1 point. Ce qui est écrit pendant la sauvegarde n'y est pas.
- Aucune sauvegarde : tout est perdu, et l'objectif n'est pas tenu : 1 point.
- Les écritures après le sinistre ne comptent pas : 0,5 point.

# Diagnostic

1. (0,5 point) Non. `2/2`, et les deux anciens pods sont prêts. La montée est bloquée, le service ne l'est pas. Bon réflexe : le dire tout de suite à ceux qui s'inquiètent.
2. (1,5 point) La sonde de vie interroge `/pret`. Pendant le chargement, elle reçoit 503. Après trois échecs, soit une trentaine de secondes, le conteneur est tué, à 34 %. Il recommence, neuf fois. Indices, deux parmi : `failed liveness probe, will be restarted` ; le chemin `/pret` ; le journal coupé après 30 secondes par un SIGTERM ; le code 143, qui veut dire « arrêté par SIGTERM ». Contre la mémoire : `Reason: Error` et non `OOMKilled`, dont le code serait 137. **Mais attention** : 4,1 Go à charger pour une limite de 512 Mio. Ce sera la panne **suivante**, si l'index est mis en mémoire. Un demi-point de bonus, dans la limite des trois points, à qui le remarque.
3. (1 point) Une `startupProbe` sur `/pret`. À 34 % en 27 secondes, il faut environ 80 secondes : prévoir au moins 160, par exemple `periodSeconds: 5`, `failureThreshold: 36`. La sonde de vie sur une route qui ne dépend de rien. Vérifier la limite de mémoire.

Augmenter seulement `failureThreshold` de la sonde de vie : la moitié des points. Le démarrage passe, mais un vrai blocage serait vu bien trop tard.

# Conception

Un exemple. Deux personnes : la **simplicité** est la première exigence.

| Sujet | Proposition |
|----|----------|
| Orchestrateur | K3s, un seul nœud de contrôle, assumé ; ou Compose et un second serveur prêt. Les deux sont défendables. Trois nœuds de contrôle sur trois machines aussi, si l'équipe sait les tenir |
| Répartition | une copie du modèle par carte ; API sur les deux serveurs ordinaires ; base sur l'un, réplique sur l'autre |
| Montée du modèle | une carte à la fois : `maxUnavailable: 1`, `maxSurge: 0`. Service ralenti, pas coupé. Vingt comptes rendus de référence rejoués avant la seconde |
| Sauvegardes | archivage continu de la base, ou une copie toutes les 10 minutes, chiffrée, **hors** de la salle ; relue automatiquement |
| Exercice | une fois par trimestre, chronométré, par la personne qui n'a **pas** écrit le plan |
| Réseau | tout fermé, aucune sortie : des données de santé |

**Ce que l'on ne promet pas** : pas de service si le serveur des cartes brûle, sauf à acheter une seconde machine. Les quatre heures supposent un matériel de remplacement et une personne joignable. La nuit et le week-end, à deux, cela se discute **avant**. Et il faut un mode sans assistant : le compte rendu complet reste lisible.

- Une architecture proportionnée à deux personnes : 1 point.
- Une montée de version qui tient compte des deux cartes : 0,5 point.
- Une sauvegarde plus fréquente que 15 minutes, hors du site, et relue : 0,75 point.
- Un exercice, et une limite dite honnêtement : 0,75 point.
