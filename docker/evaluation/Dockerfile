# Évaluation, chapitre 21 : Ragas, et le client du modèle. Aucune mesure d'usage n'est envoyée.
FROM python:3.13-slim
RUN pip install --no-cache-dir --disable-pip-version-check -q ragas==0.4.4 openai
ENV CURSUS_CONTENEUR=evaluation HOME=/tmp PYTHONDONTWRITEBYTECODE=1 RAGAS_DO_NOT_TRACK=true LANGSMITH_TRACING=false HF_HUB_OFFLINE=1
WORKDIR /work
