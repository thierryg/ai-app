# Le problème

## Trois façons de demander une fiche

| Demande | Lisibles | Abandonnées |
|---|---|---|
| « Réponds en JSON » | 6 / 24 | 18 |
| Mode JSON | 10 / 24 | 3 |
| Schéma imposé | **24 / 24** | 0 |

::: notes
**À dire** : Mesures réelles, petit modèle local, 24 messages de panne. Laisser croire que la troisième ligne règle tout.

**Question à poser** : Mettez-vous en production ?

**Durée** : 3 minutes.
:::

## Conforme, et faux

```json
{"service": "intranet", "gravite": "basse",
 "hote": "null", "port": null}
```

- `"null"` avec guillemets : un **texte**
- 11 fiches sur 24 ont un hôte faux
- Aucune erreur signalée

::: notes
**À dire** : Faire chercher l'erreur en silence pendant trente secondes. Forme juste, contenu faux : le fil du chapitre.

**Question à poser** : Que fera votre programme avec cet hôte ?

**Durée** : 4 minutes.
:::

# La requête

## Le modèle relit toute la pièce

- Un acteur sans mémoire entre à chaque réplique
- Il relit **tout** le texte
- Il ajoute une réplique, puis sort
- L'historique appartient à votre programme

::: notes
**À dire** : L'image s'arrête là : l'acteur comprend, le modèle prolonge des jetons.

**Question à poser** : Le modèle a-t-il appris de votre correction ?

**Durée** : 4 minutes.
:::

## Qui parle ?

| Rôle | Origine |
|---|---|
| `system` | votre application |
| `user` | la personne, les données |
| `assistant` | le modèle, renvoyé par vous |
| `tool` | un programme, chapitre 08 |

::: notes
**À dire** : Le rôle system n'est pas une barrière de sécurité : une préférence apprise.

**Erreur fréquente** : placer une règle de sécurité uniquement dans la consigne.

**Durée** : 4 minutes.
:::

## Six champs à connaître

- `model` : nom exact, figé
- `messages` : toute la conversation
- `max_completion_tokens` : un couperet
- `temperature` : le hasard
- `stream`, `include_usage` : flux et comptes

::: notes
**À dire** : Annoter une vraie requête au tableau : c'est l'objectif « connaître ».

**Question à poser** : Le modèle sait-il qu'il va être coupé ?

**Durée** : 5 minutes.
:::

## Quarante tours coûtent quatorze fois dix tours

| Tour | Entrée du tour | Cumul |
|---|---|---|
| 1 | 600 | 600 |
| 10 | 4 200 | 24 000 |
| 40 | 16 200 | **336 000** |

::: notes
**À dire** : Faire calculer les tours 1, 2 et 10 à la main. Le cumul grandit comme le carré.

**Question à poser** : Que peut-on oublier sans danger ?

**Durée** : 5 minutes.
:::

## Oublier par tours entiers

```{include="examples/06/mini-labs/1-conversation/corrige.py" lignes="17-23"}
```

::: notes
**À dire** : Du plus récent au plus ancien. Un tour est un couple.

**Erreur fréquente** : couper une question de sa réponse.

**Durée** : 3 minutes.
:::

# La réponse

## Lire la raison de fin d'abord

| Raison | Que faire |
|---|---|
| `stop` | utiliser |
| `length` | **jeter**, la réponse est coupée |
| `content_filter` | expliquer à l'utilisateur |
| `tool_calls` | exécuter un outil |

::: notes
**À dire** : L'habitude la plus rentable du chapitre.

**Durée** : 3 minutes.
:::

## Réparer un JSON invente des données

```text
reçu    …"mq-4"], "port": 543
réparé  …'mq-4'], 'port': 543}
```

- Port attendu : **5432**
- Objet valide, champs présents
- Rien ne signale la faute

::: notes
**À dire** : Réparer convient à un affichage provisoire, jamais à un enregistrement.

**Question à poser** : Que contrôleriez-vous ?

**Durée** : 4 minutes.
:::

# Le flux

## Même durée, autre attente

| | Premier octet | Fin |
|---|---|---|
| Sans flux | 3 481 ms | 3 481 ms |
| En flux | **15 ms** | 3 453 ms |

::: notes
**À dire** : Le flux n'accélère rien. Le premier octet n'est pas encore du texte.

**Durée** : 3 minutes.
:::

## Photographié pendant l'écriture

![](images/flux-en-cours.png){height=72%}

::: notes
**À dire** : Montrer la phrase inachevée et le bouton d'arrêt. L'idée de la première cause est juste, sa formulation est absurde.

