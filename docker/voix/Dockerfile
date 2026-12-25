# Voix, chapitre 32 : transcrire (faster-whisper) et parler (Piper), sur un processeur ordinaire.
# Les modèles sont dans l'image, à une révision figée : aucun réseau une fois construite.
FROM python:3.13-slim
RUN apt-get update -q && apt-get install -yq --no-install-recommends fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir --disable-pip-version-check -q faster-whisper==1.2.1 "av<17" piper-tts==1.9.2 pillow
RUN HF_HOME=/tmp/hf python3 -c "from huggingface_hub import snapshot_download as s, hf_hub_download as f; \
s('Systran/faster-whisper-tiny', revision='d90ca5fe260221311c53c58e660288d3deb8d356', local_dir='/opt/modeles/tiny'); \
s('Systran/faster-whisper-base', revision='ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66', local_dir='/opt/modeles/base'); \
s('Systran/faster-whisper-small', revision='536b0662742c02347bc0e980a01041f333bce120', local_dir='/opt/modeles/small'); \
[f('rhasspy/piper-voices', 'fr/fr_FR/%s/medium/fr_FR-%s-medium.onnx%s' % (v, v, x), revision='6f75de497640247e030d7607ac2a5fe335b6f8e9', local_dir='/opt/voix') for v in ('siwis', 'upmc') for x in ('', '.json')]" \
 && rm -rf /tmp/hf && chmod -R a+rX /opt
ENV CURSUS_CONTENEUR=voix HOME=/tmp HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 \
    PYTHONDONTWRITEBYTECODE=1 LANG=C.UTF-8 MODELES=/opt/modeles VOIX=/opt/voix/fr/fr_FR
WORKDIR /work
