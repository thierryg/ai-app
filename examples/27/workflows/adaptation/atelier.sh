#!/bin/sh
# L'atelier du chapitre 27, dans un conteneur, sans réseau vers l'extérieur.
#   ./atelier.sh demarrer | ouvrir | servir NOM | demander MODELE TEXTE | arreter
#   Les modèles adaptés sont copiés dehors par : ./atelier.sh sauver DOSSIER
set -eu
CH=$(cd "$(dirname "$0")/../.." && pwd)
NOM=cursus-adaptation
ICI=/atelier/workflows/adaptation
case "${1:-}" in
demarrer)
    docker run -d --name "$NOM" --user 1000:1000 --cap-drop ALL --security-opt no-new-privileges --network none -e OMP_NUM_THREADS="${COEURS:-4}" -e SORTIES=/atelier/sorties \
        --tmpfs /atelier:exec,mode=1777,size=3g cursus-ia/adaptation:1 sleep infinity >/dev/null
    tar -C "$CH" -cf - workflows/adaptation donnees exemples-cours solution/python3 | docker exec -i "$NOM" tar -C /atelier -xf -
    docker exec "$NOM" mkdir -p /atelier/sorties
    echo "ensuite : $0 ouvrir" ;;
ouvrir) docker exec -it -w "$ICI" "$NOM" bash ;;
servir) docker exec -d -w "$ICI" "$NOM" python3 servir.py "$2"; echo "le modèle se charge, une dizaine de secondes" ;;
demander)
    docker exec -i -w "$ICI" "$NOM" python3 - "$2" "$3" <<'P'
import json, sys, urllib.request
sys.path.insert(0, ".")
from commun import COURTE
m = [{"role": "user", "content": sys.argv[2]}]
if sys.argv[1] == "triage":
    m.insert(0, {"role": "system", "content": COURTE})
r = urllib.request.Request("http://127.0.0.1:8163/v1/chat/completions", json.dumps({"model": sys.argv[1], "messages": m}).encode())
print(json.load(urllib.request.urlopen(r))["choices"][0]["message"]["content"])
P
    ;;
sauver) mkdir -p "$2" && docker exec "$NOM" tar -C /atelier/sorties -cf - . | tar -C "$2" -xf - && echo "copié dans $2" ;;
arreter) docker rm -f "$NOM" >/dev/null && echo "arrêté : ce qui n'a pas été sauvé est perdu" ;;
*) sed -n '2,4p' "$0"; exit 2 ;;
esac
