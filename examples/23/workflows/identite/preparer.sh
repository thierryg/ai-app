#!/bin/sh
# Tire des clés au hasard dans .env, que Git ignore. Un fichier existant est gardé.
cd "$(dirname "$0")" || exit 1
[ -f .env ] && { echo ".env existe déjà"; exit 0; }
umask 077
for nom in ADMIN_MDP NADIA_MDP CONSOLE_SECRET; do
  echo "$nom=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"
done > .env
echo ".env créé"
