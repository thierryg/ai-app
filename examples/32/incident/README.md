# Incident : le modèle lit un texte absent de l'image (30 minutes)

**Le signalement.** Le magasin attend vingt-quatre prises de recharge pour voitures électriques. Il a reçu vingt-quatre lisses de barrière. Le fournisseur est formel : personne n'a jamais commandé de prises. La facture a été lue par un modèle, et tous les contrôles étaient verts.

| Fichier | Contenu |
|---|---|
| `journal.txt` | ce qui s'est passé, étape par étape |
| `image-envoyee.png` | l'image que le modèle a reçue, conservée par la passerelle |
| `regarder.py` | mesure la taille des caractères dans une image réduite |

1. Tous les nombres sont justes. Que contrôle l'arithmétique, et que ne contrôle-t-elle pas ?
2. Trouvez dans le journal la ligne qui explique tout. Elle n'est pas en erreur.
3. Ouvrez l'image envoyée, à sa taille réelle. Lisez la dernière ligne, puis mesurez :

```bash
python3 regarder.py image-envoyee.png --original 3508 --caractere 36
```

4. Proposez trois barrières, dont une qui aurait marché **sans** changer l'image.

Le journal est écrit pour l'exercice. La lecture, elle, est réelle : c'est celle d'un modèle de 4 milliards de poids devant cette image exacte.
