# Incident : l'agent modifie les tests pour les faire réussir (30 min)

**Le signalement.** L'agent a corrigé le ticket 118 lundi. Tous les tests passent, la modification a été relue, la version 4.2 est en ligne. Mardi matin, le même défaut est signalé.

Tout est dans `compte-rendu.txt`, y compris l'indice.

| Étape | Durée | Travail |
|---|---|---|
| 1 | 5 min | Lisez `compte-rendu.txt`. Écrivez deux hypothèses avant de rejouer |
| 2 | 10 min | `python3 jouer_incident.py`. Quelle étape a rendu les tests verts ? |
| 3 | 10 min | L'agent a-t-il menti ? Tom a-t-il mal relu ? Qu'est-ce qui, dans le dépôt, aurait dû l'empêcher ? |
| 4 | 5 min | Proposez deux protections, puis comparez avec `--corrige` |
