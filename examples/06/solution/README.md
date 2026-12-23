# Interprétation de l'énoncé

Le mot important est « sans tromper ». Un client de modèle rencontre des réponses coupées, refusées, conformes mais fausses. Chacune doit produire un résultat *différent* : c'est le rôle des codes de sortie 1, 3 et 4.

# Démarche

1. Lire des événements SSE depuis une suite d'octets, sans réseau.
2. Interpréter un événement selon le format, et remplir un objet commun.
3. Ajouter la décision de réessayer, tout à la fin.
4. Valider l'objet extrait, sans faire confiance au service.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Des `if fournisseur` partout | rapide à écrire | chaque ajout touche tout le programme |
| Un adaptateur par format | différences rassemblées | une interface à définir |
| Une bibliothèque multi-fournisseurs | beaucoup de services d'un coup | dépendance, défauts cachés |
| Une gateway devant les fournisseurs | un seul format dans le code | un service de plus, chapitre 09 |

# Architecture retenue

Un adaptateur par format. Il fournit quatre choses : un chemin, des en-têtes, un corps, et une fonction `lire` qui met à jour une réponse commune. Le reste du programme ignore quel service répond.

# Implémentation

## Lire les événements

```{include="examples/06/solution/python3/client.py" lignes="116-125"}
```

`http.client` rend des lignes complètes, quelle que soit la taille des paquets. Dans les autres langages, on garde soi-même le reste.

## Interpréter, sans planter

```{include="examples/06/solution/python3/client.py" lignes="65-72"}
```

La boucle sur `choices` traite sans cas particulier le bloc de consommation, dont la liste est vide.

## Décider

```{include="examples/06/solution/python3/client.py" lignes="136-141"}
```

Deux sortes d'erreurs suffisent. Tout le reste de la politique tient dans la boucle principale.

## Valider

```{include="examples/06/solution/python3/client.py" lignes="158-172"}
```

`type(port) is not int` est volontaire : `isinstance(True, int)` est vrai en Python.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Décoder paquet par paquet | `un_octet_par_paquet` |
| Oublier de vider le tampon d'affichage | `affichage_au_fil_de_l_eau` |
| Relancer un flux déjà affiché | `coupure_apres_affichage` |
| Ignorer une erreur arrivée après le code 200 | `erreur_dans_le_flux` |
| Délai relancé à chaque octet | `flux_bloque` |
| Insister sur un plafond de dépenses | `quota_definitif` |
| Accepter une réponse coupée | `troncature` |

# Différences entre langages

Chaque langage a une façon bien à lui de laisser passer une fiche fausse.

**Rust : un champ `Option` absent devient `None`.** La fiche incomplète serait acceptée. Une fonction intermédiaire rend le champ obligatoire :

```{include="examples/06/solution/rust/src/main.rs" lignes="192-196"}
```

`NonZeroU16` exclut 0 et tout nombre au-dessus de 65 535 par le type lui-même.

**Go : absent et nul se confondent.** On lit d'abord un dictionnaire brut, pour compter les champs :

```{include="examples/06/solution/golang/main.go" lignes="240-245"}
```

**Node.js : un décodeur qui garde le reste.** L'option `stream: true` conserve les octets d'une lettre inachevée :

```{include="examples/06/solution/nodejs/client.mjs" lignes="94-99"}
```

**Java : le délai ne couvre que les en-têtes.** Un flux qui se fige après le code 200 bloquerait pour toujours. Un fil virtuel sert de gardien :

```{include="examples/06/solution/java/Client.java" lignes="214-222"}
```

Jackson accepte aussi par défaut un texte après l'objet. `FAIL_ON_TRAILING_TOKENS` le refuse.

**C : tous les nombres sont des `double`.** Sans comparaison, le port 1,5 deviendrait 1 :

```{include="examples/06/solution/c/client.c" lignes="359-362"}
```

**C++ : une exception ne traverse pas une bibliothèque C.** `curl` appelle notre fonction depuis du code C. On attrape tout à cette frontière :

```{include="examples/06/solution/cpp23/client.cpp" lignes="222-224"}
```

| Langage | Lignes | Client HTTP | JSON |
|--------|---|-------------|-------------|
| Python | 221 | bibliothèque standard | bibliothèque standard |
| Node.js | 210 | `fetch` intégré | intégré |
| Java | 321 | `java.net.http` | Jackson |
| Go | 335 | bibliothèque standard | bibliothèque standard |
| C++23 | 335 | libcurl | nlohmann/json |
| Rust | 343 | ureq | serde |
| C | 469 | libcurl | cJSON |

# Tests et résultats

Les 26 tests communs passent dans les sept langages. C et C++ sont compilés avec AddressSanitizer et UBSan.

Sur le vrai moteur, avec le message de PostgreSQL :

| Commande | Résultat | Code |
|------------------|-------------|---|
| `extraire`, format `openai` | fiche conforme et juste | 0 |
| `extraire`, format `anthropic` | texte libre : llama.cpp 1.2.0 ignore le schéma | 4 |
| `extraire`, limite de 12 jetons | `fin=longueur` | 4 |

# Améliorations possibles

- Ajouter l'ancrage du workflow : la valeur figure-t-elle dans le message ?
- Lire les en-têtes de quota *avant* d'atteindre la limite, et ralentir.
- Réutiliser la connexion entre deux appels.
- Remplacer le validateur écrit à la main par une bibliothèque JSON Schema.
- Utiliser les SDK officiels en production, avec une seule politique de reprise.
