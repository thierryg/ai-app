# Incident du chapitre 07

Lundi, une personne « nettoie » le prompt de tri. Trois retouches partent ensemble :

- `titres` : la consigne reçoit des titres Markdown ;
- `deplacer` : la phrase de format passe à la fin ;
- `exemples` : les cinq exemples sont retirés, « les règles suffisent ».

Mardi, une demande sur cinq n'a plus de catégorie. Le dossier `rapports/` contient les réponses réelles du modèle pour les huit combinaisons, sur 60 cas. Aucun modèle n'est nécessaire.

```bash
python3 examples/07/solution/python3/banc.py comparer \
  examples/07/incident/rapports/reference.json examples/07/incident/rapports/titres+deplacer+exemples.json
python3 examples/07/incident/analyser.py      # corrigé
```

`enregistrer.py` refait les mesures avec un modèle local. Vos nombres varieront un peu.
