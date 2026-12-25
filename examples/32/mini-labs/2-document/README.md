# Mini-lab 2 : interroger un document image (30 minutes)

`lectures/` contient quatre vraies réponses d'un modèle de vision de 4 milliards de poids, devant des pages numérisées. Trois pages lui sont arrivées réduites à 500 points de haut. Certaines lectures sont fausses. Lesquelles ?

```bash
python3 controler.py lectures/*.json
```

Le contrôle fourni accepte tout ce qui a la bonne forme. Il dit donc « rien à signaler » partout.

1. Complétez `depart.py` : une facture se vérifie **elle-même**. Quantité, prix, montant, total.
2. Une lecture passe encore, et pourtant un article est faux. Lequel ? Comparez avec `catalogue.txt`.
3. Le modèle avait le droit de répondre `null`. Combien de fois l'a-t-il fait ?

```bash
python3 controler.py --module corrige lectures/*.json
```

Point de contrôle : trois lectures à revoir, une acceptée, et une raison pour chacune.

Pour aller plus loin, avec un modèle : relancez une seule lecture douteuse sur la zone agrandie (`workflows/vision/lire_facture.py`).
