FROM python:3.14.11-slim-trixie
RUN pip install --no-cache-dir --disable-pip-version-check -q temporalio==1.38.0
COPY agence /ex/agence
COPY solution/python3/*.py /ex/ouvrier/
WORKDIR /ex/ouvrier
USER 65534:65534
