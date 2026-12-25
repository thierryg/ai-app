# Chapitre 26 : scikit-learn, MLflow, DVC et Evidently. Aucune mesure d'usage n'est envoyée.
FROM python:3.13-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git make >/dev/null && rm -rf /var/lib/apt/lists/*
# Evidently 0.7.23 accepte pandas 3 à l'installation, puis échoue à l'import : pandas 2 est imposé.
RUN pip install --no-cache-dir --disable-pip-version-check -q scikit-learn==1.10.0 mlflow==3.19.0 dvc==3.67.1 evidently==0.7.23 "pandas<3" skops==0.16.0
ENV CURSUS_CONTENEUR=mlops HOME=/tmp PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp/mpl OMP_NUM_THREADS=2 LANG=C.UTF-8 USER=atelier \
    DO_NOT_TRACK=1 MLFLOW_DISABLE_TELEMETRY=true DVC_NO_ANALYTICS=1 GIT_AUTHOR_NAME=atelier GIT_AUTHOR_EMAIL=atelier@example.org \
    GIT_COMMITTER_NAME=atelier GIT_COMMITTER_EMAIL=atelier@example.org
RUN useradd --uid 1000 --no-create-home --home-dir /tmp atelier
WORKDIR /work
