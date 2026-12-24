# Interprétation de l'énoncé

« Relancer sans crainte » est la vraie demande. Elle interdit tout ce qui varie : l'heure, l'ordre d'un dossier, le hasard. « Refuser avec un motif » interdit l'oubli silencieux.

# Démarche

1. Le chemin complet sur un seul fichier propre.
2. Le découpage, avec la vérification des lignes.
3. Les défauts, un par un, chacun avec son test.
4. Les doublons, qui demandent de voir tous les documents.
5. Les messages, en réutilisant l'étape précédente telle quelle.

# Architectures possibles

La question à trancher : que recalcule-t-on quand un document change ?

| Approche | Avantage | Inconvénient |
|---------|---------|---------|
| Tout recalculer | simple, toujours juste | trop lent au-delà de quelques milliers |
| Document seul | rapide | les doublons dépendent de l'ordre d'arrivée |
| Document et ses voisins proches | rapide et juste | un index MinHash à tenir à jour |

# Architecture retenue

Tout recalculer. La sortie est alors une **fonction** de l'état des sources, et les preuves deviennent faciles : même état, même résultat. Le workflow du cours choisit la deuxième approche, et en paie le prix.

# Implémentation

## Réparer sans abîmer

```{include="examples/10/solution/python3/ingerer.py" lignes="42-48"}
```

Deux conversions strictes. Un texte français correct échoue à la seconde.

## Garder le plus récent

```{include="examples/10/solution/python3/ingerer.py" lignes="124-126"}
```

Deux tris successifs, du critère le moins important au plus important : Python garde l'ordre des égaux. Un document écarté n'en écarte aucun autre.

## Suivre les messages

```{include="examples/10/solution/python3/ingerer.py" lignes="265-273"}
```

L'état est écrit **avant** la sortie. Si le programme tombe entre les deux, le recalcul fait au démarrage répare tout.

**Erreurs fréquentes.**

| Erreur | Test qui la révèle, sans le préfixe `test_` |
|--------------|---------------|
| Couper un tableau trop long | `tableau_et_code_entiers` |
| Prendre un commentaire pour un titre | `diese_dans_le_code` |
| Abîmer « œ » ou « Å » | `texte_correct_laisse_intact` |
| Écrire le secret dans le détail | `secret_jamais_recopie` |
| Laisser le texte d'un document retiré | `document_disparu` |
| Numéroter les fragments | `identite_stable` |
| Effacer la version à la suppression | `suppression_puis_depot_en_retard` |
| Accepter un chemin comme nom | `messages_invalides` |

# Différences entre langages

**Python : tout est fourni.** `cp1252`, la normalisation et les entités HTML sont dans la bibliothèque standard.

**Java : attention au silence.** `new String(octets, UTF_8)` remplace les octets invalides par « � » sans prévenir. Il faut un décodeur explicite :

```{include="examples/10/solution/java/Ingerer.java" lignes="74-77"}
```

**Node.js : décoder, oui ; encoder, non.** `TextDecoder` connaît le Windows-1252, `TextEncoder` ne connaît que l'UTF-8. On construit la table inverse en décodant les 256 octets un par un :

```{include="examples/10/solution/nodejs/ingerer.mjs" lignes="26-28"}
```

Autre écart : le tri. `localeCompare` suit la langue de la machine. Pour un résultat identique partout, on compare les octets.

**Go, Rust, C et C++ : pas de normalisation Unicode.** « é » peut s'écrire en une lettre, ou en « e » suivi d'un accent. Les bibliothèques standard de ces quatre langages ne savent pas les réunir. Une petite table compose les lettres du français. Elle ne suffirait pas au vietnamien : prenez alors ICU, `golang.org/x/text` ou `unicode-normalization`.

**Go : des expressions rationnelles sans surprise.** Elles s'exécutent en un temps proportionnel au texte, même sur une entrée piégée. Le prix : pas de référence arrière. Il faut une règle par balise HTML, au lieu d'une seule pour toutes.

**C++23 : la durée de vie d'un objet temporaire.** Cette boucle doit nommer l'objet qu'elle parcourt :

```{include="examples/10/solution/cpp23/ingerer.cpp" lignes="528-530"}
```

Sans cette variable, la boucle lisait une mémoire déjà rendue, et les tests passaient parfois. AddressSanitizer l'a vu au premier essai. C++23 corrige la règle du langage, mais pas encore le compilateur GCC 14 utilisé ici.

**C et Java : qu'est-ce qu'un espace ?** Notre comparaison a trouvé un écart de un mot entre Java et les autres. En Java, `\s` ne reconnaît que les espaces ASCII. Le drapeau `(?U)` lui apprend ceux d'Unicode. En C, `iswspace` dépend de la langue réglée avec `setlocale` : sans cet appel, aucun accent n'est reconnu.

# Tests et résultats

Les 27 tests communs passent dans les sept versions : C, C++23, Go, Rust, Node.js, Python et Java. Leurs sorties ont été comparées champ par champ :

- corpus complet : 13 documents, 48 fragments, 7 refus, mêmes identités ;
- quinze textes difficiles, écrits pour l'occasion : accents décomposés, espaces rares, entités HTML, secrets. Sept documents acceptés, huit refusés, partout les mêmes.

Non essayé : un corpus de plus de vingt documents, des pages HTML quelconques, d'autres langues que le français.

# Améliorations possibles

- Remplacer les expressions régulières HTML par un véritable analyseur.
- Contrôler la forme des colonnes, pour arrêter les erreurs d'OCR.
- Comparer seulement les candidats, avec MinHash.
- Couper un tableau très long en répétant son en-tête.
- Copier les droits d'accès dans chaque fragment.
