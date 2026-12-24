# Frameworks d'agents, chapitre 14. Un environnement par framework : leurs dépendances ne se mélangent pas.
FROM python:3.13-slim
RUN set -e; installer() { nom=$1; shift; python3 -m venv /venv/$nom; /venv/$nom/bin/pip install --no-cache-dir --disable-pip-version-check -q "$@"; }; \
    installer langgraph langgraph==1.3.6 langchain-openai==1.8.11 langgraph-checkpoint-sqlite==3.2.0; \
    installer pydantic "pydantic-ai-slim[openai]==2.84.0"; \
    installer crewai crewai==1.15.54; \
    installer smolagents "smolagents[openai]==1.26.1"; \
    installer openai openai-agents==0.29.0; \
    installer a2a "a2a-sdk[http-server]==1.4.1" uvicorn==0.58.0 jsonschema==4.26.0
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends make && rm -rf /var/lib/apt/lists/*
ENV CURSUS_CONTENEUR=agents HOME=/tmp PYTHONDONTWRITEBYTECODE=1 \
    CREWAI_DISABLE_TELEMETRY=true CREWAI_TRACING_ENABLED=false OTEL_SDK_DISABLED=true OPENAI_AGENTS_DISABLE_TRACING=1 LANGSMITH_TRACING=false
WORKDIR /work
