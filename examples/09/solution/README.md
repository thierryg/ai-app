# Interprétation de l'énoncé

« Refuser avant de dépenser » impose un ordre : identité, droit, quantité, puis appel. « Rendre une panne invisible » a une limite : une fois le premier mot envoyé, il est trop tard. L'énoncé le dit pour les flux.

# Démarche

1. Relayer sans rien contrôler. Vérifier que le client ne voit pas de différence.
2. Ajouter le calcul du coût, avec un exemple vérifié à la main.
3. Ajouter les refus, du moins cher au plus cher.
4. Ajouter le repli, puis la mise au repos.
5. Finir par le flux, qui remet en cause chaque étape précédente.

# Architectures possibles

La question à trancher : où vivent les comptes, et qui les partage ?

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Bibliothèque dans chaque application | pas de serveur à exploiter | budgets non partagés, sept langages |
| Un seul processus, comptes en mémoire | simple, rapide | comptes perdus au redémarrage |
| Plusieurs processus et une base partagée | survit aux pannes | un aller-retour de plus par requête |
| Produit existant | interface, dizaines de fournisseurs | à configurer, à surveiller, à mettre à jour |

# Architecture retenue

Un processus, comptes en mémoire. C'est le bon choix pour *comprendre*, pas pour la production : un redémarrage remet la dépense du jour à zéro. LiteLLM garde ses comptes dans PostgreSQL.

# Implémentation

## Le coût, en entiers

```{include="examples/09/solution/python3/gateway.py" lignes="29-39"}
```

La fonction renvoie `None` plutôt que zéro quand un compteur manque. L'appelant est alors obligé de décider.

## Le pire prix

```{include="examples/09/solution/python3/gateway.py" lignes="198-203"}
```

Un jeton représente au moins un octet : le nombre d'octets majore donc le nombre de jetons du texte. L'estimation est large, souvent quatre fois trop. Un tokeniseur serait plus précis, mais chaque modèle a le sien. Attention : le fournisseur ajoute parfois quelques jetons de gabarit, et une image compte autrement.

## Un seul endroit pour régler

```{include="examples/09/solution/python3/gateway.py" lignes="219-225"}
```

Succès, refus, panne ou client parti : tous les chemins passent ici.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Vérifier puis réserver sans verrou commun | `budget_en_parallele` |
| Compter le cache en plus de l'entrée | `cout_exact` |
| Facturer zéro sans compteur | `compteurs_absents` |
| Oublier `n` | `contournements` |
| Se replier sur un 400 | `requete_fautive` |
| Rendre l'erreur brute du fournisseur | `tout_en_panne` |
| Attendre la fin du flux avant de relayer | `flux` |
| Écrire la question dans le journal | `journal` |

# Différences entre langages

**Python : un thread par requête.** Un verrou protège les comptes. Il n'est jamais gardé pendant l'appel au modèle, sinon une seule requête avancerait à la fois.

**Go : un délai qui se relance.** Une limite de temps sur la requête entière couperait les longs flux. Un minuteur est relancé à chaque ligne : seul le *silence* est limité.

```{include="examples/09/solution/golang/main.go" lignes="246-246"}
```

`json.RawMessage` garde intacts les champs que la gateway ne connaît pas. Une structure Go ordinaire les aurait supprimés en silence.

**Node.js : pas de verrou, mais une règle.** Une fonction sans `await` ne peut pas être interrompue. `admettre` vérifie et réserve d'un seul trait. Ajoutez un `await` au milieu, et le test en parallèle échoue.

```{include="examples/09/solution/nodejs/gateway.mjs" lignes="43-44"}
```

Le flux demande une attention de plus : un morceau réseau peut couper une ligne, ou même une lettre, en deux. D'où le décodeur et la variable `reste`.

**C, C++23 et Rust : pas de serveur dans la bibliothèque standard.** Le fichier `http` de chaque version en contient un, volontairement petit : un fil par connexion, une demande par connexion. Trois détails y comptent :

- un client qui part ne doit pas tuer le programme (`MSG_NOSIGNAL` en C et en C++) ;
- chaque lecture a un délai, sinon un client muet occupe un fil pour toujours ;
- après un refus 413, on lit encore un peu ce que le client envoie. Fermer trop tôt lui ferait perdre la réponse.

En production, prenez une bibliothèque éprouvée, comme `axum` en Rust, et un serveur frontal pour le chiffrement.

**Solder le compte, quoi qu'il arrive.** Une réservation oubliée bloquerait le budget d'une équipe. En C++, un destructeur solde ; en Rust, c'est `Drop`. Aucun chemin de sortie ne peut l'éviter, pas même une exception :

```{include="examples/09/solution/cpp23/gateway.cpp" lignes="115-128"}
```

En C, rien de tel : la fonction `traiter` n'a que deux sorties, et chacune appelle `solder`. C'est au relecteur de le vérifier.

**Compter des lettres.** La règle `auto` compare une longueur de texte. En C et en C++, `strlen` et `size` comptent des octets : « é » compterait double. On passe par des caractères larges, après `setlocale`.

# Tests et résultats

Les 22 tests communs passent dans les six langages. Ils couvrent les refus, les budgets simultanés, six formes de panne, la mise au repos, trois cas de flux, le routage et le journal.

La gateway Python a aussi servi le fil rouge devant le faux modèle : une question de 3 jetons lus et 5 écrits, facturée 560 nanodollars, soit 3 × 20 + 5 × 100.

Non essayé : un fournisseur payant, une charge de plusieurs centaines de clients, un redémarrage en cours de journée.

# Améliorations possibles

- Enregistrer les comptes, et les relire au démarrage.
- Partager les comptes entre plusieurs exemplaires.
- Facturer l'écriture du cache, avec un quatrième prix.
- Laisser passer *une* requête d'essai à la fin du repos, comme au chapitre 02.
- Ajouter un budget par personne, et des alertes à 50 % et 80 %.
