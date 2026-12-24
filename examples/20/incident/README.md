# Incident : un paiement simulé est exécuté deux fois

```bash
python3 examples/20/incident/double_paiement.py
```

Trente minutes. La banque respecte pourtant les clés d'idempotence, et le programme en envoie une.

1. Combien de clés la banque a-t-elle reçues ? Où naissent-elles ?
2. L'essai 1 a « échoué ». Qu'est-il devenu ?
3. Un collègue propose `maximum_attempts=1`. Que se passe-t-il alors quand la réponse se perd ?
4. Corrigez, puis comparez avec `double_paiement_corrige.py`. Le délai est toujours trop court : est-ce grave ?
