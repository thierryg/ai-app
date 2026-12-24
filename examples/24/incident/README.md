# Incident : un dossier de conformité contient cinq écarts

La société Lumen Emploi, **fictive**, vous envoie son dossier. « Tout est en ordre, l'outil ne signale presque rien. » Un auditeur passe lundi. Trente minutes.

Vous avez quatre fichiers : `registre.json`, `risques.json`, `analyse.md` et `decisions.csv`.

1. Lisez tout, **avant** de lancer l'outil. Notez ce qui vous gêne.
2. Lancez `python3 examples/24/outil/controler.py examples/24/incident --date 2026-12-25`. Combien d'écarts trouve-t-il ?
3. Il en reste d'autres. Que dit la finalité du premier système ? Que dit son classement ?
4. Ouvrez `decisions.csv`. La phrase sur le contrôle humain est-elle vraie ?
5. Classez les cinq écarts : lequel arrête le système **aujourd'hui** ?

```bash
python3 examples/24/incident/chercher.py      # la solution, à lancer après avoir cherché
```
