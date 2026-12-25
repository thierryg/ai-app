#!/usr/bin/env bash
# Construit les images de la plateforme et les dépose dans le cluster. Aucun registre : tout reste sur ce poste.
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd); RACINE=$(cd "$ICI/../../../.." && pwd); VERSIONS=${VERSIONS:-1.0.0 1.1.0}
images=(cursus.local/faux-modele:1)
docker build -q -t cursus.local/faux-modele:1 -f - "$RACINE/outils/faux-llm" >/dev/null <<'DOCKERFILE'
FROM python:3.14.11-slim-trixie
COPY faux_llm.py /faux_llm.py
USER 65534:65534
CMD ["python3", "-u", "/faux_llm.py", "--hote", "0.0.0.0", "--port", "11434"]
DOCKERFILE
for v in $VERSIONS; do docker build -q -t "cursus.local/fil-rouge-api:$v" "$RACINE/fil-rouge/api" >/dev/null; images+=("cursus.local/fil-rouge-api:$v"); done
# La version 1.2.0 démarre bien et échoue une fois sur cinq : elle sert à l'essai progressif.
docker build -q -t cursus.local/fil-rouge-api:1.2.0 "$ICI/../livraison/version-piegee" >/dev/null; images+=(cursus.local/fil-rouge-api:1.2.0)
docker save "${images[@]}" | gzip -1 | "$ICI/cluster.sh" ssh "sudo k3s ctr images import - >/dev/null"
printf 'déposée : %s\n' "${images[@]}"
