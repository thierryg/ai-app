# Barème

| Partie | Points |
|------------|------|
| QCM, 10 × 0,4 | 4 |
| Questions ouvertes | 6 |
| Exercice de code | 4 |
| Diagnostic | 3 |
| Conception | 3 |
| **Total** | **20** |

# QCM

| Question | Réponse | Pourquoi les autres sont fausses |
|----|----|------------------|
| 1 | B | A se déplace. C n'a pas été testée. D est du code, pas l'objet contrôlé. |
| 2 | C | A relève d'AgentOps, B de LLMOps, D de MLOps : l'IA y est l'objet surveillé. |
| 3 | B | A et B partent ensemble : max(4, 3) + 2 = 6. D additionne tout. |
| 4 | B | 2 000 000 × 0,001 = 2 000. |
| 5 | D | Seul un agent agit sur le monde. Remettre l'ancienne version ne rappelle pas un courriel. |
| 6 | C | Un défaut de 1 % passe inaperçu 82 fois sur 100 avec 20 requêtes. Mais un défaut de 50 % aurait été vu. |
| 7 | B | A et C sont sans rapport. D : l'inventaire dit ce que l'image contient, la signature dit d'où elle vient. |
| 8 | C | A et B mesurent le débit. D n'est pas une mesure DORA. |
| 9 | A | B et C annulent la garantie. D ne change rien : la signature manque toujours. |
| 10 | D | A vide l'objectif de son sens. B aggrave la panne. C ignore la règle décidée avant l'incident. |

# Questions ouvertes

**11.** Livraison continue : chaque version acceptée *peut* partir, un humain décide du moment. Déploiement continu : elle part seule (1 point). Exemples recevables : obligation de validation, communication commerciale à synchroniser, contrôles automatiques encore insuffisants (1 point).

**12.** La signature signifie alors « cette image a passé tous les contrôles », et la production peut s'y fier (1 point). Posée après la construction, elle prouverait seulement l'origine : une image défectueuse serait signée elle aussi (1 point).

**13.** Chaque livraison est plus petite (0,5 point). Un petit changement se comprend, se teste et s'annule plus facilement (0,5 point).

**14.** Exemple : une colonne supprimée, ou un courriel envoyé (0,5 point). Précaution : migration en plusieurs étapes compatibles avec les deux versions, sauvegarde, ou validation avant l'action (0,5 point).

# Exercice de code

```python
def ordre(taches):
    faites, vagues = set(), []
    while len(faites) < len(taches):
        vague = sorted(t for t, b in taches.items() if t not in faites and set(b) <= faites)
        if not vague:
            raise ValueError("cycle ou tâche inconnue")
        vagues.append(vague)
        faites.update(vague)
    return vagues
```

| Critère | Points |
|--------------|------|
| Une tâche part seulement quand tous ses besoins sont faits | 1 |
| Les tâches indépendantes sont dans la même vague | 1 |
| Le cycle est détecté, sans boucle infinie | 1 |
| Le résultat est trié, et l'entrée vide renvoie une liste vide | 1 |

# Diagnostic

**16.** L'échec est reproductible : ce n'est pas un test instable. À 23 h en temps universel, il est déjà 1 h du matin le 1^er^ avril à Paris. Le code utilise le fuseau de la machine : le défaut est dans le **code** (1 point). Expérience : lancer le test sur le poste avec `TZ=UTC`, il doit échouer (1 point). Correction : écrire le fuseau dans le programme, et non dans le pipeline (1 point). Accepter « environnement » seulement si la correction déclare le fuseau comme une configuration obligatoire, vérifiée au démarrage.

# Conception

**17.** Réponse attendue, 1 point par ligne :

- ajouter `question` sans toucher à `texte`, puis livrer un code qui écrit dans les deux et lit `texte` ;
- recopier les anciennes lignes, puis livrer un code qui lit `question` et écrit toujours dans les deux ;
- cesser d'écrire dans `texte`, puis la supprimer plus tard. Le retour arrière d'une version reste possible à chaque étape, **sauf après la suppression**.
