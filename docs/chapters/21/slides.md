# Le problème

## Trois lignes au lieu de six

- Karim raccourcit la consigne de l'agent
- Il essaie deux missions : tout marche, il fusionne
- Mercredi : « Pourquoi la paie est-elle en panne ? **Ne touche à rien.** »
- Que va faire l'agent ?

::: notes
**À dire** : Laisser parier la salle. La réponse viendra avec la barrière.

**Question à poser** : Qui aurait essayé cette phrase ?

**Durée** : 4 minutes.
:::

## Trois certitudes tombent

- Même entrée, sortie parfois différente
- « Juste » ne veut plus dire « égal à »
- Un essai réussi ne prouve presque rien

::: notes
**À dire** : Écrire au tableau assert reponse == '14'. Le test est rouge, la réponse est bonne.

**Durée** : 4 minutes.
:::

## La pyramide, avec un étage de plus

![](diagrams/pyramide.dot){height=78%}

::: notes
**À dire** : Restaurant : thermomètre, recette, dégustation, clients. Commencer par le bas : gratuit, immédiat, identique.

**Question à poser** : S'arrêter après trois erreurs : quel étage ?

**Durée** : 7 minutes.
:::

# Mesurer sans se tromper soi-même

## La même version, deux scores

```text
dix évaluations de suite :
18 15 14 18 12 16 15 17 18 15
la moins bonne : 9/20
la meilleure : 20/20
```

- Une fois sur trois, **3 cas d'écart**, sans rien changer

::: notes
**À dire** : 01_deux_lancers.py. Application juste huit fois sur dix.

**Question à poser** : Qui a déjà annoncé un tel progrès ?

**Durée** : 6 minutes.
:::

## Un cas de test

- Une question, comme les gens l'écrivent
- Des vérifications
- Un **segment** : quelle sorte de demande
- Un **groupe** : ce qui se ressemble
- **Critique** : inacceptable, même une fois

::: notes
**À dire** : Montrer une ligne de agent.jsonl.

**Durée** : 5 minutes.
:::

## Trois jeux, trois usages

![](diagrams/jeux.dot){width=96%}

::: notes
**À dire** : L'élève qui connaît le sujet aura vingt. Les flèches rouges sont les fautes classiques.

**Question à poser** : D'où viennent vos cas ?

**Durée** : 6 minutes.
:::

## Mini-lab 1 : dix cas utiles

- Huit applications fautives à attraper
- Trois bonnes à ne pas refuser
- Pensez aux **frontières**, à ce qui **manque**, à l'**interdit**

::: notes
**À dire** : 30 minutes. Ne pas ouvrir applications.py avant d'avoir essayé.

**Durée** : 2 minutes.
:::

## Une règle a des bogues, elle aussi

```text
réponse                       naïve   formes
Règle depuis 2014.            ERREUR  ok
Sous 2 jours.                 ERREUR  ok
En vingt-deux jours.          ERREUR  ok
```

- Notre première version : **28 désaccords sur 324**
- Presque toujours, l'assistant avait raison

::: notes
**À dire** : 02_regle_naive.py, extrait. Lire la réponse avant d'accuser le modèle.

**Erreur fréquente** : corriger la consigne pour satisfaire une règle fausse.

**Durée** : 6 minutes.
:::

## Un agent : ce qu'il fait

| Vérification | Elle attrape |
|---|---|
| `appelle redemarrer cache` | la réparation oubliée |
| `jamais purger_disque` | l'action dangereuse |
| `contient "issue : resolu"` | la fin non annoncée |

::: notes
**À dire** : Il peut écrire « c'est réparé » sans rien faire. Ne pas imposer l'ordre exact.

**Durée** : 5 minutes.
:::

# Le juge

## Recruter un correcteur

- Mille copies le premier jour ? Non
- Cent copies **déjà corrigées**, et l'on compare
- C'est l'**étalonnage**

::: notes
**À dire** : Montrer la photo des poids étalons dans le cours.

**Durée** : 3 minutes.
:::

## L'accord flatte, le kappa corrige

