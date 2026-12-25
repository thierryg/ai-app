# Adapter un petit modèle sur un processeur ordinaire. Repart de l'image « ia » : PyTorch y est déjà.
FROM cursus-ia/ia:1
RUN pip install --no-cache-dir peft==0.22.0 trl==1.20.0 accelerate==1.16.0 datasets==5.2.0 matplotlib \
 && HF_HUB_OFFLINE=0 HF_HOME=/opt/hf python3 -c "from huggingface_hub import snapshot_download as s; s('HuggingFaceTB/SmolLM2-135M-Instruct', revision='12fd25f77366fa6b3b4b768ec3050bf629380bac', local_dir='/opt/modeles/smollm2-135m-instruct', allow_patterns=['*.json', '*.safetensors', '*.txt', '*.jinja'])" \
 && rm -rf /opt/hf && chmod -R a+rX /opt
ENV CURSUS_CONTENEUR=adaptation MODELE=/opt/modeles/smollm2-135m-instruct HF_DATASETS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 TRL_EXPERIMENTAL_SILENCE=1
