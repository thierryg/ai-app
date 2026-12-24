# Interprétation de l'énoncé

L'énoncé parle d'agents. Le vrai sujet est un **système réparti** : des demandes qui se perdent, des doubles, des retardataires, des participants qui mentent. Le modèle n'est qu'un composant lent et faillible au milieu.

# Démarche

1. La mesure d'abord. Sans elle, impossible de savoir si l'équipe apporte quelque chose.
2. Le spécialiste comme simple fonction : un journal entre, une cause et une ligne sortent.
3. La tâche et ses états, sans réseau. Puis le protocole autour.
4. Le superviseur : le cas heureux, puis chaque panne, une par une.
5. Le SDK officiel et le kit de conformité, pour vérifier notre lecture de la norme.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|------|--------|--------|
| Des fonctions dans un programme | la plus simple, la plus rapide | un seul langage, une seule équipe |
| Une file de messages (chapitre 25) | absorbe les pics, reprend après un arrêt | un composant de plus, un format à inventer |
| A2A avec le SDK officiel | complet, suivi, flux compris | cache le protocole ; à choisir en production |
| A2A à la main | on comprend chaque règle | à maintenir |

# Architecture retenue

Un superviseur, des lecteurs, et rien entre les lecteurs. Le modèle classe et rédige. Le programme vérifie les preuves, compare les heures et déclare les manques.

# Implémentation

## Ne jeter que ce qui arrive trop tard

```{include="examples/17/solution/python3/equipe.py" lignes="101-107"}
```

L'appel au modèle se fait **hors** du verrou. L'état est relu **sous** le verrou. Entre les deux, tout a pu arriver.

## Montrer au lieu de recopier

```{include="examples/17/solution/python3/equipe.py" lignes="121-133"}
```

## Essayer l'agent suivant

```{include="examples/17/solution/python3/equipe.py" lignes="353-369"}
```

Un agent en panne ne condamne pas l'enquête. Un rapport qui parle d'un autre service est traité comme une panne.

**Erreurs fréquentes.**

| Erreur | Ce qui la révèle |
|-----------|---------------|
| Marquer « annulé » sans couper l'appel | le faux modèle compte les connexions |
| Un nouveau `messageId` au second essai | test de coupure |
| Dire « interdit » pour la tâche d'un autre | `-32001` attendu |
| Croire l'adresse écrite dans la carte | un jeton arrive chez l'agent voleur |
| Envoyer toute la demande aux agents | le nom du client y figure |
| Faire parler le modèle sans aucun rapport | jetons attendus : 0 |

# Différences entre langages

**L'attente d'un changement d'état** montre bien les trois styles. Python utilise une `Condition` : on s'endort, on est réveillé, on revérifie. Go ferme un canal, et tous ceux qui l'écoutent repartent. Node.js garde une liste de promesses à tenir.

**L'annulation.** Go transmet un `context` jusqu'à la requête HTTP : la coupure est prévue par le langage. Node.js fait de même avec `AbortController`. En Python, avec `http.client`, il faut garder la prise réseau et la fermer soi-même. Une bibliothèque asynchrone l'éviterait.

**La concurrence.** Node.js n'a qu'un fil : pas de verrou, mais l'état peut changer à chaque `await`. La version Go passe aussi les tests avec le détecteur de conflits d'accès (`-race`).

```{include="examples/17/solution/nodejs/equipe.mjs" lignes="91-102"}
```

**L'annulation, suite.** C++23 a un outil fait pour cela : `std::stop_source`. On demande l'arrêt d'un côté, on le constate de l'autre. En C, un booléen atomique joue ce rôle. Dans les deux cas, curl le consulte au moins une fois par seconde, et coupe la connexion. En Rust, chaque tâche a son client HTTP : le fermer interrompt l'appel en cours.

```{include="examples/17/solution/rust/src/agent.rs" lignes="248-250"}
```

**À qui appartient une tâche ?** Un fil peut encore la regarder quand un autre décide de l'oublier. Python, Go et Node.js ont un ramasse-miettes. C++ compte les références avec `shared_ptr`. En C, le champ `tenue` compte à la main ceux qui regardent. En Rust, on ne garde que l'identifiant, et on cherche la tâche à chaque réveil : le compilateur refuse toute autre écriture.

**Les états possibles.** En Rust, `match` sans cas par défaut signale à la compilation un état oublié. En C, l'ordre des valeurs de l'énumération sert de règle : tout ce qui suit `FINIE` est définitif.

# Tests et résultats

- **23 tests communs** passent dans les six langages. Les réponses des agents sont validées par le schéma officiel.
- **SDK officiel 1.4.1** : client officiel contre agent Python, et superviseur Python contre agent officiel. Les cinq autres versions n'ont pas été essayées avec le SDK.
- **Kit de conformité**, JSON-RPC, agent Python : 64 réussis, 5 échoués, 194 sautés. Les cinq échecs demandent des contenus propres à l'agent d'essai du kit. Un relais ajoutait le jeton.
- **Équipe réelle**, trois langages, Qwen3.5 4B : première panne trouvée, agent arrêté remplacé, six annulations suivies d'effet.

# Améliorations possibles

- Diffuser la progression (`SendStreamingMessage`), au lieu d'interroger. C'est l'objet du chapitre 18.
- Garder les tâches dans une base : ici, un redémarrage les oublie (chapitre 20).
- Croiser les rapports avec la carte des dépendances, pour rattraper un lecteur qui manque une panne.
- Des cartes signées et une liste d'agents admis (chapitre 23).
