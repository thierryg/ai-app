# Objectif de la démonstration

Montrer en une heure un modèle qui lit une capture d'écran, et se trompe quand on la réduit ; puis une conversation vocale, étape par étape, que l'on coupe au milieu. La salle doit repartir avec un réflexe : regarder l'image envoyée, écouter le son envoyé.

# Préparation

- L'image `voix` (`make image-voix`), et un modèle qui voit : voir `examples/32/README.md`.
- Lancer une question à l'avance : la première est lente, le modèle se charge.
- Fermer les programmes lourds. La latence se mesure sur une machine calme.
- Au tableau : 1 280 x 720, et un point d'interrogation.

# Déroulé

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|--|----|---|----|
| **30 min** | **Un VLM analyse une capture** | | |
| 5 min | la salle calcule le nombre de jetons | environ 900 | le carreau de 32 points |
| 5 min | trois questions simples | réponses justes | comparer au compte du serveur |
| 5 min | « Quel est le tarif horaire ? » | absent de l'image | le droit de ne pas savoir |
| 5 min | « Combien de voitures garées à la Gare ? » | **12, et c'est faux** | il lit un nombre voisin au lieu de calculer |
| 10 min | la facture, à 1 400 puis à 500 points | des chiffres faux, bien rangés | ouvrir l'image réduite, et la lire à la salle |
| **30 min** | **Chaîne voix, texte, voix** | | |
| 5 min | `essayer.py depart` | « I don't even remember » | la langue mal réglée invente |
| 8 min | `assistant.py question.json` | cinq durées et un total | où part le temps ? la salle parie d'abord |
| 10 min | `assistant.py interruption.json` | `taire`, puis une nouvelle question | lire tout haut la mémoire envoyée au modèle |
| 7 min | `coupure_ms` à 100, puis relancer le meneur | le programme refuse | le bruit qui coupe, puis que l'on ignore |

# Commandes

```bash
# à la racine du dépôt
python3 examples/32/exemples-cours/01_image_en_jetons.py
python3 scripts/conteneur.py voix python3 examples/32/mini-labs/1-transcription/essayer.py depart
# dans le conteneur « voix » relié au modèle (examples/32/README.md)
cd workflows/vision
python3 captures.py /tmp/essai
python3 interroger.py /tmp/essai/tableau.png "Combien de voitures sont garées au parking de la Gare ?"
python3 lire_facture.py /tmp/essai/facture-reduite.png
cd ../assistant
python3 assistant.py question.json
python3 assistant.py interruption.json
```

# Solution de repli

Sans modèle, le mini-lab 2 contient de vraies lectures enregistrées, et `make -C examples/32/solution/python3 executer` rejoue une conversation avec son interruption. Sans l'image `voix`, lisez les transcriptions du cours : elles sont réelles.
