# Objectif de la démonstration

Montrer en une heure un entraînement qui réussit, puis ce qu'il a coûté au modèle. La salle doit repartir avec une question réflexe : « et le reste, sait-il encore le faire ? »

# Préparation

- La veille : construire l'image, puis lancer deux entraînements, avec et sans rejeu. Environ une demi-heure chacun sur quatre cœurs. Garder les résultats avec `atelier.sh sauver`.
- Le jour même : un terminal dans l'atelier (`atelier.sh ouvrir`), les deux modèles recopiés dans `/atelier/sorties`.
- Au tableau : la matrice $W$, $A$ et $B$ du cours, sans les résultats.

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 30 min | **Un entraînement LoRA et ses courbes** | | |
| 5 min | la salle calcule $Wx + B(Ax)$, puis $8 \times (576 + 1\,536)$ | (3, 2, 4, 4), puis 16 896 | sept nombres au lieu de douze |
| 5 min | `03_masque.py` | neuf jetons appris sur 41 | le jeton de fin |
| 5 min | lancer `entrainer.py --nom direct --rejeu 84 --epoques 1` | « 2 442 240 paramètres appris » | c'est le total calculé au tableau |
| 10 min | pendant qu'il tourne : la figure des deux validations, **légendes cachées** | la salle vote : on met en service ? | la grise avait déjà vu les tournures |
| 5 min | lire les pertes affichées, et diagnostiquer | elles baissent encore | sous-apprentissage : il fallait quatre époques |
| 30 min | **Le même modèle avant et après** | | |
| 5 min | `servir`, puis `demander origine` et `demander triage`, même ligne | du bavardage, puis une fiche | un seul modèle en mémoire |
| 10 min | « How many legs does a spider have? », au modèle sans rejeu. À essayer la veille : la graine compte | souvent une fiche, avec `spider` pour cible | l'oubli |
| 5 min | la même, au modèle avec rejeu | une phrase | 84 exemples |
| 10 min | le tableau de comparaison, ligne « sans IA » en dernier | silence | que recommandez-vous à Karim ? |

# Commandes

```bash
A=examples/27/workflows/adaptation/atelier.sh
$A servir avec-rejeu
$A demander origine "prod-web1 kernel: eth0: Link is Down"
$A demander triage  "prod-web1 kernel: eth0: Link is Down"
$A demander triage  "How many legs does a spider have?"
```

# Solution de repli

Les exemples 01, 05 et 07, et les trois mini-labs, marchent avec Python seul. Si l'entraînement est trop lent, sautez à la seconde partie avec les modèles de la veille : c'est elle qui marque.
