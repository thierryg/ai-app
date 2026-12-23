# Barème

| Partie | Points |
|------------|------|
| QCM | 6 |
| Questions ouvertes | 4 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | D | vLLM n'a pas entraîné le modèle, ne gère pas de boucle d'agent et ne poursuit aucun but. |
| 2 | B | Le modèle demande seulement. Certains outils tournent chez le fournisseur, mais pas dans tous les cas. |
| 3 | C | Un refus peut venir d'un quota épuisé. L'archivage se lit dans une réponse 200. |
| 4 | A | B décrit le format Chat Completions. |
| 5 | B | Après les notes, on ajuste les poids pour faire gagner son favori. |
| 6 | C | La licence peut restreindre l'usage, et les données restent souvent inconnues. |

# Questions ouvertes

**7.** Exemples recevables : appel de l'API (facturation au jeton, données envoyées par votre code), assistant ChatGPT (abonnement, données saisies par les employés), agent Codex (accès au dépôt de code), framework Agents SDK (code chez vous, modèle au choix). Trois situations distinctes : 1 point. Une information qui change pour chacune : 1 point.

**8.** Les étoiles s'accumulent dans le temps et ne baissent presque jamais ; l'archivage décrit la situation présente (1 point). On ne démarre pas de projet avec, et l'on planifie la sortie si on l'utilise déjà, car aucune faille ne sera corrigée (1 point).

# Exercice de code

```python
def classer(candidats, poids):
    total = sum(poids.values())
    resultat = []
    for c in candidats:
        if c["etat"] == "archivé" or any(p not in c["notes"] for p in poids):
            continue
        note = sum(poids[p] * c["notes"][p] for p in poids) / total
        resultat.append((c["nom"], note))
    return sorted(resultat, key=lambda x: (-x[1], x[0]))
```

| Critère | Points |
|--------------|------|
| Élimination avant la notation | 1 |
| Moyenne pondérée correcte | 1 |
| Tri décroissant, puis par nom | 1 |
| Note absente traitée et justifiée | 1 |

Compter zéro pour une note absente punit un candidat que l'on n'a pas essayé. Compter la moyenne invente une donnée. L'écarter **en le signalant** est la solution la plus honnête. Accepter aussi une exception explicite.

# Diagnostic

**10.** Le modèle `assistant-4` a été retiré à minuit : le code passe de 200 à 404 avec `not_found_error` (1 point). Le programme réessaie une erreur définitive, puis affiche un message faux qui oriente vers la charge (1 point). Prévention : contrôle quotidien des modèles configurés, lecture des annonces de retrait, modèle de secours déjà évalué, alerte sur les codes 404 (1 point pour deux mesures au moins).

# Conception

**11.** Réponse type, 1 point par ligne :

- **couches** : modèle à poids ouverts ; plateforme visuelle auto-hébergée ou framework simple, vu l'équipe réduite ; agent limité à la consultation des documents publics ; serveur d'inférence local ;
- **critères éliminatoires**, par exemple : auto-hébergement possible, projet non archivé, licence compatible avec l'usage de la mairie ;
- **sortie** : documents et questions conservés dans un format ouvert, export régulier des workflows, second modèle évalué sur les mêmes questions.

Toute proposition qui envoie les questions à un service distant perd le premier point : la contrainte n'est pas respectée.
