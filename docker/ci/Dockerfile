# Image des tâches du pipeline : Python, Git, client Docker et outils de contrôle, versions figées.
FROM docker:29.10.2-cli AS docker
FROM anchore/syft:v1.58.0 AS syft
FROM ghcr.io/sigstore/cosign/cosign:v3.1.7 AS cosign
FROM zricethezav/gitleaks:v8.30.1 AS gitleaks

FROM python:3.14.11-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates curl \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir ruff==0.17.8 psycopg[binary]==3.3.11
COPY --from=docker   /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker   /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
COPY --from=syft     /syft /usr/local/bin/syft
COPY --from=cosign   /ko-app/cosign /usr/local/bin/cosign
COPY --from=gitleaks /usr/bin/gitleaks /usr/local/bin/gitleaks
WORKDIR /travail
