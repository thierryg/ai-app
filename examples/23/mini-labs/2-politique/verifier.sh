#!/bin/sh
# ./verifier.sh corrige          joue les tests d'OPA, sans rien installer
cd "$(dirname "$0")" || exit 1
nom=opa-$$
docker create --name "$nom" --network none --user 10001:10001 --cap-drop ALL openpolicyagent/opa:1.23.3-static test -v /p/data.json /p/tests /p/politique.rego > /dev/null || exit 1
dossier=$(mktemp -d)
mkdir "$dossier/p" && cp -r data.json tests "$1/politique.rego" "$dossier/p/" && chmod -R a+rX "$dossier"
docker cp -q "$dossier/p" "$nom:/p" && docker start -a "$nom"
code=$?
docker rm -f "$nom" > /dev/null
rm -r "$dossier"
exit $code
