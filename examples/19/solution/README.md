# Interprétation de l'énoncé

L'énoncé demande six fois le même workflow. Ce n'est pas une punition : c'est une expérience. En gardant le contrat et les tests, tout ce qui change vient de la plateforme. La vraie question est : que devient un document quand une étape échoue ?

# Démarche

1. Le **bureau** simulé et les tests d'abord. Le bureau tombe en panne sur demande : sans cela, aucune erreur ne se teste.
2. La version en code. Elle fixe le comportement exact, en 159 lignes.
3. n8n, puis Node-RED : les deux modèles d'exécution les plus éloignés.
4. Activepieces, Langflow, Dify : chacune réutilise les fonctions de contrôle, adaptées à son langage.
5. Les mesures, puis la grille.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Tout dans un nœud « Code » | rapide à écrire | l'éditeur ne montre plus rien |
| Une case par détail | très visuel | trente cases, illisible |
| **Une case par étape du métier** | on lit le métier, on voit la panne | quelques fonctions courtes à maintenir |
| Le cœur dans un service, la plateforme aux bords | testable, transportable | un composant de plus |

# Architecture retenue

La troisième, pour comparer les plateformes. En production, nous choisirions la quatrième : le graphe LangGraph de `solution/langgraph` peut servir de cœur, appelé par n8n.

# Implémentation

## En code : la politique d'essais est une ligne

```{include="examples/19/solution/langgraph/documents.py" lignes="112-124"}
```

Quatre nœuds partagent la même politique et le même traitement d'échec. `retry_on=Passagere` est important : une réponse 404 n'est pas réessayée.

## Après le dernier essai

```{include="examples/19/solution/langgraph/documents.py" lignes="101-109"}
```

## Dans n8n : lire l'erreur avant la donnée

```{include="examples/19/workflows/n8n/decider.js" lignes="1-6"}
```

## Dans Activepieces : la corbeille n'a pas le droit de « continuer »

Toutes les étapes HTTP continuent en cas d'échec, sauf la corbeille. Son échec doit remonter jusqu'à l'expéditeur.

## Dans Langflow : trois composants

L'éditeur montre `Contrôler`, `Extraire`, `Écrire`. Chacun est une classe Python de moins de soixante lignes. `fabriquer.py` assemble l'export à partir de ces fichiers : on relit du Python, pas du JSON. Le corps d'`ecrire` refuse de mentir :

```{include="examples/19/workflows/langflow/composants/ecrire.py" lignes="48-49"}
```

## Dans Dify : un échec au code 200

Les nœuds HTTP rendent une **valeur par défaut** après trois essais : `status_code` vaut 0. Le nœud `Bilan` la reconnaît. La corbeille n'a pas de valeur par défaut : son échec donne `"status": "failed"`, avec un code HTTP 200. Le client doit lire le corps.

# Différences entre langages

Ici, les « langages » sont des plateformes. La grille à onze critères, remplie avec nos preuves :

| Critère | n8n | Node-RED | Activepieces | Langflow | Dify | LangGraph |
|-----|-----|-----|-----|-----|-----|-----|
| Architecture | serveur et base ; Redis et ouvriers en mode réparti | un processus | serveur, ouvriers, base, file | serveur et base | six services au minimum ici | votre programme |
| Facilité | bonne | moyenne : les essais se dessinent | bonne | bonne pour un LLM | bonne, installation lourde | il faut coder |
| Extensibilité | JS, Python, nœuds | JS, paquets npm | TypeScript | Python | Python, JS, greffons | Python |
| Performance, médiane | 66 ms | 90 ms | 235 ms | 115 ms | 326 ms | 11 ms |
| Débogage | données de chaque nœud, par exécution | panneau en direct, pas d'historique | entrées et sorties par étape | par composant | trace par nœud | débogueur, tests |
| Erreurs | sortie d'erreur par nœud | à construire | continuer ou arrêter | à écrire | valeur par défaut ou branche | politique et reprise |
| Sécurité | 1 faille au catalogue CISA | sans mot de passe par défaut | code non isolé dans notre réglage | 6 failles au catalogue | bac à sable séparé | celle de votre code |
| Versionnement | JSON, 688 lignes | JSON, 348 lignes | JSON, 673 lignes | JSON, 1 051 lignes, mais composants en Python | YAML, 887 lignes | git, 159 lignes |
| Déploiement | 1 image, 1,1 Go | 1 image, 0,4 Go | 1 image, 1,6 Go | 1 image, 1,8 Go | 4 images, 4 Go | 1 image, 0,2 Go |
| Maintenance | publications très fréquentes | rythme calme | rapide, encore en 0.x | rapide, correctifs urgents | rapide, beaucoup de pièces | une bibliothèque à suivre |
| Coût, mémoire en charge | 996 Mio | 143 Mio | 3 743 Mio | 1 157 Mio | 1 357 Mio | 70 Mio |

**Notre choix pour ce cas** : n8n aux bords, le graphe en code au cœur. **Le vôtre peut différer** : une équipe qui surveille des capteurs prendrait Node-RED, une équipe métier sans développeur prendrait n8n seul, avec les quinze tests.

# Tests et résultats

- Quinze tests communs, réussis par les six versions le 24 décembre 2026.
- `tester_exemples.py` lance automatiquement la version LangGraph. Les cinq plateformes demandent Docker et plusieurs gigaoctets : leurs tests se lancent à la main, comme indiqué dans `workflows/README.md`.
- Vrai modèle (Qwen3.5 4B, 4 bits), version LangGraph : 9 documents justes sur 12, deux fois de suite. La consigne cachée passe.
- Arrêt brutal pendant la lecture : document perdu dans les six cas, l'expéditeur reçoit une connexion coupée.

**Une erreur que nos tests ne voyaient pas.** Quatorze tests passaient alors que la version Activepieces perdait les documents quand la corbeille tombait. Le programme d'audit l'a trouvée. Le quinzième test est né ce jour-là.

# Améliorations possibles

- Appliquer le seuil au plus grand montant en euros écrit dans le document, et non à celui du modèle.
- Répondre 202 et traiter ensuite, avec une file durable (chapitre 20).
- Surveiller la corbeille : nombre de documents, âge du plus ancien (chapitre 22).
- Comparer les exports dans l'intégration continue avec `06_ce_qui_a_change.py`.
