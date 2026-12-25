# Contexte

L'équipe de Karim reçoit 40 000 lignes de journaux par jour. Chacune doit devenir une fiche, avec les codes de la maison. Un petit modèle tourne déjà sur place, sans carte graphique. On vous demande s'il faut l'adapter. **On ne vous demande pas de l'adapter coûte que coûte.**

# Objectifs

- Mesurer ce que l'on obtient sans rien entraîner.
- Construire un jeu d'exemples propre, coupé honnêtement.
- Adapter un modèle de 135 millions de poids avec LoRA.
- Comparer à une bonne consigne, à un RAG, et à une méthode sans IA.
- Décider, et savoir défendre la décision.

# Prérequis

- Les mini-labs du chapitre 27.
- Docker, et l'image `adaptation` : `make images`, ou `docker build -t cursus-ia/ia:1 docker/ia` puis `docker build -t cursus-ia/adaptation:1 docker/adaptation`. Comptez 2,6 Go.
- Aucune carte graphique. Un entraînement complet prend environ une demi-heure sur quatre cœurs. **Lancez-le, puis avancez sur la suite.**

# Architecture de départ

```bash
A=examples/27/workflows/adaptation/atelier.sh
COEURS=4 $A demarrer && $A ouvrir
```

| Fichier de `donnees/` | Contenu |
|---|------|
| `brut.jsonl` | 608 lignes annotées, telles qu'on les reçoit |
| `varie.jsonl` | 600 lignes propres, onze tournures par code |
| `repetitif.jsonl` | 600 lignes propres, deux tournures par code |
| `facile.jsonl`, `validation.jsonl` | deux validations. Trouvez ce qui les distingue |
| `test.jsonl` | 180 lignes. **À ouvrir une fois, à la fin** |
| `general.jsonl`, `rejeu.jsonl` | questions ordinaires ; réponses du modèle d'origine à d'autres questions |
| `ailleurs.jsonl` | des lignes qu'aucun code ne couvre |

# Contrat d'entrée et de sortie

| Élément | Attendu |
|-----|------------|
| `trier` | une conversation ou un refus par ligne, puis un bilan. Codes et ordre : « Référence technique » du cours |
| Réglages de `trier` | `TEST` (fichier du test), `MAX` (20), `MIN` (10) ; code 2 si l'un est illisible |
| Fiche | un objet JSON, avec `code`, `target`, `urgency`, dans cet ordre |
| Côté d'une tournure | empreinte FNV-1a sur 32 bits, multiple de 5 : validation |
| Compte rendu | un tableau de comparaison, une décision, une phrase de regret : ce que vous n'avez pas pu mesurer |

# Travail demandé

## Découverte

**45 minutes : mesurer le modèle de départ.**

1. Posez-lui une ligne, avec la consigne courte, puis avec la liste des codes, puis avec quatre exemples. Notez trois réponses, sans les commenter.
2. Lancez `evaluer.py origine`. Que sait-il faire ? Que ne sait-il pas ?
3. Lancez `comparer.py --jeu validation.jsonl`. Une méthode n'utilise aucune IA générative. Où est-elle bonne ? Où échoue-t-elle, et pourquoi ?

## Application

**45 minutes : construire et contrôler les données.** Écrivez `trier`, dans le langage de votre choix. Commencez par `tournure`. Passez `brut.jsonl`. Lisez dix refus : lesquels auraient fait le plus de dégâts ?

**45 minutes : entraîner avec LoRA.** Avant de lancer, calculez le nombre de paramètres appris. Lancez `entrainer.py --nom premier`. Pendant qu'il tourne, dessinez les deux courbes que vous attendez. Puis évaluez : métier, **et** culture générale. Corrigez ce qui doit l'être.

**45 minutes : comparer à un bon prompt.** Donnez sa chance à la consigne : réécrivez-la, changez ses exemples. Vous avez trente minutes, comme un vrai collègue en aurait. Règle du jeu : on ne regarde que la validation.

**30 minutes : comparer à un RAG.** Ici, « chercher » veut dire : trouver les lignes déjà annotées qui ressemblent à la nouvelle. Combien en donner ? Que se passe-t-il si les six se ressemblent trop ? Ouvrez ensuite le test, une seule fois, pour toutes les méthodes.

## Approfondissement

**30 minutes : optimiser les préférences avec DPO.** Le modèle donne toujours un code, même à « l'imprimante n'a plus de papier ». Apprenez-lui à dire « aucun ».

1. Lancez `preferer.py --depart premier`. Mesurez les lignes étrangères refusées, et les bonnes lignes refusées à tort.
2. La marge monte-t-elle ? Le modèle refuse-t-il ? Expliquez l'écart avec `probabilite.py premier prefere`.
3. L'option `--refus 40` de `entrainer.py` montre des refus parmi les exemples. Prédisez le résultat, puis laissez tourner.

**Travail personnel, 3 heures** : terminez `trier` dans un second langage. Puis ajoutez un treizième code, avec cinquante exemples. Combien de temps a pris l'entraînement ? Et les exemples ?

# Critères de réussite

- [ ] Le nombre de paramètres affiché est celui de votre calcul.
- [ ] Aucune tournure n'est des deux côtés.
- [ ] Vous avez mesuré l'oubli, et vous l'avez réduit.
- [ ] Le test n'a servi qu'une fois.
- [ ] Votre tableau contient une ligne « sans IA ».
- [ ] Les 29 tests communs passent.
- [ ] Vous pouvez dire à Karim : « je recommande… », même si la réponse n'est pas l'adaptation.

# Commande de test

```bash
SOLUTION=examples/27/solution/python3 python3 -m unittest discover -s examples/27/tests
python3 scripts/tester_exemples.py --chapitre 27 --langage golang
python3 scripts/tester_exemples.py --chapitre 27          # tout, dont le chemin entier en miniature : quelques minutes
```

# Durée par étape

| Étape | Durée |
|---|---|
| Modèle de départ | 45 min |
| Données | 45 min |
| LoRA | 45 min |
| Consigne | 45 min |
| RAG et test | 30 min |
| DPO | 30 min |

# Indices

::: {.indice titre="La tournure"}
Machine, puis cible, puis majuscules, puis chiffres : dans cet ordre. Une cible comme `eth0` contient un chiffre, et parfois une majuscule. Si vous commencez par les chiffres, vous ne la retrouverez plus.
:::

::: {.indice titre="Il trie bien, mais répond des fiches à tout"}
Demandez-vous combien de fois, dans vos exemples, une question ordinaire a reçu une réponse ordinaire. Puis cherchez l'option `--rejeu`.
:::

::: {.indice titre="La perte baisse, et rien n'est juste"}
De combien baisse-t-elle ? Comparez avec un pas d'apprentissage dix fois plus grand.
:::

::: {.indice titre="Mon C++ et mon Python ne coupent pas pareil"}
`std::hash`, `hash()` de Python et le hachage de Rust changent d'une machine ou d'un lancement à l'autre. FNV-1a, non. Et l'empreinte porte sur les octets UTF-8.
:::
