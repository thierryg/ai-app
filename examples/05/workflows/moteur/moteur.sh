#!/usr/bin/env bash
# llama.cpp dans un conteneur : préparer les modèles, les servir, les mesurer.
#   ./moteur.sh preparer                      télécharge (4,5 Go), convertit et quantifie
#   ./moteur.sh servir q4_k_m -c 8192 -np 4   démarre le serveur sur le port 11700
#   ./moteur.sh outil llama-bench -m /modeles/qwen-q4_k_m.gguf
#   ./moteur.sh etat | journal | arreter
#   ./moteur.sh detruire                      supprime aussi les modèles
set -euo pipefail

IMAGE=ghcr.io/ggml-org/llama.cpp@sha256:83d2ebf386193e988489e18bd530ddb5fe5c4cec9910567c0210b870913e455d
VOLUME=cursus-gguf NOM=cursus-llamacpp RESEAU=cursus-inference
PORT=${PORT_LLAMACPP:-11700} SOUS_RESEAU=${RESEAU_LLAMACPP:-10.214.4.0/28}
DEPOT=Qwen/Qwen3.5-2B REVISION=15852e8c16360a2fea060d615a32b45270f8a8fc
SUR=(--cap-drop=ALL --security-opt=no-new-privileges)
[[ "${GPU:-oui}" == oui ]] && CARTE=(--gpus all) || CARTE=()       # GPU=non : tout sur le processeur.

outil() { docker run --rm "${SUR[@]}" "${CARTE[@]}" --network=none -v "$VOLUME:/modeles" --entrypoint "/app/$1" "$IMAGE" "${@:2}"; }
interne() { docker run --rm "${SUR[@]}" --network=none -v "$VOLUME:/modeles" --entrypoint sh "$IMAGE" -c "$1"; }
present() { docker run --rm --network=none -v "$VOLUME:/modeles" --entrypoint test "$IMAGE" -s "/modeles/$1"; }

case "${1:-aide}" in
  preparer)
    docker volume create "$VOLUME" > /dev/null
    present source/model.safetensors-00001-of-00001.safetensors || docker run --rm "${SUR[@]}" -v "$VOLUME:/modeles" -e HF_HOME=/tmp/hf \
      --entrypoint python3 "$IMAGE" -c "from huggingface_hub import snapshot_download as s
s('$DEPOT', revision='$REVISION', local_dir='/modeles/source')"
    # Chaque fichier est écrit sous un nom provisoire : une interruption ne laisse jamais un modèle incomplet.
    present qwen-bf16.gguf || interne "python3 /app/convert_hf_to_gguf.py /modeles/source --outtype bf16 --outfile /modeles/tmp-bf16.gguf \
      && mv /modeles/tmp-bf16.gguf /modeles/qwen-bf16.gguf"
    for type in Q8_0 Q4_K_M Q2_K; do
      court=$(tr '[:upper:]' '[:lower:]' <<< "$type")
      present "qwen-$court.gguf" || interne "/app/llama-quantize /modeles/qwen-bf16.gguf /modeles/tmp-$court.gguf $type 5 \
        && mv /modeles/tmp-$court.gguf /modeles/qwen-$court.gguf" &
    done
    wait
    docker run --rm --network=none -v "$VOLUME:/modeles" --entrypoint ls "$IMAGE" -l /modeles ;;
  servir)
    modele=${2:?"Modèle : bf16, q8_0, q4_k_m ou q2_k"}; shift 2
    docker network inspect "$RESEAU" > /dev/null 2>&1 || docker network create --subnet "$SOUS_RESEAU" "$RESEAU" > /dev/null
    docker rm -f "$NOM" > /dev/null 2>&1 || true
    docker run -d --name "$NOM" "${SUR[@]}" "${CARTE[@]}" --network "$RESEAU" -p "127.0.0.1:$PORT:8080" -v "$VOLUME:/modeles:ro" \
      --entrypoint /app/llama-server "$IMAGE" -m "/modeles/qwen-$modele.gguf" --alias "$modele" --host 0.0.0.0 --port 8080 --metrics "$@" > /dev/null
    for _ in $(seq 120); do
      curl -sf "http://127.0.0.1:$PORT/health" > /dev/null && { echo "prêt : http://127.0.0.1:$PORT/v1"; exit 0; }
      [[ "$(docker inspect -f '{{.State.Running}}' "$NOM")" == true ]] || break
      sleep 1
    done
    docker logs "$NOM" 2>&1 | grep -iE "error:|failed|unable" | tail -5 >&2
    echo "Le serveur n'a pas démarré." >&2; exit 1 ;;
  outil) shift; outil "$@" ;;
  etat) docker ps --filter "name=$NOM" --format '{{.Names}}  {{.Status}}'; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null || true ;;
  journal) docker logs "$NOM" 2>&1 ;;
  arreter) docker rm -f "$NOM" > /dev/null 2>&1 || true; docker network rm "$RESEAU" > /dev/null 2>&1 || true; echo "arrêté" ;;
  detruire) "$0" arreter; docker volume rm "$VOLUME" ;;
  *) sed -n '2,8p' "$0" ;;
esac
