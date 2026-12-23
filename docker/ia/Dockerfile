# PyTorch sur processeur et un petit modèle réel, à une révision figée. Tout fonctionne ensuite sans réseau.
FROM python:3.14.11-slim-trixie
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 \
 && pip install --no-cache-dir transformers==5.27.1 tokenizers==0.23.3 tiktoken==0.14.0 numpy==2.5.5 PyYAML
ENV TIKTOKEN_CACHE_DIR=/opt/tiktoken HF_HOME=/opt/hf
RUN python3 -c "import tiktoken; [tiktoken.get_encoding(n) for n in ('gpt2', 'cl100k_base', 'o200k_base')]" \
 && python3 -c "from huggingface_hub import snapshot_download as s; s('HuggingFaceTB/SmolLM2-135M', revision='93efa2f097d58c2a74874c7e644dbc9b0cee75a2', local_dir='/opt/modeles/smollm2-135m', allow_patterns=['*.json', '*.safetensors', '*.txt'])" \
 && rm -rf /opt/hf && chmod -R a+rX /opt
# Deux threads : des mesures comparables d'un poste à l'autre, sans saturer la machine.
ENV HF_HUB_OFFLINE=1 HOME=/tmp HF_HOME=/tmp/hf CURSUS_CONTENEUR=ia MODELE=/opt/modeles/smollm2-135m \
    OMP_NUM_THREADS=2 LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
