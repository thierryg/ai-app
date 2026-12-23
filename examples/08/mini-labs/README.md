# Mini-labs du chapitre 08

| Dossier | Sujet | Durée |
|---|---|---|
| `1-contrat` | Décrire un outil et observer le choix du modèle | 30 min |
| `2-erreur` | Renvoyer une erreur que le modèle sait exploiter | 30 min |
| `3-isolation` | Exécuter un outil dans un conteneur sans réseau | 30 min |

Complétez `depart.py`, puis testez depuis la racine du dépôt :

```bash
MODULE=depart python3 -m unittest discover -s examples/08/mini-labs/1-contrat
```

Les tests n'utilisent ni modèle ni Docker. Pour les essais réels du troisième, il faut Docker et l'image `cursus-ia/langages:1` :

```bash
cd examples/08/mini-labs/3-isolation
python3 corrige.py 'print(6 * 7)'
python3 corrige.py 'import urllib.request as u; u.urlopen("http://1.1.1.1", timeout=2)'
python3 corrige.py 'open("/etc/passwd", "a")'
python3 corrige.py 'while True: pass'
```
