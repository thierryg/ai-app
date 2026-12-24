# Incident : un webhook reçu deux fois crée deux dossiers

```bash
python3 examples/19/incident/double.py
```

Trente minutes. L'équipe avait pourtant prévu une protection contre les doublons. Trouvez les **trois** défauts, puis comparez avec `double_corrige.py`.

1. Pourquoi l'expéditeur renvoie-t-il ? A-t-il tort ?
2. Que contient `ENVOIS_VUS`, et à quel moment ?
3. Le second envoi arrive cinq minutes plus tard, tout est calme. La protection fonctionne-t-elle ?
4. Dans la version corrigée, la file `A_FAIRE` vit en mémoire. Que perd-on si le programme s'arrête ? Le chapitre 20 reprend cette question.
