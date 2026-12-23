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
| 1 | B | A : aucun noyau séparé. C : l'espace de noms des PID masque les autres processus. D : le conteneur a sa propre racine. |
| 2 | C | A versionne, B sert à écrire, D transmet la configuration. |
| 3 | C | La couche modifiable disparaît avec le conteneur. Aucune copie automatique n'existe. |
| 4 | B | A et C désignent le conteneur lui-même. D est une adresse d'écoute, pas une destination. |
| 5 | C | Une commande introuvable donne 127, un arrêt normal 0. Un port occupé empêche le démarrage. |
| 6 | D | Toutes les étiquettes peuvent être déplacées vers un autre contenu. |
| 7 | B | A, C et D n'interviennent pas dans l'arrêt. L'option `--init` règle le problème. |
| 8 | A | B donne 137, C donne 125, D donne 143 ou 137. |
| 9 | C | A est trop court un jour, trop long les autres. B retire l'information. D ne survit pas au premier absent. |
| 10 | B | A et C publient les secrets. D laisse la personne suivante deviner les variables. |

# Questions ouvertes

**11.** Docker réutilise une couche tant que rien n'a changé jusqu'à elle (1 point). En copiant les dépendances avant le code, une modification du code ne provoque pas leur réinstallation (1 point).

**12.** Non : la clé reste dans l'historique (0,5 point). Il faut la révoquer et en créer une nouvelle (1 point), puis empêcher la récidive avec `.gitignore` et un contrôle automatique (0,5 point). Réécrire l'historique est utile, mais ne remplace pas la révocation.

**13.** Le modèle a dépensé tous ses jetons à réfléchir, avant d'écrire la réponse (0,5 point). Réduire l'effort de raisonnement, ou augmenter la limite de jetons (0,5 point).

**14.** Noyau partagé ou non, démarrage en fraction de seconde ou en dizaines de secondes, isolation plus ou moins forte (0,5 point). Conséquence : un conteneur Linux exige un noyau Linux, ou une faille du noyau concerne tous les conteneurs (0,5 point).

# Exercice de code

```{include="examples/01/solution/diagnostic/diagnostic.py" lignes="79-86"}
```

| Critère | Points |
|--------------|------|
| Tentative réelle de `bind` ou de connexion | 1,5 |
| Erreur traitée, aucun arrêt du programme | 1 |
| Prise réseau toujours fermée | 1 |
| Résultat clair | 0,5 |

Accepter une tentative de connexion au lieu d'un `bind`. Faire remarquer la limite commune : le port peut être pris juste après le contrôle.

# Diagnostic

**16.** Cause : la variable `JETON_SERVICE` est vide, le programme refuse de démarrer et la politique `always` le relance (1 point). Correction : fournir la variable, puis recréer le service (1 point). Prévention : `${JETON_SERVICE:?…}` dans Compose, ou un diagnostic avant déploiement (1 point).

Une réponse qui propose seulement de retirer `restart: always` obtient 0 pour la correction : le service resterait arrêté.

# Conception

**17.** Éléments attendus, 1 point pour deux éléments, 2 points au plus :

- Dockerfile et `compose.yaml` versionnés, avec images figées ;
- `.env.example` versionné et `.env` ignoré ;
- fichiers de verrouillage `uv.lock` et `Cargo.lock` ;
- script de diagnostic, lancé aussi en intégration continue ;
- serveur factice pour les tests, modèle réel à part.

Le dernier point est accordé pour un inconvénient pertinent : espace disque, temps de première construction, ou mise à jour régulière des versions figées.
