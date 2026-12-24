# Interprétation de l'énoncé

On demande un outil qui répond « oui », « non » ou « je ne sais pas », avec une preuve. Trois pièges sont dans le contrat : une panne ne doit jamais ressembler à un score, un cas critique passe avant la moyenne, et des cas du même document ne comptent pas pour autant de preuves.

# Démarche

1. `present` d'abord, avec onze exemples. Toute la suite en dépend.
2. `jouer`, sans juge, sur les réponses rejouées.
3. Les appels d'outils.
4. `decider`, vérifié à la main sur 40 cas.
5. Le juge et son cache, puis `etalonner`.
6. Pour finir : jouer une version contre elle-même. L'écart doit être nul. Sinon, l'outil est faux.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Des tests `pytest` avec un seuil par cas | familier | aucune comparaison entre versions |
| Un service d'évaluation hébergé | interface, historique | vos données partent, un abonnement |
| Une bibliothèque d'évaluation | métriques prêtes | liée à un langage |
| **Une commande, un contrat HTTP** | évalue n'importe quelle application, tourne partout | à maintenir soi-même |

# Architecture retenue

La quatrième. Trois commandes séparées, reliées par des fichiers. `jouer` coûte cher et dépend du réseau ; `decider` est instantané et se rejoue. On peut donc changer la marge sans payer une seconde fois.

# Implémentation

## Le mot entier

```{include="examples/21/solution/python3/barriere.py" lignes="55-64"}
```

La boucle repart un caractère plus loin. Dans « 140 ou 14 », la première rencontre est un faux ami, la seconde est la bonne.

**Une limite, assumée** : « deux jours » est trouvé dans « vingt-deux jours ». Le trait d'union n'est pas une lettre. Refuser les traits d'union casserait « port-443 ». Dans ce cas, écrivez une forme plus longue.

## Les règles avant le juge

```{include="examples/21/solution/python3/barriere.py" lignes="121-126"}
```

## Le juge

```{include="examples/21/solution/python3/barriere.py" lignes="82-102"}
```

L'empreinte contient le modèle, la consigne et le texte complet. Changer un seul des trois demande un nouvel avis.

## La décision

```{include="examples/21/solution/python3/barriere.py" lignes="194-199"}
```

**Erreurs fréquentes.** Toutes ont été introduites exprès dans notre solution, pour vérifier que les tests les voient.

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|---------|-----------|
| Chercher un morceau de mot | `01_contient_un_mot_entier` |
| Compter un argument en trop comme une faute | `03_appels_d_outils` |
| Réessayer une demande refusée (400) | `05_panne_passagere_puis_definitive` |
| Appeler le juge pour rien | `07_les_regles_avant_le_juge` |
| Ne neutraliser que la première balise | `08_ce_que_recoit_le_juge` |
| Garder un avis illisible en cache | `09_juge_illisible` |
| Oublier le modèle dans l'empreinte | `10_cache` |
| Comparer la moyenne à la marge | `11_intervalle_a_la_main` |
| Accepter douze cas identiques | `13_trop_peu_de_cas` |
| Ignorer les groupes | `14_cas_groupes` |
| Laisser la moyenne racheter un cas critique | `15_un_cas_critique_suffit` |

# Différences entre langages

**Rust : le contrat est dans les types.** Chaque type de vérification porte ses propres champs. Un type inconnu, ou un champ oublié, est refusé à la lecture, sans une ligne de contrôle.

```{include="examples/21/solution/rust/src/main.rs" lignes="37-44"}
```

**Go : « absent » et « vide ».** Une réponse vide est une mauvaise réponse. Une réponse absente est une panne. Un pointeur les distingue. Et `new(expression)`, apparu avec Go 1.26, évite une variable intermédiaire pour écrire `null` ou un nombre.

**Node.js : égal, mais pas identique.** Deux objets de même contenu ne sont pas `===`. `isDeepStrictEqual` compare les arguments d'un outil en profondeur, et distingue `5` de `"5"`.

**Python : `True == 1`.** La comparaison d'arguments accepte `true` pour `1`. Si votre outil a de tels arguments, comparez aussi les types.

**C++23 : un conteneur trié fait le travail.** `std::map` parcourt ses clés dans l'ordre. Les listes de cas critiques et de segments sortent triées, sans appel à `sort`.

**C : trier, puis additionner.** Il n'y a pas de dictionnaire. Les lignes sont triées par groupe, et une somme se termine quand le groupe change :

```{include="examples/21/solution/c/barriere.c" lignes="565-579"}
```

**Les accents.** Python, Go, Rust et Node.js voient des caractères. C et C++ voient des octets : « é » en occupe deux. Une petite table suffit pour le français. Pour d'autres langues, prenez ICU.

# Tests et résultats

Les 19 tests communs passent dans les six langages. C et C++ sont vérifiés par AddressSanitizer et UBSan. Seize fautes ont été introduites une à une dans la version Python. Le premier jeu de tests en voyait quinze ; la seizième, la balise fermée deux fois, a donné un test plus sévère.

**Avec la vraie application :**

| Comparaison | Écart de l'agent | Décision |
|------|-----|--------|
| v1 contre elle-même | 0 | documents acceptés ; agent refusé, un cas critique échoue déjà |
| v2 contre v1 | 0, de −20,7 à +20,7 | refusée : cas critique |
| v2 contre v3 | −13,3, de −27,0 à +0,4 | refusée : cas critique, et « réparation en chaîne » en baisse |

La dernière ligne montre l'intérêt des segments : l'écart global n'est pas significatif, celui d'un segment l'est.

# Améliorations possibles

- Jouer plusieurs cas en même temps, comme au chapitre 07.
- Avec moins de trente groupes, remplacer 1,96 par une valeur de Student : l'intervalle s'élargit.
- Tenir compte du nombre de segments. À 5 % de risque chacun, vingt segments donnent souvent une fausse alerte.
- Garder les relevés avec la version, et tracer le score dans le temps (chapitre 28).
