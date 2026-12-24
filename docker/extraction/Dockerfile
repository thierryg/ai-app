# Extraction de documents, chapitre 10 : Docling, Tesseract et Poppler, sur processeur. Les modèles sont dans l'image.
FROM python:3.14.11-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-fra poppler-utils libgl1 libglib2.0-0t64 \
 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 torchvision \
 && pip install --no-cache-dir docling==2.159.2
ENV DOCLING_ARTIFACTS_PATH=/opt/docling
RUN docling-tools models download -o /opt/docling layout tableformer && chmod -R a+rX /opt
ENV HF_HUB_OFFLINE=1 HOME=/tmp OMP_NUM_THREADS=4 LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 CURSUS_CONTENEUR=extraction
WORKDIR /work
