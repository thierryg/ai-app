# ComfyUI, chapitre 32 : fabriquer une image par diffusion, sur un processeur ordinaire (d'où les nombres sur 32 bits, qu'il calcule bien plus vite que ceux sur 16). Le modèle (2,1 Go) est dans un volume, pas ici.
FROM python:3.13-slim
ARG VERSION=0.50.0 EMPREINTE=c191c43fdf60f40005f546c9a7c4e140a576fc6e655269049ab58264eaba80cb
RUN pip install --no-cache-dir --disable-pip-version-check -q --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 torchvision torchaudio
# Les modèles de workflows et la documentation embarquée pèsent lourd et ne servent pas ici.
RUN python3 -c "import urllib.request as u; u.urlretrieve('https://github.com/Comfy-Org/ComfyUI/archive/refs/tags/v${VERSION}.tar.gz', '/tmp/c.tgz')" \
 && echo "${EMPREINTE}  /tmp/c.tgz" | sha256sum -c - && mkdir /opt/comfyui && tar -xzf /tmp/c.tgz -C /opt/comfyui --strip-components=1 && rm /tmp/c.tgz \
 && grep -vE "^(torch|torchvision|torchaudio|comfyui-workflow-templates.*|comfyui-embedded-docs.*)$" /opt/comfyui/requirements.txt > /tmp/r.txt \
 && pip install --no-cache-dir --disable-pip-version-check -q -r /tmp/r.txt && rm /tmp/r.txt \
 && mkdir -p /donnees/output /donnees/temp /donnees/user /donnees/input /modeles/checkpoints && chmod -R a+rX /opt/comfyui && chmod -R 777 /donnees \
 && printf 'cours:\n  base_path: /modeles\n  checkpoints: checkpoints\n' > /opt/comfyui/extra_model_paths.yaml
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 DO_NOT_TRACK=1 HF_HUB_OFFLINE=1 LANG=C.UTF-8
USER 1000:1000
WORKDIR /opt/comfyui
CMD ["python3", "main.py", "--cpu", "--force-fp32", "--listen", "0.0.0.0", "--port", "8188", "--base-directory", "/donnees", "--extra-model-paths-config", "/opt/comfyui/extra_model_paths.yaml", "--database-url", "sqlite:////donnees/user/comfyui.db", "--disable-auto-launch", "--offline"]
