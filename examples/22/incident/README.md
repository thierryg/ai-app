# Incident : le premier mot se fait attendre, sans une seule erreur

Jeudi, 11 heures. Le support transmet trois messages : « l'agent est devenu lent ». Le tableau de bord affiche 0 % d'échec. Aucune livraison de l'agent depuis lundi.

Vous avez `signaux.jsonl` : tout ce que l'agent a envoyé au collecteur pendant vingt-quatre missions. **Vous n'avez pas le code.** Trente minutes.

1. Quand cela a-t-il commencé ? Avant ou après quelle mission ?
2. Où passe le temps en plus : l'agent, les outils, ou le modèle ? Dans l'attente, ou dans l'écriture ?
3. Le modèle reçoit-il plus de travail ?
4. Quelle grandeur a changé en même temps ? Que faut-il pour qu'elle change ainsi ?
5. Quel attribut manquait dans ces traces pour conclure en une minute ?

```bash
python3 examples/22/incident/analyser.py      # la solution, à lancer après avoir cherché
```

Ces signaux sont réels : Qwen3.5 4B sur une RTX A500, le 24 décembre 2026. Pour les refaire, lisez `enregistrer.py`. Les durées varient avec la charge de la machine.