**Question à poser** : Que vaut la première cause ?

**Durée** : 3 minutes.
:::

## Du rôle à `[DONE]`

![](diagrams/flux.puml){height=74%}

::: notes
**À dire** : Suivre avec le doigt. Insister sur les trois derniers messages.

**Question à poser** : Comment savoir que la réponse est complète ?

**Durée** : 5 minutes.
:::

## Cinq pièges dans un flux de sept événements

- Premier contenu : `null`
- Un morceau n'est pas un mot
- Fin annoncée dans un bloc sans texte
- Consommation : liste `choices` **vide**
- `[DONE]` n'est pas du JSON

::: notes
**À dire** : Lancer 01_flux.py en direct.

**Erreur fréquente** : lire choices[0] sans vérifier la liste.

**Durée** : 4 minutes.
:::

## « après » a disparu

```text
4096 octets : …à 9 h 12, après l'arrêt…
 512 octets : …à 9 h 12, l'arrêt…
 100 octets : Le réseau redémarré 9 12…
```

- Même réponse du modèle
- Seule la taille des paquets change

::: notes
**À dire** : La deuxième ligne est la plus dangereuse : elle semble correcte.

**Question à poser** : Pourquoi jamais sur le poste du développeur ?

**Durée** : 4 minutes.
:::

## Un paquet n'est pas un message

![](diagrams/paquets.dot){height=72%}

::: notes
**À dire** : « é » occupe deux octets. Le paquet peut passer au milieu.

**Durée** : 4 minutes.
:::

## Assembler, puis décoder

```{include="examples/06/solution/python3/client.py" lignes="116-125"}
```

::: notes
**À dire** : Une ligne complète contient des caractères entiers : l'octet de fin de ligne n'apparaît jamais dans un caractère UTF-8.

**Durée** : 4 minutes.
:::

## Arrêter, vraiment

![](diagrams/annulation.puml){height=70%}

::: notes
**À dire** : Mesure : 3 000 jetons demandés, arrêt après une quarantaine. On annule en fermant la connexion.

**Question à poser** : Que coûte une page fermée sans annulation ?

**Durée** : 4 minutes.
:::

# Les sorties structurées

## Trois niveaux de garantie

| Méthode | Garantit |
|---|---|
| Consigne | rien |
| Mode JSON | un JSON bien formé |
| Schéma | champs, types, valeurs permises |

- Aucune ne garantit la **vérité**

::: notes
**À dire** : Bien formé, conforme, vrai : trois mots différents.

**Durée** : 3 minutes.
:::

## Un schéma qui autorise l'absence

```{include="examples/06/donnees/incident.schema.json" lignes="4-10"}
```

::: notes
**À dire** : Un champ obligatoire sans null pousse le modèle à inventer.

**Question à poser** : Quelle différence entre absent et null ?

**Durée** : 5 minutes.
:::

## Les jetons interdits, à la main

```text
déjà écrit : "
  crit   note 3.5  interdit
  haute  note 3.0   82%
  moy    note 1.0   11%
  basse  note 0.5    7%
```

- 20,1 / (20,1 + 2,7 + 1,6) = 82 %

::: notes
**À dire** : C'est l'objectif « expliquer ». Faire refaire le calcul.

**Question à poser** : Pourquoi « crit » est-il interdit ?

**Durée** : 6 minutes.
:::

## Du schéma au masque

![](diagrams/masque.dot){width=100%}

::: notes
**À dire** : La boucle recommence à chaque jeton. Les vrais moteurs préparent un automate.

**Durée** : 4 minutes.
:::

## 12 jetons permis sur 49 152

- Message : la base est en panne
- `low` : 45,7 %, puis **55,7 %**
- `high` : 33,8 %, puis 41,2 %
- `very`, `critical` : interdits
- Résultat : gravité **basse**

::: notes
**À dire** : Vrai modèle, SmolLM2. Conforme et absurde.

**Question à poser** : Qu'est-ce que la contrainte a amélioré ?

**Durée** : 4 minutes.
:::

## Conclure avant de réfléchir

- Le modèle écrit de gauche à droite
- `decision` en premier : il devine
- `justification` **avant** `decision`
- Ou deux appels : réfléchir, puis mettre en forme

::: notes
**À dire** : Tam et ses collègues : baisse sur le raisonnement quand le format est strict.

**Durée** : 3 minutes.
:::

## Trois filets

| Filet | Attrape |
|---|---|
| Raison de fin | la coupure |
| Validation | la forme, les bornes |
| Ancrage | l'invention |

