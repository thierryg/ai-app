# Objectif de la démonstration

Montrer qu'une page numérisée devient un document structuré, puis qu'un même corpus répond plus ou moins bien selon son découpage.

# Préparation

- Image d'extraction construite avec `make images` (3 Go).
- Deux fenêtres : le PDF à gauche, le terminal à droite.
- Lancez une première conversion avant la séance.

# Déroulé

**Partie 1, 30 minutes : un PDF numérisé devient un document structuré.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | ouvrir `procedure-scan.pdf`, essayer de sélectionner du texte | rien à sélectionner | une photo, pas un texte |
| 5 min | `pdftotext` sur ce fichier | page vide, code 0 | zéro mot est un signal |
| 10 min | `mesures/extraction.py` | titres et tableau reconstruits | mise en page, OCR, tableau |
| 5 min | chercher l'erreur dans le tableau | « EE » au lieu de « 2 » | laisser les étudiants trouver |
| 5 min | montrer `zones.png` | second bloc lu trop tard | l'ordre de lecture est deviné |

```bash
python3 scripts/conteneur.py extraction python3 examples/10/mesures/extraction.py
```

**Partie 2, 30 minutes : le même corpus découpé de trois façons.**

| Durée | Commande ou geste | Résultat attendu | À expliquer |
|----|----------|--------|----------|
| 5 min | lire `surveillance.md` à voix haute | P1 : 15 minutes | la réponse est dans une ligne |
| 10 min | `04_decouper.py` | tableau coupé, puis entier | où est passée la réponse ? |
| 10 min | `mesures/decoupage.py` | 16, 20 puis 29 sur 30 | la réponse coupée est introuvable |
| 5 min | changer 40 en 60, relancer | un autre score | mesurer, ne pas deviner |

# Solution de repli

Sans Docker, la partie 2 fonctionne avec Python seul. Pour la partie 1, le cours contient l'image des zones, le tableau des mesures et la sortie de Docling avec son erreur.