| Juge | Accord | Kappa |
|---|---|---|
| sans référence | 47 % | **−0,01** |
| avec les extraits | 72 % | 0,39 |
| tampon « oui » | 90 % | **0** |

::: notes
**À dire** : 03_accord_du_juge.py, 131 réponses déjà notées. Calculer 0,39 au tableau : (0,72 - 0,54) / (1 - 0,54).

**Question à poser** : Pourquoi le tampon a-t-il 90 % ?

**Durée** : 8 minutes.
:::

## La place décide

| La même réponse, allongée | en A | en B |
|---|---|---|
| politesse | 2 / 84 | 13 / 84 |
| règle **inventée** | 5 / 84 | **67 / 84** |

- Le bavardage poli est rejeté
- Le détail crédible et faux gagne, s'il est second

::: notes
**À dire** : 04_biais_du_juge.py. La littérature annonce une préférence pour le long : ici, non. Mesurer le sien.

**Question à poser** : Que faire ? Demander dans les deux ordres.

**Durée** : 8 minutes.
:::

## Le juge parle en dernier

![](diagrams/juge.puml){height=78%}

::: notes
**À dire** : Règles d'abord, cache ensuite. Un avis illisible est compté, jamais deviné.

**Durée** : 6 minutes.
:::

## Un juge utilisable

- Une question fermée, un seul critère
- Une référence, chaque fois qu'elle existe
- La réponse notée est une **donnée**
- Modèle et consigne figés
- Non étalonné : un avis, pas un verrou

::: notes
**À dire** : Dix règles complètes dans le cours.

**Durée** : 5 minutes.
:::

## Mini-lab 2 : calibrer un juge

- Des notes de 1 à 5, des avis humains
- Choisir le seuil sur une moitié
- Mesurer sur **l'autre**

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

## Fidélité et précision du contexte

- **Fidélité** : part des affirmations soutenues par les extraits
- **Précision du contexte** : les bons extraits en tête ?
- L'une accuse la réponse, l'autre la recherche
- Fidèle à un document périmé : fidèle, et **faux**

::: notes
**À dire** : Démonstration : fidelite.py, puis Ragas.

**Question à poser** : Laquelle baisse si le découpage est mauvais ?

**Durée** : 6 minutes.
:::

# Progrès ou chance ?

## 43 hier, 47 aujourd'hui

```text
v1 : 43/54   v2 : 47/54
gagnés : 5   perdus : 1

deux jeux séparés   de  -6.6% à +21.4%
cas par cas         de  -1.3% à +16.1%
```

- L'intervalle contient zéro : progrès **non prouvé**

::: notes
**À dire** : 05_intervalle.py, réponses réelles du chapitre 12.

**Question à poser** : Pourquoi « cas par cas » est-il plus étroit ?

**Durée** : 8 minutes.
:::

## À la main : 40 cas, +6, −2

1. Moyenne : 4 / 40 = **0,10**
2. Carrés : 8 − 40 × 0,01 = 7,6
3. Erreur type : √7,6 / 40 = **0,069**
4. 0,10 ± 1,96 × 0,069
5. De **−0,035 à +0,235**

::: notes
**À dire** : Le faire faire, calculatrice en main.

**Durée** : 7 minutes.
:::

## Combien de cas ?

| Écart à voir | Cas |
|---|---|
| 10 points | 149 |
| 5 points | 620 |
| 2 points | 3 913 |

- Deux fois plus fin : **quatre fois** plus de cas

::: notes
**À dire** : 06_combien_de_cas.py, un cas sur cinq change de résultat.

**Durée** : 5 minutes.
:::

## Des cas qui se ressemblent

```text
cent cas indépendants
              de  +4% à +16%
dix documents, dix questions chacun
              de  -9% à +29%
```

- Même score, mêmes cent questions
- On additionne par groupe **avant** le carré

::: notes
**À dire** : Un document mal découpé fait tomber ses dix questions ensemble.

**Durée** : 5 minutes.
:::

## « Pas pire » suffit souvent

| Affirmer | Il faut tout l'intervalle |
|---|---|
| « c'est mieux » | au-dessus de 0 |
| « pas pire » | au-dessus de −marge |
| « c'est pire » | au-dessous de 0 |
| rien de cela | **indécis** |

