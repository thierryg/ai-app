#!/bin/sh
# Compare le cache des deux Dockerfile après une modification du code. Travaille sur une copie.
set -eu
copie=$(mktemp -d)
trap 'rm -rf "$copie"; docker image rm -f minilab01:naif minilab01:soigne >/dev/null 2>&1' EXIT
cp app.py requirements.txt Dockerfile Dockerfile.naif "$copie"
cd "$copie"
construire() { docker build --progress=plain -f "$1" -t "$2" . 2>&1; }
construire Dockerfile.naif minilab01:naif >/dev/null
construire Dockerfile minilab01:soigne >/dev/null
echo "# modification" >> app.py
for couple in "Dockerfile.naif minilab01:naif" "Dockerfile minilab01:soigne"; do
  set -- $couple
  if construire "$1" "$2" | grep -A1 'RUN pip' | grep -q CACHED; then etat="reprise du cache"; else etat="refaite"; fi
  echo "$1 : installation $etat ; $(docker run --rm "$2")"
done
