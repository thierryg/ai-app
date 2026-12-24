# NeMo Guardrails, chapitre 23. Aucune mesure d'usage n'est envoyée.
FROM python:3.13-slim
RUN pip install --no-cache-dir --disable-pip-version-check -q nemoguardrails==0.25.0
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 NEMO_GUARDRAILS_NO_USAGE_STATS=1 HF_HUB_OFFLINE=1
WORKDIR /app
COPY . .
USER 10001:10001
CMD ["python3", "juger.py"]
