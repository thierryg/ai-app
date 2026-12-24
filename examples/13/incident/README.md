# Incident du chapitre 13

Le rapport de nuit annonce des services réparés. Au matin, des clients appellent. `releve.jsonl` contient 18 missions réelles, faites par Qwen3.5 4B avec une consigne courte et **sans contrôle de fin**. Pour chacune : la demande, le compte rendu, les appels, et l'état réel du service après la mission.

Dans dix de ces missions, le service redémarre, puis meurt aussitôt, faute de mémoire. L'outil répond pourtant « commande de démarrage envoyée ».

```bash
python3 examples/13/incident/analyser.py
```

Lisez d'abord le relevé vous-même, mission par mission. Pour en produire un autre avec votre modèle, voyez `produire.py` : `sans` ou `avec` le contrôle de fin.
