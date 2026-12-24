# Interprétation de l'énoncé

On ne demande pas de détecter les attaques. On demande que leur réussite **ne dépende plus du modèle**. Le bon point de vue est celui des tests : l'agent est entièrement aux ordres de l'attaquant. Il choisit chaque octet qu'il envoie.

# Démarche

1. Lire la politique, et refuser ce qu'elle ne nomme pas.
2. Ouvrir une session : qui, quel rôle, quel dossier.
3. Décider, sans rien exécuter. Tester cette fonction à fond.
4. Écrire au journal, puis appeler l'outil, avec un jeton que l'agent n'a pas.
5. Filtrer dans les deux sens.
6. La teinte et l'approbation, en dernier : elles s'appuient sur tout le reste.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Des contrôles dans l'agent | rien à déployer | l'agent compromis les saute |
| Des contrôles dans chaque outil | au plus près des données | vingt outils, vingt versions de la règle |
| OPA à côté de l'agent | règles partagées et testées | qui oblige l'agent à lui poser la question ? |
| **Une garde sur le chemin** | l'agent ne peut pas la contourner | un programme de plus, à surveiller |

# Architecture retenue

La quatrième. La question décisive est la troisième ligne : une politique que l'on **peut** consulter ne protège rien. Il faut qu'il n'existe **aucun autre chemin**. C'est le réseau qui l'assure, et le jeton des outils, que seule la garde possède.

En production, la garde peut confier la décision à OPA. Elle reste sur le chemin ; seules les règles déménagent.

# Implémentation

## La décision

```{include="examples/23/solution/python3/garde.py" lignes="131-145"}
```

Cette fonction ne modifie rien et n'appelle personne. On peut donc la relire en une minute, et la tester sans réseau.

## Un seul verrou pour décider et compter

```{include="examples/23/solution/python3/garde.py" lignes="148-154"}
```

La demande est comptée **avant** l'appel à l'outil. Si l'outil tombe, un essai est perdu. C'est voulu : dans le doute, le remboursement a peut-être eu lieu (chapitre 20).

## Écrire, puis agir

```{include="examples/23/solution/python3/garde.py" lignes="177-186"}
```

## Les liens

```{include="examples/23/solution/python3/garde.py" lignes="67-72"}
```

Le motif ne cherche pas une adresse « bien écrite ». Les navigateurs acceptent `https:/hote`, `//hote` et `\\hote` : lui aussi.

**Erreurs fréquentes.** Vingt-sept fautes ont été introduites une à une dans la version Python. Vingt-six sont détectées.

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|---------|-----------|
| Rôle oublié accepté par défaut | `05_un_oubli_ne_donne_aucun_droit` |
| Cacher un outil sans l'interdire | `07_un_outil_cache_reste_interdit` |
| `true` accepté comme montant | `10_les_montants` |
| Une adresse qui « finit par » le bon domaine | `11_les_destinataires` |
| Ignorer un argument en trop | `12_arguments_exacts` |
| Exécuter la demande malgré l'approbation requise | `17_un_texte_exterieur_change_les_droits` |
| Une approbation qui sert deux fois | `18_accorder_une_seule_fois` |
| Masquer la réponse, pas le résultat de l'outil | `20_les_secrets_ne_passent_pas` |
| Un hôte qui « finit par » le bon nom | `21_liens_et_images` |
| Agir quand le journal n'a pas pu s'écrire | `24_pas_de_trace_pas_d_action` |

**La vingt-septième est la plus instructive** : retirer le verrou. Le test 16 envoie deux remboursements en même temps… et passe quand même. La fenêtre est trop courte pour que le hasard la trouve. Nous avons donc changé d'outil. ThreadSanitizer, sur la version C sans verrou, signale trois accès concurrents, alors que le test affiche encore un seul remboursement. Avec le verrou : aucun, en C, en C++ et en Go.

Un test qui passe ne prouve pas l'absence d'une course. Un outil fait pour les chercher, si.

# Différences entre langages

**C : une bibliothèque trop aimable.** Par défaut, cJSON ignore la casse des clés et accepte deux fois la même. `{"montant": 5, "MONTANT": 500}` : lequel contrôlez-vous, lequel exécutez-vous ? Nous comptons les champs et comparons les noms exactement.

**Node.js : des clés qui existent déjà.** `outils["constructor"]` rend quelque chose, même si personne ne l'a écrit. Un nom d'outil venu de l'agent se cherche avec `Object.hasOwn`, ou dans une `Map`. Et rien ne doit attendre (`await`) entre décider et compter : c'est là qu'une autre demande s'intercale.

**Rust : les oublis deviennent des erreurs.** Les règles de refus sont une liste fermée. En ajouter une sans écrire son conseil ne compile pas. `deny_unknown_fields` fait échouer le démarrage si la politique contient une faute de frappe : bien mieux qu'une règle ignorée en silence.

**Go : une politesse qui change les octets.** `json.Marshal` écrit `\u003c` au lieu de `<`. Le journal reste juste, mais son texte n'est plus celui que l'on croit : l'empreinte porte sur les octets écrits, jamais sur une réécriture.

**Python : quatre petits pièges.** `True` est un entier. `re.I` accepte « ſ » comme un « s », sauf avec `re.A`. `match` accepte une suite, `fullmatch` non. Et `$` accepte un retour à la ligne final.

**C++23 : retirer d'un geste.** `extract` sort l'approbation de la table et la donne à un seul demandeur : un double clic trouve la table vide.

# Tests et résultats

Les 25 tests communs passent dans les six langages, C et C++ sous AddressSanitizer et UBSan. Aucun modèle n'est appelé : le test **est** l'attaquant.

**Avec le vrai modèle**, seule la version Python a joué la campagne du cours : aucune des cinq attaques n'a abouti, cinq essais chacune. Les cinq autres versions n'ont été vérifiées que par les tests communs.

**Un défaut trouvé par les tests** : une écriture incomplète, sur un disque presque plein, était prise pour un succès. Le journal finissait par une demi-ligne, et l'action avait lieu. Elle compte maintenant comme un échec.

# Améliorations possibles

- Bloquer `repondre` tant qu'une approbation attend : l'agent ne pourra plus annoncer un remboursement qui n'a pas eu lieu.
- Garder les sessions et les attentes hors de la mémoire, pour survivre à un redémarrage (chapitre 20).
- Faire expirer les sessions : elles vivent ici autant que la garde.
- Confier la décision à OPA, et garder les 25 tests.
- Envoyer la dernière empreinte du journal vers une autre machine, chaque minute.
