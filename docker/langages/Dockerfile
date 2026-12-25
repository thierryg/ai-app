# Les sept langages du cursus dans une seule image, aux versions figées.
FROM golang:1.27.3-trixie AS go
FROM rust:1.100.1-trixie AS rust
FROM node:lts-trixie-slim AS node
FROM eclipse-temurin:25-jdk-noble AS java
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM debian:trixie-20261218-slim
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git make cmake ninja-build pkg-config \
      gcc g++ gdb valgrind libc6-dev libcurl4-openssl-dev libssl-dev \
      libcjson-dev nlohmann-json3-dev \
      python3 python3-venv python3-yaml python3-pytest \
 && rm -rf /var/lib/apt/lists/*

COPY --from=go   /usr/local/go /usr/local/go
COPY --from=rust /usr/local/rustup /usr/local/rustup
COPY --from=rust /usr/local/cargo /usr/local/cargo
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
COPY --from=java /opt/java/openjdk /opt/java/openjdk
COPY --from=uv   /uv /uvx /usr/local/bin/
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm

# Jackson pour Java, dont les empreintes sont vérifiées.
COPY jackson.sha256 /opt/java-libs/
RUN cd /opt/java-libs && while read -r _ jar; do nom=${jar%-*}; version=${jar##*-}; version=${version%.jar}; \
      curl -sSfO "https://repo1.maven.org/maven2/com/fasterxml/jackson/core/$nom/$version/$jar"; \
    done < jackson.sha256 && sha256sum -c jackson.sha256

ENV JAVA_HOME=/opt/java/openjdk \
    RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/opt/cargo CARGO_NET_OFFLINE=true GOPATH=/tmp/go GOCACHE=/tmp/go-build \
    GOTOOLCHAIN=local HOME=/tmp \
    PATH=/usr/local/go/bin:/usr/local/cargo/bin:/opt/java/openjdk/bin:/usr/local/bin:/usr/bin:/bin \
    CURSUS_CONTENEUR=langages CLASSPATH_LIBS=/opt/java-libs/*

COPY rust-cache /opt/rust-cache
RUN cd /opt/rust-cache && CARGO_NET_OFFLINE=false cargo fetch && chmod -R a+rwX /opt/cargo /opt/rust-cache
# SQLite pour C et C++ (chapitre 15). Couche à part, pour ne pas reconstruire les précédentes.
RUN apt-get update && apt-get install -y --no-install-recommends libsqlite3-dev python3-jsonschema && rm -rf /var/lib/apt/lists/*
# Helm, pour contrôler le paquet du chapitre 25 sans cluster.
RUN curl -sSfo /tmp/helm.tgz https://get.helm.sh/helm-v4.3.3-linux-amd64.tar.gz \
 && echo "6cdf79e68da335e67f615c89c9ff090ff4733dbfef5ee8fd5f93ffbdd7460656  /tmp/helm.tgz" | sha256sum -c - \
 && tar -xzf /tmp/helm.tgz -C /usr/local/bin --strip-components=1 linux-amd64/helm && rm /tmp/helm.tgz
WORKDIR /work
