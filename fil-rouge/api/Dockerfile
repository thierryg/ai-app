FROM python:3.14.11-slim-trixie
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY assistant assistant
USER 65534:65534
CMD ["python3", "-u", "-m", "assistant.web"]
