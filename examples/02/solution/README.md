# Interprétation de l'énoncé

Le mot important est « partagent ». Plusieurs exécutions simultanées utilisent **un seul** disjoncteur. Un disjoncteur par thread serait plus facile à écrire, mais il faudrait que *chaque* thread subisse cinq échecs avant de s'arrêter.

Deux ambiguïtés étaient à lever :

- **Un code 400 est-il un échec pour le disjoncteur ?** Non. Le serveur a répondu correctement à une mauvaise demande. Sinon, un seul client maladroit couperait le service pour tous.
- **Une requête interrompue par l'ouverture est-elle échouée ou refusée ?** Refusée : son dernier essai n'a pas été émis.

# Démarche

1. Écrire `appeler` : un essai, un code.
2. Classer les codes : passager ou définitif.
3. Écrire la boucle de reprise, avec une attente fixe, puis dispersée.
4. Dessiner puis coder le disjoncteur, en le testant seul.
5. Ajouter la concurrence **en dernier**. Un défaut trouvé à cette étape vient alors de la synchronisation.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Tout dans une fonction | court | impossible à tester par morceaux |
| Trois composants séparés | chaque règle est testable | un peu plus de code |
| Bibliothèque de résilience | éprouvée | à choisir par langage, cache le mécanisme |
| Passerelle ou proxy | une seule configuration pour tous | un composant à exploiter (chapitre 09) |

# Architecture retenue

Trois composants séparés. En production, une bibliothèque reconnue est souvent préférable. L'avoir écrit une fois vous permet de comprendre ses réglages, et de repérer ses surprises.

# Implémentation

La boucle de reprise en Python :

```{include="examples/02/solution/python3/client.py" lignes="76-92"}
```

- **L'autorisation est demandée à chaque essai**, et pas une fois par requête. Le disjoncteur peut s'ouvrir pendant l'attente.
- **`signaler` est toujours appelé** après une autorisation. L'oublier laisserait l'essai réservé, donc le disjoncteur bloqué pour toujours.
- **Le dernier échec n'est pas suivi d'une attente**, qui ne servirait à rien.

Le cœur du problème est la réservation de l'essai. En Go :

```{include="examples/02/solution/golang/main.go" lignes="30-41"}
```

Le test du repos et l'écriture `d.essai = true` sont sous le même verrou. Sans lui, deux goroutines pourraient passer ensemble.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Réessayer un code 401 | `pas_de_reprise_sur_une_erreur_du_client` |
| Attente sans hasard | `attente_dispersee` |
| Compter un code 400 comme une panne | `une_erreur_du_client_n_ouvre_pas` |
| Ne pas remettre le compteur à zéro | `un_succes_remet_le_compteur_a_zero` |
| Limiter les threads, mais pas les appels | `concurrence_limitee` |

# Différences entre langages

| Langage | Concurrence | Protection de l'état |
|------|------------|------------|
| C | threads POSIX | un verrou explicite pour tout l'état |
| C++23 | `std::jthread`, attendu automatiquement | `std::scoped_lock` |
| Go | goroutines et canal | `sync.Mutex` et `defer` |
| Python | `ThreadPoolExecutor` | `threading.Lock` et `with` |
| Rust | `thread::scope` | `Mutex` qui *contient* la donnée |
| Node.js | un seul thread, `await` | aucune |
| Java | threads virtuels et sémaphore | `synchronized` |

**Rust : l'état dans une énumération.** Les autres versions utilisent deux booléens, donc quatre combinaisons, dont une absurde : « fermé et à l'essai ». En Rust, cette combinaison n'existe pas. De plus, le compilateur refuse tout accès à l'état sans prendre le verrou.

```{include="examples/02/solution/rust/src/main.rs" lignes="15-19"}
```

**Node.js : pourquoi aucun verrou ?** Une seule portion de JavaScript s'exécute à la fois, et la main n'est rendue qu'à un `await`. `autoriser` n'en contient pas : elle est donc indivisible. Ajoutez un `await` au milieu, et le défaut apparaît.

**Java : une surprise.** Nous avions donné un thread virtuel à chaque requête, et mesuré pourtant 123 threads du système. `HttpClient` créait les siens. En lui fournissant un exécuteur de threads virtuels, nous sommes passés à 55. Mesurez, même quand le code semble évident.

**C et C++ : un descripteur libcurl par thread.** libcurl interdit d'en utiliser un même dans deux threads à la fois. `CURLOPT_NOSIGNAL` est également nécessaire avec plusieurs threads.

# Tests et résultats

Les 17 tests passent dans les sept langages. C et C++ sont compilés avec AddressSanitizer et UBSan. Ces outils ne détectent pas les accès concurrents : c'est le rôle de ThreadSanitizer, que nous n'avons pas utilisé ici.

Mesures sous charge, 600 appels de 100 ms, 100 à la fois :

```text
langage    durée   mémoire  threads
c         0.68 s    22 Mio      101
cpp23     0.66 s    24 Mio      101
golang    0.66 s    18 Mio       19
java      1.43 s   188 Mio       55
nodejs    0.86 s   117 Mio        7
python3   0.89 s    43 Mio      101
rust      0.71 s    46 Mio      102
```

**Corrigé de l'incident.** La route `/profil` attend une connexion de la réserve commune. Il faudrait 25 × 2 = 50 connexions pour les recommandations, la réserve en offre 8. La correction sépare les réserves, fixe un délai de 0,3 s et borne l'attente à 50 ms. La médiane de `/profil` passe de 6 811 à 10 ms. La page doit s'afficher sans les recommandations : une fonction secondaire ne doit jamais empêcher la fonction principale.

# Améliorations possibles

- Ajouter un **budget de reprises** commun, par exemple 10 % du trafic.
- Remplacer le compteur d'échecs consécutifs par un taux d'erreur sur une fenêtre de temps.
- Accepter `Retry-After` sous forme de date, que la norme autorise aussi.
- Émettre une mesure à chaque changement d'état du disjoncteur (chapitre 22).
- Vérifier C, C++ et Go avec un détecteur d'accès concurrents.
