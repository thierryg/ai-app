#!/bin/sh
# Lance une commande dans l'image de recherche, avec les modèles du volume et sans réseau.
# Usage : lancer.sh RÉSULTAT commande…     RÉSULTAT : dossier à rapatrier, relatif à examples, ou « - »
set -e
cd "$(dirname "$0")/../.."
resultat=$1
shift
retour=/dev/null
[ "$resultat" = - ] || retour=.
tar --owner=0 --group=0 -cf - --exclude=__pycache__ --exclude=.env 10 11 | docker run --rm -i --network none --cap-drop ALL -e OMP_NUM_THREADS="${FILS:-8}" \
  -v cursus-modeles:/modeles:ro --tmpfs /work:exec,mode=1777 cursus-ia/recherche:1 \
  sh -c 'r=$1; shift; tar --no-same-owner -xf - ; "$@" >&2 || exit 1; [ "$r" = - ] || tar -cf - "$r"' sh "$resultat" "$@" \
  | if [ "$retour" = . ]; then tar -xf -; else cat; fi