::: notes
**À dire** : Ancrage : la valeur figure-t-elle dans le message ? Un schéma ne peut pas le dire.

**Question à poser** : Quel filet attrape le port 543 ?

**Durée** : 4 minutes.
:::

# Le workflow

## Du message à la fiche

![](diagrams/workflow.dot){height=74%}

::: notes
**À dire** : Parcourir les huit nœuds. Une seule correction. La personne est une sortie normale.

**Question à poser** : Pourquoi une seule correction ?

**Durée** : 5 minutes.
:::

## Le meilleur score mentait

| Stratégie | Acceptés | Hôtes justes |
|---|---|---|
| Schéma | **24** | 13 |
| Schéma, ancrage | 16 | 13 |
| Motif, ancrage | 14 | 18 |
| Exemples, schéma, ancrage | 22 | **24** |

::: notes
**À dire** : Deux exemples ont battu toutes les contraintes. Rappeler : 24 messages, c'est peu.

**Question à poser** : Quelle colonne montrez-vous à votre direction ?

**Durée** : 6 minutes.
:::

# Les échecs

## Insister ne fait rien gagner

| Attitude | Requêtes | Durée |
|---|---|---|
| Toutes les 100 ms | 4 705 | 30,0 s |
| `Retry-After` | 505 | 30,0 s |
| Avec hasard | **145** | 33,2 s |

::: notes
**À dire** : Le quota décide du rythme. Un refus peut compter dans le quota.

**Question à poser** : Qui paie les 4 560 requêtes de trop ?

**Durée** : 4 minutes.
:::

## Réessayer ou s'arrêter ?

![](diagrams/reprise.dot){height=76%}

::: notes
**À dire** : La première question porte sur l'affichage, pas sur le code d'erreur.

**Erreur fréquente** : relancer un flux déjà lu. Le second texte ne prolonge pas le premier.

**Durée** : 4 minutes.
:::

## Un 429 peut être définitif

- Quota passager : attendre
- Plafond de dépenses : **arrêter**
- Indices : code d'erreur, `x-should-retry`
- Après un 200, l'erreur arrive *dans* le flux

::: notes
**À dire** : Un programme qui réessaie toute la nuit sur un plafond ne réussira jamais.

**Durée** : 3 minutes.
:::

# Changer de fournisseur

## Mêmes idées, autres noms

| Chat Completions | Messages |
|---|---|
| message `system` | champ `system` |
| `response_format` | `output_config` |
| `length` | `max_tokens` |
| `[DONE]` | `message_stop` |

::: notes
**À dire** : Jetons lus au format Messages : trois nombres à additionner. 4 + 39 = 43.

**Durée** : 4 minutes.
:::

## Une interface, plusieurs adaptateurs

![](diagrams/portable.puml){height=72%}

::: notes
**À dire** : L'objectif « concevoir » : changer de fournisseur sans toucher au domaine.

**Question à poser** : Où mettre la traduction des raisons de fin ?

**Durée** : 4 minutes.
:::

## Compatible ne veut pas dire identique

- Même moteur, deux formats
- Chat Completions : fiche conforme
- Messages : un **paragraphe**, code 200
- Champ de schéma ignoré en silence
- Notre validation l'a vu

::: notes
**À dire** : Vraie panne rencontrée en préparant ce cours, llama.cpp 1.2.0.

**Question à poser** : Comment le détecter chez vous ?

**Durée** : 4 minutes.
:::

## Étude de cas : Honeycomb, 2023

- Question en anglais, requête exécutable
- Pas de discussion, actions annulables
- Analyser, corriger, puis exécuter
- 30 dollars d'API par mois
- 26,5 % contre 4,5 % : **corrélation**

::: notes
**À dire** : Les équipes ont choisi d'essayer. Seul un tirage au sort prouverait un effet.

**Question à poser** : Que prouve ce chiffre ?

**Durée** : 5 minutes.
:::

## À retenir

- Pas de mémoire : tout est renvoyé
- Raison de fin avant le texte
- Assembler, puis décoder
- Le schéma garantit la forme, pas la vérité
- Rien d'affiché : on peut réessayer

::: notes
**À dire** : Faire reformuler chaque ligne par une personne différente.

**Durée** : 3 minutes.
:::

## L'atelier

- Un appel complet, avec sa consommation
- La réponse au fil de l'eau
- Une fiche validée
- Annuler, reprendre, changer de fournisseur

::: notes
**À dire** : 26 tests, sept langages. Présenter les codes de sortie.

**Durée** : 2 minutes.
:::
