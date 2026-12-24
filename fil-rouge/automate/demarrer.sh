#!/bin/sh
# Les secrets viennent des variables d'environnement. n8n les range chiffrés ; le workflow, lui, n'en contient aucun.
set -eu
umask 077
if [ ! -f "$HOME/.n8n/prepare" ]; then                         # Au premier démarrage, n8n crée sa clé de chiffrement. Sans elle, il refuse les secrets.
  n8n start & premier=$!
  until wget -q -O /dev/null http://127.0.0.1:5678/healthz/readiness; do sleep 1; done
  kill "$premier"; wait "$premier" || true
  touch "$HOME/.n8n/prepare"
fi
cat > /tmp/acces.json <<FIN
[{"id": "entree0000000001", "name": "Supervision", "type": "httpHeaderAuth", "data": {"name": "X-Alerte-Cle", "value": "$CLE_ALERTE"}},
 {"id": "console000000001", "name": "Console", "type": "httpHeaderAuth", "data": {"name": "Authorization", "value": "Bearer $JETON_CONSOLE"}}]
FIN
unset CLE_ALERTE JETON_CONSOLE
n8n import:credentials --input=/tmp/acces.json
rm /tmp/acces.json
n8n import:workflow --input=/alerte.json
n8n publish:workflow --id=alerte0000000001
exec n8n start
