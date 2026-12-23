#!/bin/sh
# Montre la résolution de noms, l'isolement du réseau et ce qui survit à la suppression d'un conteneur.
set -eu
trap 'docker compose down --volumes >/dev/null 2>&1' EXIT
lire() { docker compose exec -T visiteur python3 -c "import urllib.request as u; print(u.urlopen('http://$1', timeout=3).read().decode().strip())" 2>&1 | tail -1; }
docker compose up -d >/dev/null 2>&1
docker compose exec -T serveur sh -c 'echo "dans le volume" > /donnees/note.txt; echo "dans le conteneur" > /tmp/note.txt'
sleep 1
echo "1. par le nom du service : $(lire serveur:8000/note.txt)"
echo "2. par localhost         : $(lire localhost:8000/note.txt)"
echo "3. vers Internet         : $(lire 1.1.1.1)"
docker compose up -d --force-recreate serveur >/dev/null 2>&1
echo "4. après recréation, volume    : $(docker compose exec -T serveur cat /donnees/note.txt 2>&1)"
echo "5. après recréation, conteneur : $(docker compose exec -T serveur cat /tmp/note.txt 2>&1)"
