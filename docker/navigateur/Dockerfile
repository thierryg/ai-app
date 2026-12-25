# Navigateur, chapitre 31 : Playwright et Chromium sans écran. L'image n'a besoin d'aucun réseau une fois construite.
FROM python:3.13-slim
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/navigateurs
RUN apt-get update -q && apt-get install -yq --no-install-recommends libatomic1 \
 && pip install --no-cache-dir --disable-pip-version-check -q playwright==1.66.1 \
 && playwright install --with-deps --only-shell chromium \
 && rm -rf /var/lib/apt/lists/* && chmod -R a+rX /opt/navigateurs
ENV CURSUS_CONTENEUR=navigateur HOME=/tmp PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8
WORKDIR /work
