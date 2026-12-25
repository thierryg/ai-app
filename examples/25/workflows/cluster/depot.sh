#!/usr/bin/env bash
# Un dépôt Git local, en lecture seule pour le cluster. Pour l'exercice : git:// n'a ni chiffrement ni mot de passe.
#   ./depot.sh creer | pousser "message" | arreter          Le dépôt est dans $DEPOT ; modifiez-y les fichiers.
set -euo pipefail
RACINE=$(cd "$(dirname "$0")/../../../.." && pwd); DEPOT=${DEPOT:-$HOME/.cache/cursus-gitops/plateforme}; PORT_GIT=${PORT_GIT:-8153}
PID=$(dirname "$DEPOT")/git.pid
g() { git -C "$DEPOT" -c user.name=atelier -c user.email=atelier@exemple.invalid "$@"; }
vivant() { [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null && grep -qa git "/proc/$(cat "$PID")/cmdline"; }
case "${1:-}" in
  creer)
    if [ ! -d "$DEPOT/.git" ]; then mkdir -p "$DEPOT"; git init -q -b main "$DEPOT"; cp -r "$RACINE/fil-rouge/deploiement/plateforme" "$DEPOT/"; g add -A; g commit -qm "La plateforme"; fi
    vivant || git daemon --listen=127.0.0.1 --port="$PORT_GIT" --base-path="$(dirname "$DEPOT")" --export-all --detach --pid-file="$PID"
    echo "dépôt : $DEPOT";;
  pousser) g add -A; g commit -qm "${2:?message}"; g log --oneline | head -1
    kubectl -n argocd annotate application plateforme argocd.argoproj.io/refresh=normal --overwrite >/dev/null;;   # Sinon, Argo CD regarde toutes les deux à trois minutes.
  arreter) vivant && kill "$(cat "$PID")" && echo arrêté;;
  *) sed -n '3p' "$0"; exit 1;;
esac
