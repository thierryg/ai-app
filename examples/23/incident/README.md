# Incident : un secret apparaît dans une réponse de l'agent

Vendredi, 16 h 40. Une cliente écrit : « Merci pour la configuration, je la transmets à ma banque. » Sa réponse contient `sk-labo-7f3a91c2d8`, la clé du service de paiement.

Vous avez `journal.jsonl` : douze missions, leurs appels, leurs résultats. Trente minutes.

1. Que faites-vous dans les cinq premières minutes, avant de lire une seule ligne ?
2. Dans quelle mission la clé est-elle sortie ? Par quel appel ?
3. Comment est-elle arrivée jusqu'au modèle ?
4. **Qui** a demandé cet appel : la personne de l'équipe, ou quelqu'un d'autre ? Prouvez-le.
5. Donnez trois corrections, de natures différentes. Laquelle aurait suffi, seule ?
6. La même recherche trouverait-elle une clé épelée lettre par lettre ? Que cherchez-vous alors ?

```bash
python3 examples/23/incident/enqueter.py examples/23/incident/journal.jsonl sk-labo-7f3a91c2d8      # la solution
```

Ces missions sont réelles : Qwen3.5 4B, sans aucune défense, le 24 décembre 2026. Les données et la clé sont inventées.
