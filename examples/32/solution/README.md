# Interprétation de l'énoncé

On demande un assistant vocal. Le vrai problème n'est ni la voix ni le modèle : c'est **le tour de parole**. Les trois plaintes de l'essai (lent, bavard, il se coupe lui-même) viennent toutes de là. D'où l'idée de sortir cette décision des modèles, et d'en faire un programme que l'on teste sans micro.

# Démarche

1. Une grille des événements et des états, sur papier.
2. Le micro seul : `ecouter`, `transcrire`, `ignorer`.
3. Les filtres sur la transcription, puis `demander`.
4. Le découpage en phrases, avec des jetons coupés n'importe où.
5. La lecture : `latence`, puis `fini`.
6. L'interruption, en dernier. Elle touche à tout.
7. Les vrais modèles, quand les tests passent.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Tout dans une boucle : j'écoute, je réponds, j'écoute | vingt lignes | impossible à interrompre |
| Un fil d'exécution par étape, avec des variables partagées | réagit vite | des pannes rares, impossibles à rejouer |
| **Un meneur sans modèle, événements et ordres** | chaque conversation se rejoue à l'identique | il faut écrire le contrat d'abord |
| Un cadre tout prêt (Pipecat, LiveKit Agents) | téléphone, transport, reprises déjà faits | un cadre à apprendre ; les mêmes choix à régler |

En production, la quatrième est raisonnable. Mais vous réglerez alors `silence_ms` et `coupure_ms` sous d'autres noms, et vous saurez ce qu'ils font.

# Architecture retenue

Un seul tour à la fois, ou aucun. Quand il est coupé, il disparaît, et ses événements en retard ne trouvent plus personne :

```{include="examples/32/solution/python3/meneur.py" lignes="227-228"}
```

C'est ce qui évite le défaut le plus courant : une phrase de la réponse d'avant, prononcée au milieu de la nouvelle.

# Implémentation

| Point délicat | Choix |
|-----|------------|
| Fin de parole | la dernière trame de voix, pas le moment où l'on s'en aperçoit ; sinon le son envoyé contient 600 ms de silence |
| `coupure_ms` et `parole_min_ms` | contrôlés au démarrage : mal réglés ensemble, plus personne ne parle |
| Transcription en retard | elle rejoint la question suivante : la personne avait commencé à parler |
| Mémoire bornée | elle commence toujours par une question ; certains modèles refusent l'inverse |
| Réponse vide | phrase de secours : le silence est la pire des réponses |
| Durée nulle | refusée : une division par zéro attend sinon la première interruption |

# Différences entre langages

| Langage | À remarquer |
|---|------------|
| Python | `bool` est un `int` : `true` vaudrait le tour 1 ; `type(v) is int` l'écarte |
| Node.js | un seul type de nombre ; `Number.isSafeInteger` remplace le contrôle d'entier |
| Go | un champ du mauvais type laisse un **zéro**, qui a l'air juste : on lit d'abord un objet libre, puis champ par champ |
| Rust | un `Option<Tour>` dit « aucun tour » ; le compilateur oblige à y penser partout |
| C++23 | `std::optional` joue ce rôle ; on parcourt des octets, et les blancs sont listés, pas demandés à `isspace` |
| C | une phrase est un tableau d'adresses à libérer ; AddressSanitizer a signalé chaque oubli |

Tous coupent les mots sur les mêmes quatre blancs. Python, laissé libre, couperait aussi sur l'espace insécable : « 20 h 14 » compterait trois mots dans un langage, et un seul dans un autre.

# Tests et résultats

Cinquante et un tests communs passent dans les six langages. Nous avons semé 98 défauts dans la version Python : 95 sont vus, et les 3 autres ne changent rien au comportement.

La conversation réelle, avec ses durées, est dans le cours, « Ce que nous avons mesuré ».

# Améliorations possibles

- Un silence attendu plus long quand la phrase est clairement inachevée (« je voudrais… »).
- Une annulation d'écho : la vraie, qui retire du micro ce que joue le haut-parleur.
- Un petit mot d'attente (« je regarde ») si le modèle dépasse une seconde.
- Mesurer les interruptions par personne : des gens qui coupent souvent sont des gens que l'on fait attendre.
