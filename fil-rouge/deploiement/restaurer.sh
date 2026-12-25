#!/usr/bin/env bash
# Remet une sauvegarde dans la base du cluster. restaurer.sh FICHIER
set -euo pipefail
FICHIER=${1:?sauvegarde}; ESPACE=${ESPACE:-plateforme}
kubectl -n "$ESPACE" wait --for=condition=ready pod/base-0 --timeout=300s >/dev/null
# Tout ou rien : une restauration à moitié faite est pire qu'une base vide, car elle a l'air bonne.
kubectl -n "$ESPACE" exec -i base-0 -- pg_restore -U plateforme -d plateforme --clean --if-exists --no-owner --single-transaction < "$FICHIER"
# L'API oublie les échanges trop vieux à son démarrage (incrément 24) : la sauvegarde vient peut-être d'en ramener.
kubectl -n "$ESPACE" rollout restart deployment api >/dev/null
kubectl -n "$ESPACE" rollout status deployment api --timeout=300s
kubectl -n "$ESPACE" exec base-0 -- psql -U plateforme -d plateforme -Atc "SELECT count(*) || ' échanges, le plus récent : ' || coalesce(max(cree_le)::text, 'aucun') FROM echange"
