# Interprétation de l'énoncé

L'atelier a deux parties. La première est un **déploiement** : sa solution est dans `fil-rouge/deploiement`, et elle est relue plus bas. La seconde, le petit opérateur GitOps, est le travail personnel : six langages, 26 tests communs.

On ne demande pas de « faire marcher » la plateforme. On demande qu'elle puisse **disparaître et revenir**, sans que personne ne se souvienne de rien.

# Démarche

1. Un seul pod, à la main. Le tuer. Constater que personne ne le relance.
2. Un Deployment et un Service. Recommencer.
3. Le paquet Helm, contrôlé avant d'approcher du cluster.
4. Argo CD. À partir d'ici, `kubectl` ne sert plus qu'à **regarder**.
5. Fermer le réseau, retirer les clés inutiles, sortir le secret de Git.
6. Une version à l'essai, puis une mauvaise version.
7. Tout détruire. Chronométrer.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| `kubectl apply` depuis son poste | immédiat | rien n'empêche deux personnes de se contredire |
| La chaîne CI pousse avec Helm | un seul endroit | elle détient les clés, et ne voit pas les modifications manuelles |
| **Argo CD tire depuis Git** | aucune clé dehors, écarts corrigés | un programme puissant de plus à protéger |

# Architecture retenue

La troisième. Un fichier pour les humains (`values.yaml`), un fichier pour la machine (`versions.json`) : le programme de livraison ne peut ainsi abîmer ni les réglages, ni les commentaires.

Le secret reste hors de Git. C'est la seule chose, avec les sauvegardes, qu'il faut savoir refaire à la main : `preparer.sh`.

# Implémentation

Pour l'opérateur, une décision en cinq cas :

```{include="examples/25/solution/python3/reconcilier.py" lignes="120-133"}
```

La comparaison ne regarde que ce que **nous** demandons. Le serveur ajoute des dizaines de champs :

```{include="examples/25/solution/python3/reconcilier.py" lignes="87-93"}
```

La santé, elle, a quatre pièges, tous testés :

```{include="examples/25/solution/python3/reconcilier.py" lignes="96-103"}
```

Le plus trompeur est `observedGeneration`. Une seconde après une modification, l'état du Deployment parle encore de la version d'avant. Il est vert, et il ment.

# Différences entre langages

| Langage | À remarquer |
|----|---------------|
| Python | la référence, sans aucune bibliothèque |
| Node.js | `fetch` accepte un corps avec DELETE ; il faut toujours lire la réponse |
| Go | un tour commencé se termine : `context.WithoutCancel` ; le module officiel `client-go` serait le choix réel |
| Rust | un refus et une panne de réseau sont deux cas d'un `enum` : le compilateur oblige à traiter les deux |
| C++23 | un refus est une valeur (`std::expected`), une panne de réseau est une exception |
| C | trois fichiers ; chaque chemin d'erreur libère ce qu'il a reçu, sous AddressSanitizer |

En C, C++ et Rust, les signaux sont **bloqués**, puis attendus par `sigtimedwait`. Un gestionnaire de signal classique laisse un trou : le signal arrive juste avant la mise en sommeil, et il est perdu jusqu'au prochain tour.

# Tests et résultats

```bash
python3 scripts/tester_exemples.py --chapitre 25
```

26 tests, sur un faux serveur d'API écrit pour eux. Puis les six versions ont été lancées contre le **vrai** K3s, sur `examples/25/donnees/plateforme` : mêmes gestes, dans le même ordre. Sur 29 défauts glissés exprès dans la version Python, les tests en voient 28. Le dernier ne change rien au résultat : une condition de `sante` découle des deux autres.

Le vrai cluster a montré ce que le faux ne montrait pas : `cpu: "0.02"` est rangé sous la forme `20m`, et l'opérateur « répare » à chaque tour. Le défaut est **toujours là**, volontairement. Essayez-le, puis corrigez-le.

La livraison, sur le cluster : version 1.1.0 promue en 25 s ; version 1.2.0, qui échoue une fois sur cinq, retirée en 19 s après 4 échecs sur 20. Reconstruction complète : 151 s, puis 124 s.

# Améliorations possibles

- **Comparer deux réponses du serveur** : un `PATCH` avec `dryRun=All`, puis l'objet réel. C'est la vraie réponse au piège des quantités.
- **S'abonner** (`watch`) au lieu de relire tout à chaque tour.
- **Peser le trafic** avec la Gateway API, pour essayer sur 1 % et non sur un tiers.
- **Étendre l'essai à l'infrastructure**, avec un second cluster : c'est la leçon d'OpenAI.
- **Archiver la base en continu**, pour descendre sous la minute de perte.
