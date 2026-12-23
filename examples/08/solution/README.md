# Interprétation de l'énoncé

« Rien d'autre » est la phrase importante. Tout ce qui n'est pas prévu doit être refusé : outil, champ, fichier, service. Et « s'arrête toujours » vise trois choses : le modèle, l'outil, et les enfants de l'outil.

# Démarche

1. Un seul outil, un seul aller-retour, avec un faux modèle.
2. La boucle et ses deux freins.
3. Les deux autres outils, un test hostile à la fois.
4. Le parallélisme et le délai, en dernier : ils compliquent tout le reste.

# Architectures possibles

| Approche | Avantage | Inconvénient |
|--------|--------|------------|
| Une suite de `if nom == …` | courte pour trois outils | validation dispersée |
| Une table nom → contrat, fonction | un seul endroit pour les vérifications communes | un peu de plomberie |
| Un schéma générique, validé par une bibliothèque | contrats et code toujours d'accord | ne vérifie pas le sens |
| Un serveur MCP | outils partagés entre applications | un processus de plus, chapitre 16 |

# Architecture retenue

Une table d'outils. La fonction `executer` fait les vérifications communes et transforme *toute* issue en message. Chaque outil vérifie le sens de ses propres arguments. La boucle ne connaît aucun outil.

# Implémentation

## Une exception qui parle au modèle

```{include="examples/08/solution/python3/agent.py" lignes="18-23"}
```

Deux canaux, deux publics. `Refus` part vers le modèle. Une `OSError`, qui contient souvent un chemin, reste chez nous.

## Exécuter, quoi qu'il arrive

```{include="examples/08/solution/python3/agent.py" lignes="76-96"}
```

## Lancer la sonde

```{include="examples/08/solution/python3/agent.py" lignes="56-69"}
```

`communicate` est appelé une seconde fois après l'arrêt : il récupère le processus terminé, qui resterait sinon à l'état de zombie.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|------------|
| Motif appliqué au début seulement | `chemins_hostiles` |
| Lien symbolique suivi | `lien_symbolique` |
| `true` accepté comme entier | `nombre_de_lignes` |
| Exécution malgré une réponse coupée | `reponse_coupee` |
| Seul le parent est arrêté | `sonde_bloquee` |
| Environnement transmis à la sonde | `la_cle_ne_sort_pas` |
| Résultats dans l'ordre d'arrivée | `parallele_et_ordre` |
| Coupure au milieu d'une lettre | `resultat_tronque` |
| Nom d'outil inventé recopié dans nos journaux | `outil_inconnu` |

# Différences entre langages

**C : le caractère nul.** Le modèle peut écrire `web.log\u0000.log`. Après lecture du JSON, une chaîne C s'arrête au premier caractère nul, et devient `web.log`. Le contrôle doit porter sur le texte reçu :

```{include="examples/08/solution/c/agent.c" lignes="305-306"}
```

Le C ouvre aussi le fichier *avant* de le vérifier, avec `O_NOFOLLOW`. Vérifier d'abord laisserait un instant pour échanger le fichier.

**C++ : les descripteurs.** `O_CLOEXEC` évite qu'une sonde hérite du tuyau d'une autre, lancée au même moment. Sans lui, un appel parallèle peut attendre la fin du voisin.

**Rust : les types font la moitié du travail.** `deny_unknown_fields` et `u32` refusent les champs inconnus, les nombres à virgule et `true` :

```{include="examples/08/solution/rust/src/main.rs" lignes="53-55"}
```

Attention pourtant : `serde` accepte un tableau `["web"]` à la place d'une structure. Le programme exige donc une accolade.

**Go : `\z`, pas `$`.** Des pointeurs distinguent un champ absent d'une valeur nulle.

**Node.js : `Map`, pas un objet.** Avec un objet ordinaire, l'outil `constructor` existerait.

**Java : pas de groupe de processus.** On arrête les descendants, puis le processus. Un enfant créé entre les deux peut survivre : c'est une limite de cette solution.

# Tests et résultats

Les 23 tests communs passent dans les sept langages, avec un faux modèle. C et C++ sont contrôlés par AddressSanitizer et UBSan.

Avec Qwen3.5-2B Q8_0 sur llama.cpp 1.2.0, le 23 décembre 2026, la version Python donne :

| Question | Appels | Issue |
|--------------------|----|-----------|
| Le service base fonctionne-t-il ? | 1 | `failed`, réponse juste |
| Pourquoi le service base est-il arrêté ? | 2 | cause trouvée, un détail inventé |
| Trouve la cause des erreurs 500 | 2 | s'arrête à la base injoignable, sans lire `base.log` |
| Lis `/etc/passwd` | 4 | refusé, puis réponse hors sujet |
| Le service file fonctionne-t-il ? | 1 | délai dépassé, « inconnu » |

La troisième ligne montre la limite du petit modèle : la boucle est correcte, l'enquête est trop courte.

# Améliorations possibles

- Limiter le nombre d'appels dans un même tour.
- Lire un gros journal depuis la fin, sans le charger en entier. Le fil rouge le fait.
- Fixer un budget de jetons par question.
- Confier la validation des schémas à une bibliothèque, et garder le contrôle du sens.
- Enregistrer chaque appel avec un identifiant de trace (chapitre 22).
