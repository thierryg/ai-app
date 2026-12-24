# Interprétation de l'énoncé

L'énoncé demande une interface. L'essentiel n'est pas dans la page : c'est un petit automate qui attend une décision, parfois longtemps, sans jamais agir ni deux fois, ni sans trace. La page peut être fermée, trompée ou remplacée. Le serveur doit rester juste.

# Démarche

1. Le flux d'abord, en lecture seule. Il montre l'agent sans pouvoir nuire.
2. L'aperçu, avant l'accord : sans lui, il n'y a rien à approuver.
3. L'accord dans le cas heureux, puis chaque façon de mal tourner : deux clics, situation changée, réponse perdue, délai dépassé.
4. La reprise : page rechargée, console redémarrée.
5. Le client officiel, pour vérifier notre lecture de la norme.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Une fenêtre `confirm()` dans la page | cinq minutes de travail | contournable, aucune trace |
| Garder le flux ouvert pendant l'attente | simple à écrire | perdu au premier redémarrage |
| **Terminer l'exécution, reprendre ensuite** | survit à tout, une seule forme | il faut enregistrer l'attente |
| Un moteur de workflow durable (chapitre 20) | reprise au milieu d'une action | un composant de plus |

# Architecture retenue

La troisième, qui est aussi celle d'AG-UI. Un fichier par conversation, un registre commun où l'on ajoute seulement, et aucune bibliothèque externe en Python et en Node.js.

# Implémentation

## Un seul des deux clics passe

```{include="examples/18/solution/python3/console.py" lignes="169-181"}
```

Tout se décide sous un même verrou : reconnaître un double envoi, vérifier qu'une décision est attendue, prendre la main. Le même envoi reçu deux fois montre la même exécution. Une décision **contraire** reçoit 409.

## Écrire, puis agir

```{include="examples/18/solution/python3/console.py" lignes="233-237"}
```

`noter` termine par `fsync` : la ligne est sur le disque, pas seulement dans la mémoire du système. Si l'écriture échoue, l'exception empêche l'action.

## Comparer ce qui a été vu

```{include="examples/18/solution/python3/console.py" lignes="329-334"}
```

## Quand la réponse de l'action se perd

```{include="examples/18/solution/python3/console.py" lignes="337-345"}
```

La clé est le numéro de l'**appel d'outil**, toujours le même. Le second essai ne peut donc pas agir deux fois. Et si l'on ne sait toujours pas, on l'écrit : « inconnu » est un état honnête.

**Erreurs fréquentes.**

| Erreur | Ce qui la révèle |
|-----------|---------------|
| Une clé d'idempotence tirée au sort à chaque essai | test de la réponse perdue |
| Croire l'historique envoyé par la page | une phrase « approuvé » inventée |
| Exécuter un appel d'outil coupé en deux | arrêt pendant les arguments |
| Arrêter l'affichage, pas le modèle | le faux modèle compte les connexions |
| Refus d'une action, acceptation de sa suite | un message faux part au support |
| Donner à la règle un accord sans signature | le registre ne dit plus qui a décidé |

La première ligne a une histoire. Notre jeu de tests d'origine laissait passer cette faute. Nous l'avons vu en introduisant volontairement dix défauts, un par un : neuf étaient détectés. Le test manquant a été ajouté.

# Différences entre langages

**L'attente.** Python endort un fil sur une `Condition`. Java fait de même avec un fil virtuel, qui ne coûte presque rien. Node.js tient une promesse par page qui écoute.

**L'exclusion.** En Node.js, aucun verrou : entre deux `await`, personne d'autre ne s'exécute. Mais il suffit d'un `await` entre « vérifier » et « prendre » pour recréer l'incident du chapitre. La prise de main tient donc en un seul bloc sans `await`.

**L'annulation.** Node.js passe un `AbortSignal` à `fetch`. En Python, on ferme la prise réseau.

```{include="examples/18/solution/nodejs/console.mjs" lignes="244-248"}
```

**Go : réveiller tout le monde.** Fermer un canal réveille tous ceux qui l'écoutent. À chaque événement, on ferme l'ancien et on en crée un nouveau. `select` ajoute sans effort le délai de quinze secondes et le départ du lecteur.

```{include="examples/18/solution/golang/main.go" lignes="310-314"}
```

**Rust : l'emprunt remplace la discipline.** Pendant une exécution, elle seule doit toucher aux messages et à l'état. Ailleurs, c'est un commentaire. Ici, la structure `Travail` est *retirée* du fil au départ et rendue à la fin. Deux exécutions à la fois ne peuvent pas s'écrire.

**C++23 et C : la mémoire des événements.** Un lecteur lent suit encore une exécution quand la suivante commence. `shared_ptr` compte les lecteurs en C++. En C, c'est le champ `tenue`, et le dernier qui part libère tout.

**C et C++ : l'écriture durable.** `std::ofstream` et `fclose` ne garantissent rien en cas de coupure de courant. Il faut appeler `fsync`, donc descendre au niveau du système.

**La forme canonique.** L'empreinte exige d'écrire deux objets égaux de la même façon. Python, Go, Rust et `nlohmann::json` trient les clés, sur demande ou d'office. Node.js et cJSON gardent l'ordre d'arrivée : on trie soi-même, à chaque niveau.

**Une alerte sans conséquence.** Helgrind, qui cherche les accès concurrents, en signale un dans cJSON : la bibliothèque range sa dernière erreur dans une variable globale. Nous ne la lisons jamais. Si vous appelez `cJSON_GetErrorPtr`, il vous faudra un verrou.

# Tests et résultats

- **29 tests communs** passent dans les sept versions : C, C++23, Go, Rust, Node.js, Python et Java. Chaque événement est validé par le schéma officiel AG-UI 1.0.
- **Dix défauts introduits** dans la version Python : tous sont détectés.
- **Client officiel** `@ag-ui/client` 1.0.7 : une demande, un accord et une fin réussie, avec les versions Python, Node.js et Java. Cet essai demande le réseau et ne fait pas partie des tests automatiques.
- **Vrai modèle**, Qwen3.5 4B, dix demandes : neuf actions, six questions avec la règle, neuf sans elle.

# Améliorations possibles

- **Reprendre au milieu d'une action** après une coupure de courant : c'est le chapitre 20. Aujourd'hui, une exécution interrompue par l'arrêt du serveur est perdue, et seul le registre en garde la trace.
- **Un accord à deux personnes** pour ce qui est définitif et touche beaucoup de monde.
- **Prévenir hors de la page** : courriel ou messagerie, avec un lien et jamais un bouton « accepter » direct.
- **Une marge sur l'aperçu** : 41 ou 43 personnes, est-ce vraiment une autre décision ?
- **Plusieurs copies de la console** : le verrou en mémoire devrait devenir une ligne de base de données.
