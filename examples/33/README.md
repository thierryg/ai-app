# Chapitre 33 : projet d'ingénierie et soutenance

| Dossier | Contenu |
|---|---|
| `exemples-cours/` | six calculs : une exigence qui se mesure, un choix, un coût, des menaces, une file d'attente, un planning |
| `dossier/` | huit documents à remplir, et trois exemples réels |
| `solution/` | le juge de la recette, en six langages |
| `workflows/recette/` | la recette : clone neuf, démarrage, tests, charge, journaux, restauration, six pannes, verdict |
| `incident/` | une recette verte, et fausse |
| `grille.md` | la note sur vingt |

## Lancer la recette

Il faut Docker et Compose. Aucun modèle n'est téléchargé : un modèle factice répond en 300 ms.

```bash
cd examples/33/workflows/recette
python3 passer.py                    # sur un clone neuf : seul ce qui est commité est testé
python3 passer.py --sur-place        # sur votre dossier de travail, pendant que vous corrigez
```

Compter deux minutes la première fois, une ensuite. À la fin, conteneurs, réseau et volume sont supprimés ; les images `cursus-recette-*` restent, pour aller plus vite la fois suivante. Le port 8171 se change avec `PORT_API`, le réseau avec `RESEAU_RECETTE`.

## L'incident surprise

```bash
python3 surprise.py demarrer
python3 surprise.py provoquer        # le formateur, ou le hasard
python3 surprise.py verifier         # 0 quand cinq questions de suite reçoivent leur réponse
python3 surprise.py reveler
python3 surprise.py arreter
```

La plateforme contient un mot de passe tiré au hasard à chaque démarrage. Elle n'écoute que sur votre poste.
