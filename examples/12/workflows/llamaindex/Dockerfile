# docker build -t cursus-ia/llamaindex:1 examples/12/workflows/llamaindex
FROM python:3.13-slim
RUN pip install --no-cache-dir llama-index-core==0.14.26 llama-index-llms-openai-like==0.9.0
COPY chaine.py /app/
USER 65534:65534
ENV HOME=/tmp NLTK_DATA=/tmp TIKTOKEN_CACHE_DIR=/tmp
CMD ["python3", "-u", "/app/chaine.py"]
