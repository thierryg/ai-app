#!/usr/bin/env bash
# Usine logicielle locale. Usage : ./usine.sh demarrer | pousser MESSAGE SOURCE… | etat | arreter | detruire
set -euo pipefail
DEPART=$PWD
cd "$(dirname "$0")"
RACINE=$(cd ../../../.. && pwd)
FORGE=http://127.0.0.1:${PORT_FORGE:-3003}
SECRETS=${USINE_SECRETS:-${XDG_STATE_HOME:-$HOME/.local/state}/cursus-usine}  # Hors du dépôt, lisible par vous seul.
COMPTE=atelier
DEPOT=assistant

forge() { docker compose exec -T forge "$@"; }
moteur() { docker compose exec -T moteur docker -H tcp://127.0.0.1:2375 "$@"; }
api() { curl -fsS -H "Authorization: token $(cat "$SECRETS/jeton")" -H 'Content-Type: application/json' "$@"; }

secret() {  # secret NOM FICHIER : le contenu passe par l'entrée standard, jamais en argument.
  python3 -c 'import json,sys; print(json.dumps({"data": sys.stdin.read()}))' < "$2" |
    api -o /dev/null -X PUT --data-binary @- "$FORGE/api/v1/repos/$COMPTE/$DEPOT/actions/secrets/$1"
}

secrets_du_pipeline() {
  openssl rand -hex 16 | tr -d '\n' > "$SECRETS/base"
  openssl rand -hex 16 | tr -d '\n' > "$SECRETS/cosign-mot-de-passe"
  forge forgejo admin user generate-access-token --username "$COMPTE" --token-name registre \
    --scopes write:package --raw | tr -d '\r\n' > "$SECRETS/registre"
  COSIGN_PASSWORD=$(cat "$SECRETS/cosign-mot-de-passe") docker run --rm --network none --user "$(id -u):$(id -g)" \
    -e COSIGN_PASSWORD -v "$SECRETS:/cles" -w /cles ghcr.io/sigstore/cosign/cosign:v3.1.7 generate-key-pair 2> /dev/null
  secret REGISTRE_JETON "$SECRETS/registre"
  secret BASE_MOT_DE_PASSE "$SECRETS/base"
  secret COSIGN_CLE "$SECRETS/cosign.key"
  secret COSIGN_MOT_DE_PASSE "$SECRETS/cosign-mot-de-passe"
  # La clé publique n'est pas un secret : c'est une variable, lisible dans l'interface.
  python3 -c 'import json,sys; print(json.dumps({"value": sys.stdin.read()}))' < "$SECRETS/cosign.pub" |
    api -o /dev/null -X POST --data-binary @- "$FORGE/api/v1/repos/$COMPTE/$DEPOT/actions/variables/COSIGN_PUBLIQUE"
}

demarrer() {
  umask 077; mkdir -p "$SECRETS"
  docker compose up -d --wait forge moteur
  if [ ! -s "$SECRETS/jeton" ]; then
    openssl rand -hex 16 | tr -d '\n' > "$SECRETS/mot-de-passe"
    openssl rand -hex 20 | tr -d '\n' > "$SECRETS/executeur"
    forge forgejo admin user create --admin --username "$COMPTE" --email atelier@example.org \
      --password "$(cat "$SECRETS/mot-de-passe")" --must-change-password=false > /dev/null
    forge forgejo admin user generate-access-token --username "$COMPTE" --token-name usine \
      --scopes write:repository,write:user,write:package --raw | tr -d '\r\n' > "$SECRETS/jeton"
    api -o /dev/null -d "{\"name\": \"$DEPOT\", \"default_branch\": \"main\"}" "$FORGE/api/v1/user/repos"
    secrets_du_pipeline
  fi
  local secret identifiant
  secret=$(cat "$SECRETS/executeur")
  identifiant=$(forge forgejo forgejo-cli actions register --name executeur --secret "$secret" | tr -d '\r\n')
  docker compose --profile executeur rm -sf executeur > /dev/null 2>&1  # Son adresse est fixe : il libère la place.
  docker compose run --rm -T --no-deps --user root --entrypoint sh executeur -c 'cat > /data/config.yaml && chown -R 1000:1000 /data && chmod 600 /data/config.yaml' <<FIN
runner:
  capacity: 2
  timeout: 20m
  envs: {DOCKER_HOST: "tcp://10.214.3.3:2375"}
  labels: ["atelier:docker://cursus-ia/ci:1"]
cache: {enabled: false}
container: {force_pull: false, valid_volumes: []}
server:
  connections:
    forge: {url: "http://10.214.3.2:3000/", uuid: "$identifiant", token: "$secret"}
FIN
  moteur build -q -t cursus-ia/ci:1 - < "$RACINE/docker/ci/Dockerfile" > /dev/null
  docker compose --profile executeur up -d executeur
  echo "Forge : $FORGE  (compte $COMPTE, mot de passe dans $SECRETS/mot-de-passe)"
}

pousser() {  # pousser MESSAGE SOURCE… : publie une copie. Le dépôt du cursus n'est jamais modifié.
  local message=$1 copie source; shift
  copie=$(mktemp -d); trap 'rm -rf "$copie"' RETURN
  local distant="http://10.214.3.2:3000/$COMPTE/$DEPOT.git"
  git -C "$copie" init -q -b main
  git -C "$copie" config "url.$FORGE/.insteadOf" http://10.214.3.2:3000/
  git -C "$copie" config credential.helper "!f() { echo username=$COMPTE; echo password=\$(cat '$SECRETS/jeton'); }; f"
  git -C "$copie" fetch -q "$distant" main 2>/dev/null && git -C "$copie" reset -q --soft FETCH_HEAD || true
  git -C "$copie" rm -rq --cached . 2>/dev/null || true
  for source in "$@"; do
    source=$(cd "$DEPART" && realpath -e "$source")
    if [[ $source == *.patch ]]; then git -C "$copie" apply "$source"  # Un changement à éprouver.
    elif [ -d "$source" ]; then cp -r "$source/." "$copie/"; else cp "$source" "$copie/"; fi
  done
  find "$copie" -name __pycache__ -prune -exec rm -rf {} +
  git -C "$copie" add -A
  git -C "$copie" -c user.name=atelier -c user.email=atelier@example.org commit -q --allow-empty -m "$message"
  git -C "$copie" push -q "$distant" HEAD:main
  git -C "$copie" rev-parse HEAD
}

etat() {
  api "$FORGE/api/v1/repos/$COMPTE/$DEPOT/actions/tasks" | python3 -c '
import json, sys
for t in reversed((json.load(sys.stdin)["workflow_runs"] or [])[:int(sys.argv[1])]):
    print("{:>4}  {:<12}{:<10}{:<28}{}".format(t["run_number"], t["name"], t["status"], t["display_title"][:26], t["head_sha"][:8]))' "${1:-12}"
}

execution() {  # « numéro état » de l'exécution d'un commit, ou « - absent ».
  api "$FORGE/api/v1/repos/$COMPTE/$DEPOT/actions/runs?limit=50" | python3 -c '
import json, sys
runs = [r for r in json.load(sys.stdin)["workflow_runs"] or [] if r["commit_sha"] == sys.argv[1]]
print(*((runs[0]["index_in_repo"], runs[0]["status"]) if runs else ("-", "absent")))' "$1"
}

attendre() {  # attendre COMMIT : code 0 si le pipeline de ce commit a réussi.
  local numero etat
  for _ in $(seq 1 150); do
    read -r numero etat < <(execution "$1")
    case $etat in
      success) echo "exécution $numero : réussie"; return 0 ;;
      failure|cancelled) echo "exécution $numero : $etat"; return 1 ;;
    esac
    sleep 2
  done
  echo "exécution $numero : toujours en cours" >&2; return 2
}

journal() {  # journal EXECUTION TÂCHE : la tâche est un rang, 0 pour la première.
  curl -fsS -H "Authorization: token $(cat "$SECRETS/jeton")" "$FORGE/$COMPTE/$DEPOT/actions/runs/$1/jobs/$2/attempt/1/logs" |
    sed -E 's/^[0-9-]+T([0-9:]+)\.[0-9]+Z /\1 /; s/\x1b\[[0-9;]*m//g'
}

case ${1:-} in
  demarrer) demarrer ;;
  pousser)  pousser "${@:2}" ;;
  secret)   secret "$2" "$3" ;;
  attendre) attendre "$2" ;;
  journal)  journal "$2" "$3" ;;
  etat)     etat "${2:-12}" ;;
  moteur)   moteur "${@:2}" ;;
  arreter)  docker compose --profile executeur stop ;;
  detruire) docker compose --profile executeur down -v; rm -rf "$SECRETS" ;;
  *) echo "usage : $0 demarrer | pousser MESSAGE SOURCE… | secret NOM FICHIER | etat [n] | attendre COMMIT | journal EXECUTION TÂCHE | moteur … | arreter | detruire" >&2; exit 2 ;;
esac
