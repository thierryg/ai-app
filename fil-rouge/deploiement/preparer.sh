#!/usr/bin/env bash
# Ce qui ne vit pas dans Git : l'espace, ses garde-fous et le secret. À lancer une fois par cluster. Rejouable.
set -euo pipefail
ESPACE=${ESPACE:-plateforme}
kubectl create namespace "$ESPACE" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
# Le cluster refuse lui-même tout pod sans précautions : administrateur, privilégié, réseau de l'hôte…
kubectl label --overwrite namespace "$ESPACE" pod-security.kubernetes.io/enforce=restricted >/dev/null
if ! kubectl -n "$ESPACE" get secret base >/dev/null 2>&1; then
  MOTDEPASSE=${MOTDEPASSE:-$(openssl rand -hex 24)}
  # Par l'entrée standard : un argument de commande se lit dans la liste des processus.
  kubectl -n "$ESPACE" create -f - >/dev/null <<SECRET
{"apiVersion": "v1", "kind": "Secret", "metadata": {"name": "base"},
 "stringData": {"motdepasse": "$MOTDEPASSE", "adresse": "postgresql://plateforme:$MOTDEPASSE@base/plateforme"}}
SECRET
  echo "secret créé"
fi
if ! kubectl -n "$ESPACE" get secret gateway >/dev/null 2>&1; then
  CLE=${CLE:-$(openssl rand -hex 24)}
  kubectl -n "$ESPACE" create -f - >/dev/null <<SECRET
{"apiVersion": "v1", "kind": "Secret", "metadata": {"name": "gateway"}, "stringData": {"cle": "$CLE"}}
SECRET
  echo "gateway.cleSha256: $(printf %s "$CLE" | sha256sum | cut -d' ' -f1)"   # À reporter dans values.yaml. Une empreinte n'ouvre rien.
fi
echo "espace « $ESPACE » prêt"
