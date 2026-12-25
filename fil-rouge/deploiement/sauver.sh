#!/usr/bin/env bash
# Une sauvegarde de la base, HORS du cluster. sauver.sh DOSSIER [NOMBRE_A_GARDER]
set -euo pipefail; umask 077
DOSSIER=${1:?dossier}; GARDER=${2:-14}; ESPACE=${ESPACE:-plateforme}
mkdir -p "$DOSSIER"; nom=$DOSSIER/base-$(date -u +%Y%m%dT%H%M%SZ).dump
trap 'rm -f "$nom.partiel"' EXIT
kubectl -n "$ESPACE" exec base-0 -- pg_dump -U plateforme -d plateforme -Fc > "$nom.partiel"
# Un fichier tronqué ressemble à une sauvegarde. On relit donc sa table des matières avant de lui donner son nom.
kubectl -n "$ESPACE" exec -i base-0 -- pg_restore --list < "$nom.partiel" | grep -q "TABLE DATA public echange" || { echo "sauvegarde incomplète, refusée" >&2; exit 1; }
mv "$nom.partiel" "$nom"; echo "$nom"
ls -1 "$DOSSIER"/base-*.dump | sort -r | tail -n +"$((GARDER + 1))" | xargs -r rm --
