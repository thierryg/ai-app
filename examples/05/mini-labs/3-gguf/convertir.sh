#!/usr/bin/env bash
# Convertit SmolLM2-135M, déjà présent dans l'image « ia », puis le quantifie. Aucun téléchargement.
set -euo pipefail
cd "$(dirname "$0")"
IMAGE=$(sed -n 's/^IMAGE=//p' ../../workflows/moteur/moteur.sh)
docker volume create cursus-gguf > /dev/null
docker run --rm --network=none cursus-ia/ia:1 tar -C /opt/modeles -cf - smollm2-135m \
  | docker run --rm -i --network=none --cap-drop=ALL -v cursus-gguf:/modeles --entrypoint sh "$IMAGE" -c '
      tar -C /tmp -xof - && python3 /app/convert_hf_to_gguf.py /tmp/smollm2-135m --outtype f16 --outfile /modeles/smollm-f16.gguf > /tmp/journal 2>&1 \
        || { tail -5 /tmp/journal; exit 1; }
      for t in Q8_0 Q4_K_M Q2_K; do /app/llama-quantize /modeles/smollm-f16.gguf /modeles/smollm-$t.gguf $t 4 > /tmp/journal 2>&1 \
        || { tail -5 /tmp/journal; exit 1; }; grep -o "WARNING.*" /tmp/journal; done
      ls -l /modeles/smollm-* | awk "{print \$5, \$9}"'
for t in f16 Q4_K_M; do
  echo "== $t"
  docker run --rm --network=none -v cursus-gguf:/modeles:ro --entrypoint cat "$IMAGE" /modeles/smollm-$t.gguf | python3 lire_gguf.py
done
