# Chaîne documentaire : Pandoc, LuaLaTeX, Beamer, PlantUML, Graphviz, Mermaid.
FROM debian:trixie-20261218-slim

ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates make git curl \
      python3 python3-yaml \
      pandoc \
      texlive-luatex texlive-latex-recommended texlive-latex-extra \
      texlive-fonts-recommended texlive-lang-french texlive-science \
      lmodern fonts-inter fonts-jetbrains-mono fonts-dejavu-core \
      graphviz plantuml librsvg2-bin poppler-utils \
      nodejs npm chromium \
 && rm -rf /var/lib/apt/lists/*

ENV PUPPETEER_SKIP_DOWNLOAD=true PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
RUN npm install -g @mermaid-js/mermaid-cli@12.2.0 && npm cache clean --force

# Chromium n'a pas de bac à sable utilisable dans un conteneur non privilégié.
RUN printf '{"executablePath":"/usr/bin/chromium","args":["--no-sandbox","--disable-gpu"]}\n' > /etc/puppeteer.json

# Le cache de polices LaTeX est préparé ici pour accélérer la première compilation.
ENV TEXMFVAR=/var/cache/texmf TEXMFCACHE=/var/cache/texmf
RUN mkdir -p "$TEXMFVAR" && luaotfload-tool --update --quiet && chmod -R a+rwX "$TEXMFVAR"

# Assemblage du PDF complet : fusion, signets et liens.
RUN apt-get update && apt-get install -y --no-install-recommends python3-pypdf \
 && rm -rf /var/lib/apt/lists/*

ENV HOME=/tmp CURSUS_CONTENEUR=documentation
WORKDIR /work