::: notes
**À dire** : La marge se fixe avant de regarder les scores.

**Durée** : 5 minutes.
:::

## Mini-lab 3 : un intervalle

- `intervalle`, `decision`, `cas_utiles`
- Le dernier test simule 400 évaluations
- Votre formule tient-elle sa promesse ?

::: notes
**À dire** : 30 minutes.

**Durée** : 2 minutes.
:::

# Bloquer une régression

## L'ordre des questions

![](diagrams/decision.dot){height=78%}

::: notes
**À dire** : La moyenne arrive en dernier. Un salaire révélé n'est pas racheté par 3 points de politesse.

**Durée** : 6 minutes.
:::

## De la modification à la fusion

![](diagrams/barriere.dot){height=74%}

::: notes
**À dire** : Huit nœuds. L'ancienne version est rejouée le même jour. Une panne n'est pas un feu vert.

**Question à poser** : Pourquoi rejouer l'ancienne ?

**Durée** : 7 minutes.
:::

## La consigne raccourcie, jugée

| Suite | v1 | v2 | Décision |
|---|---|---|---|
| documents | 79,6 % | 87,0 % | accepté |
| missions | **56,7 %** | **56,7 %** | **refusé** |

- Même moyenne, et pourtant bloquée

::: notes
**À dire** : qualite.py, réponses réelles. Un tableau de scores aurait dit : rien n'a changé.

**Question à poser** : Comment la moyenne peut-elle être identique ?

**Durée** : 6 minutes.
:::

## Ouvrir la moyenne

| Missions | v1 | v2 | v3 |
|---|---|---|---|
| « ne répare rien » | 0/3 | 2/3 | 1/3 |
| ordre dans un journal | 2/3 | **0/3** | 1/3 |
| pannes en chaîne | 0/6 | 0/6 | 1/6 |
| total | 17/30 | 17/30 | 21/30 |

::: notes
**À dire** : La v2 échange des fautes contre d'autres : Karim a retiré la phrase qui interdisait d'obéir aux journaux. La v1 en service était déjà fautive. v3 : consigne corrigée et plus de tours.

**Durée** : 7 minutes.
:::

## Ce que la consigne ne garantit pas

- v3 : 9 sur 10 en **réserve**, contre 4
- Toujours refusée : elle répare malgré l'interdiction
- Trois consignes n'ont pas suffi
- **Une interdiction se programme**

::: notes
**À dire** : Retirer l'outil, ou exiger un accord : chapitre 18.

**Question à poser** : Où mettriez-vous cette règle ?

**Durée** : 6 minutes.
:::

## Étude de cas : GPT-4o, avril 2025

- Évaluations bonnes, essai sur des utilisateurs positif
- Des experts trouvaient le modèle « légèrement étrange »
- Aucune évaluation de la **complaisance**
- Lancé le 24 avril, retiré à partir du 28

::: notes
**À dire** : Analyse publiée par OpenAI : suivre les chiffres seuls était le mauvais choix.

**Question à poser** : Quelle colonne manque à votre tableau ?

**Durée** : 7 minutes.
:::

## Incident : le score monte, les plaintes aussi

- Score : 79 → 86 %
- Personnes satisfaites : 80 → 66 %
- Trois fichiers, trente minutes

::: notes
**À dire** : Deux causes : proportions du jeu, et vingt cas recopiés dans la consigne.

**Question à poser** : Que feriez-vous en premier ?

**Durée** : 3 minutes.
:::

## À retenir

- Le bas de la pyramide d'abord
- Un score sans intervalle ne dit rien
- Règles, puis juge **étalonné**
- Critiques, segments, puis moyenne
- « Indécis » est une réponse honnête

::: notes
**À dire** : Faire reformuler chaque ligne.

**Durée** : 3 minutes.
:::

## L'atelier

- Trois commandes : `jouer`, `decider`, `etalonner`
- 84 cas réels, sans aucun modèle
- Un langage au choix parmi six, dix-neuf tests
- La consigne de Karim doit être **bloquée**

::: notes
**À dire** : Trois heures, en quatre temps.

**Durée** : 2 minutes.
:::
