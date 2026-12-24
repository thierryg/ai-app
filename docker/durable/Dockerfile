# Exécution durable, chapitre 20 : le serveur Temporal de développement et ses bibliothèques Python, Go, Node et Rust.
# Bâtie sur l'image des langages : seules les nouvelles couches prennent de la place.
FROM cursus-ia/langages:1
COPY empreintes.sha256 /tmp/
RUN set -e; cd /tmp; \
    curl -sSfLO https://github.com/temporalio/cli/releases/download/v1.11.0/temporal_cli_1.11.0_linux_amd64.tar.gz; \
    curl -sSfLO https://github.com/temporalio/sdk-java/releases/download/v1.42.0/temporal-test-server_1.42.0_linux_amd64.tar.gz; \
    sha256sum -c empreintes.sha256; \
    tar -xzf temporal_cli_1.11.0_linux_amd64.tar.gz -C /usr/local/bin temporal; \
    tar -xzf temporal-test-server_1.42.0_linux_amd64.tar.gz --strip-components=1 -C /usr/local/bin; \
    rm -f /tmp/*.tar.gz /tmp/empreintes.sha256
RUN set -e; for p in "temporal temporalio==1.38.0" "dbos dbos==3.9.0"; do set -- $p; \
      python3 -m venv /venv/$1; /venv/$1/bin/pip install --no-cache-dir --disable-pip-version-check -q $2; done
COPY package.json /opt/temporal/
RUN cd /opt/temporal && npm install --omit=dev --no-audit --no-fund --cache /tmp/npm && rm -rf /tmp/npm
COPY go.mod amorce.go /opt/temporal-go/
ENV GOMODCACHE=/opt/gomod GOCACHE=/opt/gocache GOFLAGS=-mod=mod
RUN cd /opt/temporal-go && go mod tidy && go build -o /dev/null . && chmod -R a+rwX /opt/gomod /opt/gocache
ENV CURSUS_CONTENEUR=durable GOPROXY=off GONOSUMDB=* GOFLAGS=-mod=mod PYTHONDONTWRITEBYTECODE=1
# Rust : les sources seulement. La première compilation prend environ une minute et demie.
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends protobuf-compiler libprotobuf-dev && rm -rf /var/lib/apt/lists/*
COPY rust /opt/temporal-rust
RUN cd /opt/temporal-rust && CARGO_NET_OFFLINE=false cargo fetch --locked --target x86_64-unknown-linux-gnu && chmod -R a+rwX /opt/cargo /opt/temporal-rust
WORKDIR /work
