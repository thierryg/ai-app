# Prêt, ou presque

## Notre propre examen

```text
{"verdict": "à compléter", "tenues": 6, "exigences": 7,
 "ouvertes": 1, "reste": ["E6", "M3", "D1"]}
```

- Des centaines de tests passaient
- La base tombe : l'assistant raccroche

::: notes
**À dire** : Sortie réelle, sur le fil rouge. Chaque test vérifiait une pièce ; personne n'avait interrogé l'ensemble.

**Question à poser** : Comment est-ce possible avec autant de tests ?

**Durée** : 3 minutes.
:::

## Vingt-quatre ateliers

![](diagrams/parcours.dot){width=100%}

::: notes
**À dire** : Plus de la moitié du chemin vient après la revue. À la revue, on renonce à quelque chose, par écrit.

**Durée** : 3 minutes.
:::

## Ce que vous rendez

- Un dépôt qui démarre d'un clone neuf
- Huit documents, courts
- Vingt minutes, dont une panne
- La grille est connue aujourd'hui

::: notes
**À dire** : Distribuer grille.md. Lire les deux motifs éliminatoires.

**Durée** : 3 minutes.
:::

# Promettre

## Comment saurons-nous que c'est faux ?

- « Rapide et robuste » : refusée
- « 95 % en moins de 4 s, à 10 personnes » : acceptée
- « Jamais sans accord : test A7 » : acceptée

::: notes
**À dire** : 01_exigence.py : un programme qui ne comprend rien au français arrête déjà la plupart des mauvaises exigences.

**Question à poser** : Réécrivez : « l'interface doit être simple ».

**Durée** : 5 minutes.
:::

## De quoi dépend la décision ?

| | Total |
|---|---|
| API hébergée | 6,18 |
| **Modèle local** | **6,91** |
| Hybride | 6,45 |

- « Données chez nous » de 3 à 2 : l'API gagne

::: notes
**À dire** : 02_choix.py. Notes inventées. Le tableau ne décide pas, il montre de quoi l'on doit discuter.

**Question à poser** : C'est objectif, puisque c'est calculé ?

**Durée** : 4 minutes.
:::

## Compter les heures

- Égalité à **115 200** questions par mois
- Sans compter les heures : **72 000**

::: notes
**À dire** : 03_couts.py, prix d'exemple. On croit gagner bien avant de gagner vraiment.

**Durée** : 3 minutes.
:::

## Une parade sans test

```text
promise    9  un agent boucle et vide le budget
ouverte    8  le fournisseur du modèle est en panne
prouvée   16  un document contient un ordre caché
```

- À partir de 15 : aucune signature ne suffit

::: notes
**À dire** : 04_menaces.py. Promise : la parade existe, personne ne l'a essayée.

**Durée** : 4 minutes.
:::

## L'attente explose avant la limite

![](images/charge.png){height=62%}

::: notes
**À dire** : La caisse du magasin : les clients arrivent par paquets. Ne pas remplir une place à plus de 70 % environ. Simulation, 05_charge.py.

**Question à poser** : À dix-neuf demandes par minute sur vingt possibles, combien attend-on ?

**Durée** : 5 minutes.
:::

# Relier

## Les pièces, et leurs liens

![](diagrams/plateforme.dot){width=100%}

::: notes
**À dire** : Aucune pièce nouvelle. Refuser celles qui ne servent aucune exigence.

**Question à poser** : Laquelle retireriez-vous ?

**Durée** : 4 minutes.
:::

## Que voit l'utilisateur ?

| Si ceci tombe | Il voit |
|---|---|
| le modèle | « réessayez », tout de suite |
| la recherche | « pas d'accès aux documents » |
| la console | sa demande attend |
| les traces | rien |

::: notes
**À dire** : La colonne la plus difficile du dossier. Une case vide est un test à écrire.

**Durée** : 3 minutes.
:::

## Tout pend à une exigence

![](diagrams/preuve.dot){width=100%}

::: notes
**À dire** : De droite à gauche. Une preuve ne vaut que sur la version livrée.

**Durée** : 3 minutes.
:::

# Prouver

## Du clone au verdict

![](diagrams/recette.dot){height=48%}

::: notes
**À dire** : Une commande, deux minutes. Ce qui n'est pas dans Git n'existe pas.

**Durée** : 4 minutes.
:::

## Trois passages

| | 1 | 2 | 3 |
|---|---|---|---|
| Base arrêtée | **rien** | 503 | 503 |
| Base gelée | **rien, 30 s** | 503, 5 s | 503, 5 s |
| Modèle très lent | 503, **0 s** | 201, **25 s** | 503, 8 s |
| Verdict | à compléter | à compléter | **recevable** |

::: notes
**À dire** : Mesuré le 25 décembre 2026. Entre 1 et 2, l'API est corrigée. Entre 2 et 3, un délai passe de 60 à 8 secondes.

**Question à poser** : Regardez la troisième ligne : rien n'avait changé pour elle.

**Durée** : 5 minutes.
:::

## Verte, et fausse

![](diagrams/incident.puml){height=64%}

::: notes
**À dire** : Le modèle lent démarrait encore. On a mesuré une porte fermée. Une seule option manquait : --wait.

**Question à poser** : Comment savoir en 0,0 seconde qu'un modèle est lent ?

**Durée** : 5 minutes.
:::

## GOV.UK Chat

- Trois phases internes, puis douze personnes, puis mille invitées
- Près de 70 % : « utile »
- Pas assez **exact** pour GOV.UK
- Certains ne croyaient pas au risque

::: notes
**À dire** : Rapport du 18 janvier 2024, 157 réponses à l'enquête. Le site officiel inspire confiance, donc le seuil monte.

**Question à poser** : 70 % d'avis favorables. Vous publiez ?

**Durée** : 4 minutes.
:::

## Vingt minutes

![](diagrams/soutenance.dot){width=100%}

::: notes
**À dire** : La panne se joue en direct. Finir par ce qui ne marche pas.

**Durée** : 2 minutes.
:::

## À retenir

- Une exigence dit comment elle serait fausse
- Une décision nomme ce qu'elle a écarté
- Une preuve vaut pour une version
- Arrêtée refuse, gelée se tait
- Relisez aussi les lignes vertes

::: notes
**À dire** : Dernière slide de cours de la formation. Laisser les équipes choisir leur sujet.

**Durée** : 2 minutes.
:::
