# Chapitre 32 : vision, parole, images

| Dossier | Contenu |
|---|---|
| `exemples-cours/` | sept exemples sans aucun modèle : jetons d'une image, son en image, taux d'erreur, diffusion, latence, silence, provenance |
| `mini-labs/` | transcrire un enregistrement bruité, interroger un document, workflow ComfyUI |
| `workflows/assistant/` | une conversation vocale complète, en temps réel, micro et haut-parleur simulés |
| `workflows/vision/` | poser une question à une capture, lire une facture, mesurer les erreurs |
| `workflows/diffusion/` | fabriquer une image avec ComfyUI, depuis un programme |
| `incident/` | le modèle lit un texte absent de l'image |
| `solution/` | le meneur de conversation, en six langages |
| `tests/` | cinquante et un tests, communs aux six langages |
| `donnees/` | les réglages de la conversation, une conversation enregistrée |

L'atelier n'a besoin d'aucun modèle : le meneur se teste avec des événements écrits. Pour entendre et parler, `make image-voix` (Whisper et Piper, sur le processeur).

```bash
python3 scripts/tester_exemples.py --chapitre 32
```

## Avec un modèle qui voit

Le moteur du chapitre 05 lit des images si on lui donne le fichier de vision du modèle (`--mmproj`). Le nôtre vient de `unsloth/Qwen3.5-4B-GGUF`, fichier `mmproj-F16.gguf`, licence Apache 2.0. N'importe quel serveur compatible, avec un modèle de vision, convient.

```bash
export LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=4b-q4_k_m
cd examples/32
tar -c * | docker run --rm -i --network host -e LLM_BASE_URL -e LLM_MODEL cursus-ia/voix:1 \
    sh -c "tar -x && cd workflows/assistant && python3 assistant.py interruption.json"
```

`--network host` donne au conteneur l'accès au serveur de votre poste. Ne l'employez que pour ces programmes, que vous pouvez lire.
