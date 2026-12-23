#!/usr/bin/env bash
# La mémoire GPU déborde quand le contexte grandit. Chaque ligne est un essai réel.
JOURNAL=$(mktemp); trap 'rm -f "$JOURNAL"' EXIT
cd "$(dirname "$0")/../workflows/moteur"
essai() {
  local nom=$1; shift
  if ./moteur.sh servir q4_k_m "$@" > "$JOURNAL" 2>&1; then
    printf '%-46s démarre, %s\n' "$nom" "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
  else
    printf '%-46s REFUS : %s\n' "$nom" "$(grep -oE 'failed to allocate.*|out of memory' "$JOURNAL" | head -1)"
  fi
}
essai "4 096 jetons, 1 place"                -c 4096   -np 1 -ngl all -fit off
essai "262 144 jetons, 1 place (l'incident)" -c 262144 -np 1 -ngl all -fit off
essai "même contexte, cache en 8 bits"       -c 262144 -np 1 -ngl all -fit off -ctk q8_0 -ctv q8_0
essai "même contexte, une partie en RAM"      -c 262144 -np 1
essai "131 072 jetons, cache en 8 bits"       -c 131072 -np 1 -ngl all -fit off -ctk q8_0 -ctv q8_0
essai "32 768 jetons, 4 places de 8 192"     -c 32768  -np 4 -ngl all -fit off
./moteur.sh arreter
