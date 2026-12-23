# Incident : le modèle a été retiré pendant la nuit

**Durée : 30 minutes.** Le support écrit : « Depuis ce matin, l'assistant répond que le service est surchargé. La page d'état du fournisseur est pourtant verte. »

```bash
python3 examples/34/incident/service.py
```

## Votre mission

1. Lire les deux réponses. Qu'est-ce qui a changé entre 23 h 59 et 0 h 01 ?
2. Trouver le code d'erreur réellement reçu, puis la ligne du programme qui le cache.
3. Dire pourquoi les trois essais étaient inutiles.
4. Corriger, puis comparer avec `service.py --corrige`.
5. Rédiger cinq lignes : symptôme, cause, correction, preuve, prévention.

Question finale : le modèle de secours répond, mais personne ne l'a évalué sur vos cas. Est-ce acceptable ? Pendant combien de temps ?
