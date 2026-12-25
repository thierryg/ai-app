# Une version qui démarre très bien, et qui échoue une fois sur cinq. Les sondes n'y voient rien.
FROM cursus.local/fil-rouge-api:1.1.0
COPY piege.py assistant/piege.py
CMD ["python3", "-u", "-m", "assistant.piege"]
