#!/bin/sh
# Tire des clés au hasard dans .env, que Git ignore. Un fichier existant est gardé.
cd "$(dirname "$0")" || exit 1
[ -f .env ] && { echo ".env existe déjà"; exit 0; }
umask 077
for nom in GARDE_CLE_APPLICATION GARDE_CLE_HUMAIN OUTILS_JETON; do
  echo "$nom=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"
done > .env
echo ".env créé"
