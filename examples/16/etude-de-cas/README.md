# Rejouer les deux failles de `server-filesystem`

Ces versions sont **vulnérables**. Elles ne servent qu'ici, dans un conteneur sans réseau, sans droits, sur des fichiers fabriqués par le script. Ne les installez pas sur votre poste.

Depuis la racine du dépôt :

```bash
mkdir -p /tmp/failles
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v /tmp/failles:/npm node:lts-trixie-slim sh -c '
  for v in 2025.1.14 2025.3.28 2025.7.1; do
    mkdir -p /npm/$v && cd /npm/$v && npm init -y >/dev/null
    npm install --ignore-scripts --no-audit --no-fund @modelcontextprotocol/server-filesystem@$v
  done'
docker run --rm -i --network none --cap-drop ALL --user 65534:65534 -v /tmp/failles:/npm:ro cursus-ia/langages:1 \
  python3 - /npm/2025.1.14 /npm/2025.3.28 /npm/2025.7.1 < examples/16/etude-de-cas/rejouer.py
```

`--ignore-scripts` interdit aux paquets d'exécuter du code pendant l'installation.
