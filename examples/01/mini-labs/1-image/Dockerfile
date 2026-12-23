FROM python:3.14.11-slim-trixie
WORKDIR /app
# Ce qui change rarement d'abord : la couche reste en cache quand seul le code change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER 65534:65534
CMD ["python3", "app.py"]
