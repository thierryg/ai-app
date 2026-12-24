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
| 1 | C | Les trois autres servent encore à la mission suivante. |
| 2 | A | C'est un événement daté, pas une vérité ni une méthode. |
| 3 | B | Un poids ou un vecteur ne dit pas quand la relation est vraie. |
| 4 | D | Le modèle ne garde rien entre deux appels. |
| 5 | C | Seul l'outil, ou l'état du monde, peut le dire. |
| 6 | A | Une clé nouvelle ferait une seconde action. |
| 7 | B | Aucun des deux faits n'a remplacé l'autre. |
| 8 | D | Les trois autres causes existeraient aussi aux heures creuses. |
| 9 | A | Les octets, les sauvegardes et les tiers demandent d'autres gestes. |
| 10 | C | Une étoile laisse deviner. Un modèle ne prouve rien. |

# Questions ouvertes

**11.** 0,5 point par ligne. Numéro d'étape : état, jusqu'à la fin de la mission. Langue : mémoire, tant que la personne utilise le service. Journal : contexte, le temps d'un appel ; ou état, si la mission doit survivre à une coupure.

**12.** 0,5 point par étape juste. La question entre dans le programme. Le programme lit la base, avec l'identité et la date, puis compose le contexte. Le modèle répond, sans rien garder. Le programme décide alors ce qu'il écrit dans la base.

**13.** Trouver dans quel intervalle tombe une date est un calcul, que les petits modèles font mal (0,5 point). La dernière valeur lue attire la réponse (0,5 point). Le programme lit la date dans la question, filtre les faits vrais ce jour-là, et n'envoie que ceux-là (0,5 point).

**14.** 0,75 point par idée, deux parmi : consulter la liste des paiements avant de recommencer, avec une référence unique dans le libellé ; mettre l'étape en attente et demander à une personne ; placer un service intermédiaire qui, lui, enregistre les clés.

# Exercice de code

**15.** Une solution :

```python
class Faits:
    def __init__(self):
        self.lignes = []                       # [qui, sujet, valeur, debut, fin]

    def retenir(self, qui, sujet, valeur, jour):
        for ligne in self.lignes:
            if ligne[:2] == [qui, sujet] and ligne[4] is None:
                if ligne[2] == valeur:
                    return
                ligne[4] = jour
        self.lignes.append([qui, sujet, valeur, jour, None])

    def le(self, qui, sujet, jour):
        for q, s, valeur, debut, fin in self.lignes:
            if (q, s) == (qui, sujet) and debut <= jour and (fin is None or jour < fin):
                return valeur
        return None

    def effacer(self, qui):
        avant = len(self.lignes)
        self.lignes = [ligne for ligne in self.lignes if ligne[0] != qui]
        return avant - len(self.lignes)
```

| Critère | Points |
|------------|--|
| L'ancien fait est fermé, pas détruit | 1 |
| Redire la même valeur ne change rien | 0,5 |
| Bornes justes : le jour du changement donne la nouvelle valeur | 1 |
| La personne est contrôlée partout, par égalité | 1 |
| `effacer` rend le bon compte et laisse les autres | 0,5 |

# Diagnostic

**16.** 0,75 point par élément.

- **Cause** : le cache des réponses a pour clé la question seule. Il manque la personne.
- **Indices** : `cache=present` pour Bob, avec la même clé qu'Alice ; `faits=0`, et pourtant un serveur est nommé.
- **Ce n'est pas l'incident du chapitre** : cinq minutes séparent les deux demandes. Aucune simultanéité n'est nécessaire. Un test à un seul client à la fois, avec deux personnes, aurait suffi.
- **Correction** : la personne dans la clé, et la version de ses faits, sinon elle lira une réponse périmée. **Contrôle** : chaque réponse en cache porte son propriétaire, comparé au demandeur avant l'envoi. Et l'effacement doit vider ce cache aussi.

# Conception

**17.** 0,5 point par élément.

- **Garder** : jours et heures préférés, moyen de contact. **Refuser** : motif de la visite, symptômes, traitement. Ce sont des données de santé, et l'assistant n'en a pas besoin.
- **Durées** : préférences effacées après un temps sans rendez-vous, conversations après quelques semaines, par un programme automatique.
- **Lecture** : le patient et le secrétariat, chacun avec son identité. Chaque lecture est journalisée, sans le contenu.
- **Voir et corriger** : une page qui liste tout ce qui est retenu. La parole du patient l'emporte.
- **Effacer** : messages, faits, caches, résumés, index, journaux, fournisseur du modèle. Sauvegardes : durée courte, et liste des effacements rejouée après restauration.
- **Preuve** : recherche dans les fichiers, avec un compte rendu daté qui ne contient pas les données effacées.

Une réponse qui note le motif de la visite « pour mieux aider » perd 1 point.
