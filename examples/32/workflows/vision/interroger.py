"""Pose une question sur une image à un modèle qui voit.

    LLM_BASE_URL=… LLM_MODEL=… python3 interroger.py tableau.png "Quel parking est complet ?"
"""
import base64
import json
import os
import pathlib
import sys
import time
import urllib.request

CONSIGNE = "Réponds d'après l'image seulement, en une phrase. Si l'image ne montre pas la réponse, réponds exactement : absent de l'image."


def interroger(image, question, consigne=CONSIGNE, schema=None, jetons=700):
    """image : des octets PNG. Rend le texte, le nombre de jetons lus et la durée."""
    contenu = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(image).decode()}}, {"type": "text", "text": question}]
    corps = {"model": os.environ["LLM_MODEL"], "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": contenu}], "temperature": float(os.environ.get("TEMPERATURE", "0")), "max_tokens": jetons}
    if schema:
        corps["response_format"] = {"type": "json_schema", "json_schema": {"name": "reponse", "strict": True, "schema": schema}}
    entetes = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "")}
    debut = time.monotonic()
    with urllib.request.urlopen(urllib.request.Request(os.environ["LLM_BASE_URL"] + "/chat/completions", json.dumps(corps).encode(), entetes), timeout=300) as r:
        reponse = json.load(r)
    if reponse["choices"][0].get("finish_reason") != "stop":
        raise ValueError("réponse coupée")
    return reponse["choices"][0]["message"]["content"].strip(), reponse["usage"]["prompt_tokens"], time.monotonic() - debut


if __name__ == "__main__":
    texte, lus, duree = interroger(pathlib.Path(sys.argv[1]).read_bytes(), sys.argv[2])
    print(f"{texte}\n({lus} jetons lus, {duree:.1f} s)")
