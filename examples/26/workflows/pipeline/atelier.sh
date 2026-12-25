#!/bin/sh
# L'espace de travail du chapitre 26, dans un conteneur.
#   ./atelier.sh demarrer | ouvrir | interface | arreter
set -eu
CH=$(cd "$(dirname "$0")/../.." && pwd)
NOM=cursus-mlops
ICI=/atelier/saturation       # Un sous-dossier à nous : Git refuse un dossier qui appartient à root.
case "${1:-}" in
demarrer)
    docker run -d --name "$NOM" --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:8160:5000 --tmpfs /atelier:exec,mode=1777,size=2g cursus-ia/mlops:1 sleep infinity >/dev/null
    tar -C "$CH" -cf - workflows/pipeline donnees solution/python3 | docker exec -i "$NOM" sh -c 'mkdir -p /tmp/ch && tar -C /tmp/ch -xf -'
    docker exec "$NOM" mkdir "$ICI"
    docker exec -w "$ICI" "$NOM" /tmp/ch/workflows/pipeline/preparer-espace.sh
    echo "ensuite : $0 ouvrir" ;;
ouvrir) docker exec -it -w "$ICI" "$NOM" bash ;;
interface)
    docker exec -d -w "$ICI" "$NOM" mlflow server --backend-store-uri sqlite:///mlflow.db --host 0.0.0.0 --port 5000 --workers 1
    echo "http://127.0.0.1:8160 dans quelques secondes" ;;
arreter) docker rm -f "$NOM" >/dev/null && echo "arrêté : ce qui n'a pas été copié dehors est perdu" ;;
*) sed -n '2,3p' "$0"; exit 2 ;;
esac
