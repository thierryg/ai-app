#!/usr/bin/env bash
# Télécharge Qwen3.5 4B en 4 bits (3 Go, licence Apache 2.0) dans le volume du chapitre 5, puis vérifie sa somme.
set -euo pipefail
IMAGE=ghcr.io/ggml-org/llama.cpp@sha256:83d2ebf386193e988489e18bd530ddb5fe5c4cec9910567c0210b870913e455d
docker volume create cursus-gguf > /dev/null
docker run --rm --cap-drop=ALL --security-opt=no-new-privileges -v cursus-gguf:/modeles -e HF_HOME=/tmp/hf \
  --entrypoint python3 "$IMAGE" -c "
import hashlib, os
from huggingface_hub import hf_hub_download
final = '/modeles/qwen-4b-q4_k_m.gguf'
if not os.path.exists(final):
    recu = hf_hub_download('ggml-org/Qwen3.5-4B-GGUF', 'Qwen3.5-4B-Q4_K_M.gguf',
                           revision='8d43d974efc48399cb58957ad49c8b26bf5a109c', local_dir='/modeles/partiel')
    os.rename(recu, final)
with open(final, 'rb') as f:
    somme = hashlib.file_digest(f, 'sha256').hexdigest()
assert somme == '217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14', 'somme inattendue : supprimez le fichier et recommencez'
print('prêt :', final)"
