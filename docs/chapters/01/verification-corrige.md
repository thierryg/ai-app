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
| 1 | B | A : aucun noyau séparé. C : l'espace de noms des PID masque les autres processus. D : le conteneur a sa propre racine. |
| 2 | C | A versionne, B sert à écrire, D transmet la configuration. |
| 3 | C | La couche modifiable disparaît avec le conteneur. Aucune copie automatique n'existe. |
| 4 | B | A et C désignent le conteneur lui-même. D est une adresse d'écoute, pas une destination. |
| 5 | C | Une commande introuvable donne 127, un arrêt normal 0. Un port occupé empêche le démarrage. |
| 6 | D | Toutes les étiquettes peuvent être déplacées vers un autre contenu. |

# Questions ouvertes

**7.** Docker réutilise une couche tant que rien n'a changé jusqu'à elle (1 point). En copiant les dépendances avant le code, une modification du code ne provoque pas leur réinstallation (1 point).

**8.** Non : la clé reste dans l'historique (0,5 point). Il faut la révoquer et en créer une nouvelle (1 point), puis empêcher la récidive avec `.gitignore` et un contrôle automatique (0,5 point). Réécrire l'historique est utile, mais ne remplace pas la révocation.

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

**10.** Cause : la variable `JETON_SERVICE` est vide, le programme refuse de démarrer et la politique `always` le relance (1 point). Correction : fournir la variable, puis recréer le service (1 point). Prévention : `${JETON_SERVICE:?…}` dans Compose, ou un diagnostic avant déploiement (1 point).

Une réponse qui propose seulement de retirer `restart: always` obtient 0 pour la correction : le service resterait arrêté.

# Conception

**11.** Éléments attendus, 1 point pour deux éléments, 2 points au plus :

- Dockerfile et `compose.yaml` versionnés, avec images figées ;
- `.env.example` versionné et `.env` ignoré ;
- fichiers de verrouillage `uv.lock` et `Cargo.lock` ;
- script de diagnostic, lancé aussi en intégration continue ;
- serveur factice pour les tests, modèle réel à part.

Le dernier point est accordé pour un inconvénient pertinent : espace disque, temps de première construction, ou mise à jour régulière des versions figées.
