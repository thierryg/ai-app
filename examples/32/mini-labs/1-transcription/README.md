# Mini-lab 1 : transcrire un enregistrement bruité (30 minutes)

Cinq messages laissés sur le répondeur du parking. Le premier est propre, le dernier ne contient personne.

```bash
# à la racine du dépôt
python3 scripts/conteneur.py voix python3 examples/32/mini-labs/1-transcription/essayer.py depart
```

1. Lisez les textes **avant** les taux d'erreur. Lequel vous aurait trompé ?
2. Ouvrez `depart.py`. Quatre réglages, tous mal choisis. Changez-en **un seul** à la fois, et notez l'effet.
3. Le dernier message : que doit rendre votre fonction quand personne n'a parlé ?

Point de contrôle : aucun message inventé, et le numéro de dossier exact.

Pour aller plus loin : le taux d'erreur baisse, mais le mot important est-il juste ?
