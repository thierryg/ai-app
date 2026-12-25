#!/usr/bin/env bash
# Rejoue l'incident sur le cluster de l'atelier. La carte graphique est déclarée, elle n'existe pas : seul l'ordonnanceur est réel.
#   ./jouer.sh [modele.yaml]      puis   ./jouer.sh ranger
set -euo pipefail
cd "$(dirname "$0")"; K="kubectl -n incident"
if [ "${1:-}" = ranger ]; then kubectl delete namespace incident --wait=false; exit; fi
noeud=$(kubectl get nodes -o jsonpath='{.items[0].metadata.name}')
kubectl patch node "$noeud" --subresource=status --type=json -p '[{"op": "add", "path": "/status/capacity/nvidia.com~1gpu", "value": "1"}]' >/dev/null
kubectl create namespace incident --dry-run=client -o yaml | kubectl apply -f - >/dev/null
$K delete deployment modele-gpu --ignore-not-found --wait >/dev/null
$K apply -f "${1:-modele.yaml}" >/dev/null; $K rollout status deployment modele-gpu --timeout=60s
echo; echo "== On change de modèle : qwen-v2"; debut=$SECONDS
$K set env deployment/modele-gpu MODELE=qwen-v2 >/dev/null
$K rollout status deployment modele-gpu --timeout=90s && echo "fait en $((SECONDS - debut)) s" || true
