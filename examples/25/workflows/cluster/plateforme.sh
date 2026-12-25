#!/usr/bin/env bash
# D'un cluster vide à la plateforme qui répond, chaque étape chronométrée. [SAUVEGARDE=fichier] ./plateforme.sh
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd); LIVRAISON=$ICI/../../../../fil-rouge/deploiement; ARGO=v3.6.7; debut=$SECONDS
etape() { local t=$SECONDS; "${@:2}" >/dev/null; printf '%4d s  %s\n' $((SECONDS - t)) "$1"; }
argo() {
  kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -n argocd --server-side --force-conflicts -f "https://raw.githubusercontent.com/argoproj/argo-cd/$ARGO/manifests/install.yaml"
  kubectl -n argocd wait --for=condition=available deployment --all --timeout=400s
}
prete() { for _ in $(seq 150); do curl -sf "http://127.0.0.1:${PORT_WEB:-8152}/pret" && return; sleep 1; done; return 1; }
etape "cluster" "$ICI/cluster.sh" creer
export KUBECONFIG=${DOSSIER:-$HOME/.cache/cursus-k3s}/kubeconfig
etape "images" "$ICI/images.sh"
etape "Argo CD" argo
etape "dépôt Git" "$ICI/depot.sh" creer
etape "espace et secret" "$LIVRAISON/preparer.sh"
etape "application" kubectl apply -f "$LIVRAISON/application.yaml"
etape "la plateforme répond" prete
[ -z "${SAUVEGARDE:-}" ] || etape "restauration" "$LIVRAISON/restaurer.sh" "$SAUVEGARDE"
printf '%4d s  au total\n' $((SECONDS - debut))
