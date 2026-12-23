# Incident : un service lent épuise les connexions de tous les autres

**Durée : 30 minutes.** Le support écrit : « La page de profil met plusieurs secondes à s'afficher. Personne n'a modifié son code. »

```bash
python3 examples/02/incident/service.py
```

## Votre mission

1. Lire le tableau affiché. Quelle route est lente ? Laquelle devrait l'être ?
2. Calculer, avec la loi de Little, combien de connexions il faudrait. Comparer avec la réserve.
3. Expliquer comment une route saine est touchée.
4. Corriger, puis comparer avec `service.py --corrige`.
5. Rédiger cinq lignes : symptôme, cause, correction, preuve, prévention.

Question finale : la correction fait échouer toutes les recommandations. Est-ce acceptable ? Que doit afficher la page ?
