"""Le triage du fil rouge : une ligne de journal entre, une fiche vérifiée sort.

    LLM_BASE_URL=http://127.0.0.1:8163/v1 LLM_MODEL=triage python3 triage.py < journal.txt

Le modèle propose le code et la cible. Le programme vérifie tout ce qui peut l'être, et calcule lui-même l'urgence et l'équipe.
Ce qui échoue part chez une personne, avec la raison.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

CODES = {"S1", "S2", "R1", "R2", "R3", "A1", "A2", "P1", "P2", "C1", "B1", "N0"}
CONSIGNE = "Sort one server log line. Reply with one JSON object only."
# L'équipe change chaque semaine : elle vient d'une table, jamais du modèle.
EQUIPES = {"S": "stockage", "R": "reseau", "A": "securite", "P": "systeme", "C": "securite", "B": "stockage"}


def demander(ligne):
    corps = json.dumps({"model": os.environ.get("LLM_MODEL", "triage"), "temperature": 0, "max_tokens": 60,
                        "messages": [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": ligne}]}).encode()
    r = urllib.request.Request(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", corps, {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as reponse:
        return json.load(reponse)["choices"][0]["message"]["content"]


def verifier(ligne, reponse):
    """La fiche, ou ValueError avec la raison."""
    trouve = re.search(r"\{[^{}]*\}", reponse)
    try:
        fiche = json.loads(trouve[0]) if trouve else None
    except ValueError:
        fiche = None
    if not isinstance(fiche, dict) or not isinstance(fiche.get("target"), str):
        raise ValueError("illisible")
    code, cible, reste = fiche.get("code"), fiche["target"], ligne.split(" ", 1)[-1]
    if code == "X0":
        raise ValueError("hors nomenclature")
    if code not in CODES:
        raise ValueError("code inconnu")
    # La cible doit être un mot entier de la ligne. Un petit modèle écrit volontiers « charlene » pour « carol ».
    if not cible or not re.search(rf"(?<![\w.-]){re.escape(cible)}(?![\w-])", reste):
        raise ValueError("cible absente de la ligne")
    production = ligne.startswith("prod-")
    return {"code": code, "cible": cible, "urgence": "aucune" if code == "N0" else "haute" if production else "basse", "equipe": EQUIPES.get(code[0])}


def trier(ligne):
    try:
        return {"ligne": ligne, **verifier(ligne, demander(ligne))}
    except ValueError as e:
        raison = str(e)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError):
        raison = "modèle injoignable"
    return {"ligne": ligne, "a_verifier": raison, "urgence": "haute" if ligne.startswith("prod-") else "basse"}


if __name__ == "__main__":
    for ligne in sys.stdin:
        if ligne.strip():
            print(json.dumps(trier(ligne.strip()), ensure_ascii=False), flush=True)
