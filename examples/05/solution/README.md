# Interprétation de l'énoncé

Un banc de mesure est un instrument. Il doit surtout **ne pas mentir**. Presque toutes les règles de l'énoncé corrigent un mensonge courant : le bloc de rôle vide, la chauffe comptée, l'échec rapide qui améliore la moyenne, la réponse coupée qui passe pour complète.

# Démarche

1. Mesurer une demande et afficher chaque instant, avant tout calcul.
2. Isoler une fonction qui rend une mesure *ou* une raison d'échec.
3. Ajouter la répétition, puis la simultanéité.
4. Comparer au serveur simulé, puis à `llama-bench`.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Un processus par client | isolation totale | lent à démarrer, fausse les petites durées |
| Fils d'exécution | simple, les clients passent leur temps à attendre | verrou global en Python, sans effet ici |
| Boucle d'événements | des milliers de clients | un calcul long bloque tout le monde |

# Architecture retenue

Des fils en Python, des goroutines en Go, des promesses en Node.js : chaque langage dans son style. Une connexion neuve par mesure, pour que tous mesurent la même chose.

# Implémentation

## Une mesure

```{include="examples/05/solution/python3/banc.py" lignes="24-44"}
```

Le `else` d'une boucle `for` s'exécute quand elle se termine **sans** `break`. Ici : le flux s'est vidé sans `[DONE]`. C'est la coupure silencieuse.

## La simultanéité

```{include="examples/05/solution/python3/banc.py" lignes="69-77"}
```

Le débit total se calcule sur la durée de l'ensemble. Additionner les débits de chaque client donnerait un résultat trop beau : ils n'écrivent pas tous en même temps.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Arrêter le chronomètre au premier bloc | `le_role_n_est_pas_le_premier_jeton` |
| Diviser par la durée totale | `le_debit_ne_contient_pas_l_attente` |
| Compter les blocs au lieu des jetons | `les_jetons_ne_sont_pas_les_blocs` |
| Garder la chauffe | `la_chauffe_est_ecartee` |
| Ignorer une coupure | `un_echec_est_compte_mais_pas_mesure` |
| Lancer les demandes une par une | `simultanees` |

## Résultats sur le vrai serveur

| Version | TTFT | Débit | `llama-bench` | Justes |
|-----|---|---|---|---|
| Q8_0 | 84 ms | 43,8 | 43,8 | 26 / 30 |
| Q4_K_M | 61 ms | 65,1 | 65,7 | 21 / 30 |
| Q2_K | 55 ms | 81,5 | 82,2 | 0 / 30 |

Notre banc et l'outil officiel s'accordent à 1 % près, avec des méthodes différentes. C'est la meilleure preuve que l'instrument est juste.

**Exemple de choix rédigé.** « Nous retenons Q8_0 : 26 bonnes réponses sur 30, comme la version 16 bits, et 44 jetons par seconde. Mesures du 23 décembre 2026, RTX A500, cinq passages. Trente questions ne suffisent pas pour écarter Q4_K_M, que nous réévaluerons sur 200 questions si la charge augmente. »

## Avec 2 ou 16 places

La rupture suit le nombre de places : attendez-la autour de 2 clients dans le premier cas. Avec 16 places et le même contexte total, chacune n'a plus que 1 024 jetons. Nous n'avons pas mesuré ces deux réglages : à vous de confirmer ou de contredire cette prévision.

# Différences entre langages

**Go : la limite cachée de `Scanner`.** Par défaut, une ligne de plus de 64 Kio arrête la lecture. Un gros bloc ressemblerait à une coupure :

```{include="examples/05/solution/golang/main.go" lignes="73-74"}
```

**Node.js : le tri par défaut est alphabétique.** `[9, 10].sort()` rend `[10, 9]`. La médiane serait fausse, sans erreur. Il faut un comparateur.

**Python : le verrou global ne gêne pas.** Les fils attendent le réseau, ils ne calculent pas. Au-delà de quelques centaines de clients, préférez Go ou une boucle d'événements.

| | Python | Go | Node.js |
|--------|------|------|------|
| Limiter les clients | taille du groupe de fils | canal borné | nombre de promesses |
| Horloge | `perf_counter` | incluse dans `time.Now` | `performance.now` |
| Délai | délai du *socket*, relancé à chaque lecture | délai global | délai global |

La dernière ligne cache une vraie différence : en Python, un serveur qui envoie un octet de temps en temps ne dépasse jamais le délai.

**C : un compteur partagé, aucun verrou.** Les fils se distribuent les demandes avec un entier atomique. Deux fils ne peuvent pas recevoir le même numéro :

```{include="examples/05/solution/c/banc.c" lignes="151-151"}
```

**C++23 : `std::jthread` attend tout seul.** L'ancien `std::thread` arrête le programme si l'on oublie `join`. Celui-ci le fait à la sortie du bloc.

**Rust : des fils qui empruntent.** `thread::scope` promet que tous les fils sont finis à la sortie. Le compilateur accepte alors qu'ils lisent nos variables, sans copie ni compteur de références.

# Tests et résultats

Les 12 tests communs passent dans les six langages. Le serveur de test impose des délais connus, avec une tolérance : une machine chargée ajoute quelques dizaines de millisecondes.

# Améliorations possibles

- Donner un délai global à la version Python.
- Publier aussi le 95^e^ centile, avec assez de passages pour qu'il ait un sens.
- Envoyer des demandes à intervalles aléatoires, comme de vrais utilisateurs, au lieu de vagues.
- Enregistrer les conditions avec le résultat : modèle, moteur, carte, date.
