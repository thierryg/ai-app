#!/bin/sh
# Appelle le modèle avec curl et observe le code HTTP, le texte et l'arrêt.
set -eu
: "${LLM_BASE_URL:?définissez LLM_BASE_URL, par exemple http://127.0.0.1:8099/v1}"
MODELE=${LLM_MODEL:-faux-llm-1}
appeler() { curl -sS --max-time 60 -w '\n%{http_code}' -H 'Content-Type: application/json' -d "$1" "$LLM_BASE_URL/chat/completions"; }
echo "--- requête correcte"
appeler "{\"model\": \"$MODELE\", \"messages\": [{\"role\": \"user\", \"content\": \"Bonjour\"}]}"
echo; echo "--- JSON invalide"
appeler '{"model": '
echo; echo "--- champ messages absent"
appeler "{\"model\": \"$MODELE\"}"
echo
