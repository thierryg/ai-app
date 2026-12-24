# Interprétation de l'énoncé

On ne demande pas « d'ajouter des traces ». On demande un agent qui **répond toujours**, et qui en plus raconte. Trois pièges : le double compte des jetons, les données personnelles rendues par un outil, et un collecteur en panne qui ralentit tout le monde.

# Démarche

1. L'agent du chapitre 13, réduit, sans aucune mesure.
2. La classe `Span` : un début, une durée, un parent.
3. Les trois sortes de spans, puis `traceparent` vers le modèle et les outils.
4. Le format OTLP, vérifié avec un vrai collecteur.
5. Compteurs, histogrammes, journal.
6. L'envoi en panne : on garde, on borne, on compte les pertes.
7. Le tri à la fin, et le masque, en dernier.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Bibliothèque d'instrumentation automatique | aucune ligne à écrire | ne connaît ni votre coût, ni vos missions |
| SDK OpenTelemetry | complet, entretenu | une dépendance lourde ; inégale selon les langages |
| Une gateway qui mesure | un seul endroit | elle voit les appels, pas les missions |
| **OTLP écrit à la main** | on comprend tout, six langages | à maintenir |

# Architecture retenue

La quatrième, **pour apprendre**. En production, prenez le SDK officiel, et ajoutez vos propres spans pour ce qu'il ignore : la mission, son issue, son coût. Le contrat reste le même : les noms, et `/v1/traces`.

# Implémentation

## Un span, deux horloges

```{include="examples/22/solution/python3/agent.py" lignes="62-72"}
```

L'horloge murale donne la date, et peut reculer. L'horloge monotone donne la durée. On lit la première **une fois**, au début. Notre première version Node.js lisait l'heure en millisecondes, à la fin de chaque span : des enfants finissaient après leur parent.

## Les jetons déjà payés

```{include="examples/22/solution/python3/agent.py" lignes="212-222"}
```

Le bloc `finally` compte aussi l'appel qui a échoué. Le fournisseur, lui, le facturera. Si le décompte manque, rien n'est écrit : « inconnu » n'est pas zéro.

## Garder, dans une limite

```{include="examples/22/solution/python3/agent.py" lignes="100-106"}
```

## Trier à la fin

```{include="examples/22/solution/python3/agent.py" lignes="298-299"}
```

**Erreurs fréquentes.** Dix-huit fautes ont été introduites une à une dans la version Python. Notre premier jeu de tests en laissait passer trois.

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|---------|-----------|
| Compter le cache deux fois | `01_la_reponse_connait_sa_trace_et_son_cout` |
| Prendre l'étape précédente pour parent | `02_l_arbre_des_spans` |
| Oublier `traceparent` vers l'outil | `04_le_contexte_voyage` |
| Suivre un numéro fait de zéros | `05_un_contexte_invalide_est_ignore` |
| Nom inventé ou conversation en étiquette | `12_aucune_etiquette_sans_limite` |
| Enregistrer le contenu par défaut | `13_aucun_contenu_par_defaut` |
| Masquer la question, pas le résultat de l'outil | `14_contenu_masque_sur_demande` |
| Envoyer avant de répondre | `16_collecteur_muet` |
| Vider la file malgré l'échec | `17_une_panne_du_collecteur_se_rattrape` |
| Échantillonner les échecs | `19_le_tirage_epargne_les_echecs_et_les_lenteurs` |
| Tirer au sort au lieu de lire le numéro | `20_le_tirage_suit_la_trace` |
| Oublier l'identité de l'instance | `21_deux_agents_ne_se_melangent_pas` |

Les deux lignes « résultat de l'outil » et « envoyer avant de répondre » ont donné des tests plus sévères. La dix-huitième faute reste invisible : une mesure **exactement** égale à la borne d'une case, rangée du mauvais côté. De l'extérieur, on ne sait pas la provoquer.

# Différences entre langages

**Rust : le compilateur connaît les propriétaires.** Un span appartient à la mission, puis à la file d'envoi. Le déplacement est écrit dans les types : impossible de l'utiliser après l'avoir envoyé.

**Go : une erreur est une valeur.** `defer` joue le rôle de `finally` : le span se ferme, quelle que soit la sortie de la fonction. Le délai de deux secondes est une propriété du client HTTP.

**Node.js : un seul type de nombre.** `2.0` et `2` sont identiques. Or OTLP distingue `intValue` et `doubleValue`. Une petite classe `Decimal` marque les nombres à virgule.

**C : même problème, autre remède.** cJSON n'a qu'un type de nombre. Un suffixe interne « ! » marque les décimaux dans nos noms d'attributs. Et le masque s'écrit à la main : les expressions POSIX, comme celles de Go, ne savent pas dire « non précédé d'un chiffre ».

**C, le bogue qui a coûté le plus cher.** Un pointeur vers un span, gardé pendant que le tableau grandit :

```c
struct span *parent = &m->spans[0];
ouvrir(m, "chat", …);        /* realloc : le tableau a peut-être déménagé */
parent->fin = maintenant();  /* écriture dans une mémoire rendue */
```

AddressSanitizer l'a trouvé au premier essai. Le remède : garder le **numéro** du span, pas son adresse.

**C++23 : une surprise de la bibliothèque JSON.** Parcourir une valeur simple, comme un texte, rend cette valeur elle-même. Notre masque récursif ne s'arrêtait plus. Il faut tester la nature de la valeur avant de descendre.

# Tests et résultats

Les 23 tests communs passent dans les six langages, C et C++ sous AddressSanitizer et UBSan. Un faux collecteur vérifie la forme de chaque envoi : un entier qui n'est pas du texte, ou un attribut en double, fait échouer le test.

**Avec le vrai modèle**, vingt-quatre missions ont toutes abouti. Elles ont servi à l'enquête du cours. **Avec la vraie plateforme**, la version Python a été vérifiée dans Tempo, Prometheus, Loki et Langfuse. Les cinq autres ne l'ont été que par les tests communs.

Le tri, sur soixante missions simulées avec un outil arrêté une fois sur cinq : `ECHANTILLON=0.05` garde 11 traces, dont les 8 échecs, tous.

# Améliorations possibles

- Remplacer l'envoi maison par le SDK officiel, sans changer un seul test.
- Grouper les missions dans un même envoi quand le trafic monte.
- Écrire la file sur disque, pour survivre à un redémarrage.
- Ajouter la version de la consigne et celle de l'application à chaque trace.
- Noter un échantillon de missions avec la barrière du chapitre 21, et publier ce score comme une métrique.
