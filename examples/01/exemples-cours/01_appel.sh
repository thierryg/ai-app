#!/bin/sh
# Premier appel : une requête HTTP, rien de plus.
set -eu
curl --silent --show-error --fail-with-body --max-time 30 \
  --header 'Content-Type: application/json' \
  --data '{"model": "faux-llm-1", "messages": [{"role": "user", "content": "Bonjour"}]}' \
  "$LLM_BASE_URL/chat/completions"
