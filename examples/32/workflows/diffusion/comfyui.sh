#!/usr/bin/env bash
# ComfyUI sur le processeur, avec Stable Diffusion 1.5 (2,1 Go, licence CreativeML OpenRAIL-M : lisez ses usages interdits).
#   ./comfyui.sh preparer     construit l'image et télécharge le modèle, une fois
#   ./comfyui.sh servir       ouvre http://127.0.0.1:8188
#   ./comfyui.sh arreter
#   ./comfyui.sh detruire     supprime aussi le modèle
set -euo pipefail
IMAGE=cursus-ia/comfyui:1 NOM=cursus-comfyui VOLUME=cursus-comfyui-modeles PORT=${PORT_COMFYUI:-8188}
REVISION=9cfd069101959ca3828bf9c04a4419870832b74f EMPREINTE=e9476a13728cd75d8279f6ec8bad753a66a1957ca375a1464dc63b37db6e3916
FICHIER=v1-5-pruned-emaonly-fp16.safetensors
ICI=$(cd "$(dirname "$0")" && pwd)
SUR=(--cap-drop=ALL --security-opt=no-new-privileges)

case "${1:-aide}" in
  preparer)
    docker build -t "$IMAGE" "$ICI/../../../../docker/comfyui"
    docker volume create "$VOLUME" > /dev/null
    docker run --rm "${SUR[@]}" --user 0 -v "$VOLUME:/modeles" "$IMAGE" python3 -c "
import hashlib, pathlib, urllib.request
fin = pathlib.Path('/modeles/checkpoints/$FICHIER'); fin.parent.mkdir(exist_ok=True)
if not fin.exists():
    provisoire, h = fin.with_suffix('.tmp'), hashlib.sha256()
    with urllib.request.urlopen('https://huggingface.co/Comfy-Org/stable-diffusion-1.5/resolve/$REVISION/$FICHIER') as r, provisoire.open('wb') as f:
        while bloc := r.read(1 << 20):
            h.update(bloc); f.write(bloc)
    assert h.hexdigest() == '$EMPREINTE', 'empreinte inattendue'
    provisoire.rename(fin)
print('prêt :', fin.name, fin.stat().st_size // 10**6, 'Mo')" ;;
  servir)
    docker rm -f "$NOM" > /dev/null 2>&1 || true
    docker run -d --name "$NOM" "${SUR[@]}" --cpus "${CPUS:-6}" -p "127.0.0.1:$PORT:8188" -v "$VOLUME:/modeles:ro" "$IMAGE" > /dev/null
    for _ in $(seq 120); do
      curl -sf "http://127.0.0.1:$PORT/system_stats" > /dev/null && { echo "prêt : http://127.0.0.1:$PORT"; exit 0; }
      sleep 1
    done
    docker logs --tail 20 "$NOM" >&2; exit 1 ;;
  arreter) docker rm -f "$NOM" > /dev/null 2>&1 || true; echo "arrêté" ;;
  detruire) "$0" arreter; docker volume rm "$VOLUME" ;;
  *) sed -n '2,6p' "$0" ;;
esac
