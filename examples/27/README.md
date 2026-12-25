# Chapitre 27 : adapter un modèle

| Dossier | Contenu | Image |
|---|---|---|
| `donnees/` | lignes de journaux fabriquées, questions ordinaires, rejeu | |
| `exemples-cours/` | sept exemples : décider, LoRA, masque, quatre bits, préférences, fusion, fédération | `adaptation` |
| `mini-labs/` | conversations, mémoire, surapprentissage | |
| `workflows/adaptation/` | adapter, évaluer, préférer, comparer, autoriser, servir | `adaptation` |
| `incident/` | le modèle adapté répond des fiches à tout | |
| `solution/` | le tri des données, en six langages | `langages` |

```bash
docker build -t cursus-ia/adaptation:1 docker/adaptation      # après cursus-ia/ia:1
python3 scripts/conteneur.py adaptation python3 examples/27/exemples-cours/02_lora.py
examples/27/workflows/adaptation/atelier.sh demarrer
python3 scripts/tester_exemples.py --chapitre 27
```

`donnees/rejeu.jsonl` a été écrit par le modèle d'origine : `python3 faire_rejeu.py > rejeu.jsonl`, dans l'image. `fabriquer.py` refait tout le reste, à l'identique.
