"""La page de l'assistant qui se souvient. Chaque demande ouvre sa propre connexion : aucune donnée de personne ne vit dans ce programme."""
import contextlib
import datetime
import http.server
import json
import pathlib
import sys
import threading

import assistant
import memoire

ICI, BASE = pathlib.Path(__file__).parent, pathlib.Path(sys.argv[1])
VERROU = threading.Lock()                                        # Un tour à la fois : le modèle local n'en sert pas plus.


def voir(base, qui, fil):
    faits = [dict(zip(("sujet", "valeur", "source", "debut", "fin"), f)) for f in base.execute(
        "SELECT sujet, valeur, source, debut, fin FROM faits WHERE utilisateur = ? ORDER BY sujet, debut", (qui,))]
    for f in faits:
        f |= {"debut": assistant.date(f["debut"]), "fin": f["fin"] and assistant.date(f["fin"])}
    messages = [dict(zip(("role", "texte", "jour"), m)) for m in base.execute(
        "SELECT role, texte, jour FROM messages WHERE utilisateur = ? AND fil = ? ORDER BY numero", (qui, fil))]
    resume = base.execute("SELECT texte FROM resumes WHERE utilisateur = ? AND fil = ?", (qui, fil)).fetchone()
    return {"faits": faits, "messages": [m | {"jour": assistant.date(m["jour"])} for m in messages], "resume": resume and resume[0]}


def traces(mot):
    """La preuve par les octets : le mot est-il encore quelque part dans les fichiers ?"""
    return {f.name: f.read_bytes().count(mot.encode()) for f in sorted(BASE.parent.glob(BASE.name + "*"))}


def jour(texte):
    try:
        return (datetime.date.fromisoformat(texte) - datetime.date(1970, 1, 1)).days
    except ValueError as erreur:
        raise TypeError("date attendue : AAAA-MM-JJ") from erreur


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def rendre(self, code, objet, genre="application/json; charset=utf-8"):
        octets = objet if isinstance(objet, bytes) else json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        for nom, valeur in (("Content-Type", genre), ("Content-Length", str(len(octets))),
                            ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):
        if self.path == "/":
            return self.rendre(200, (ICI / "page.html").read_bytes(), "text/html; charset=utf-8")
        self.rendre(200 if self.path == "/sante" else 404, {})

    def do_POST(self):
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20_000)))
            qui, fil = str(d.get("qui", "")), str(d.get("fil", "principal"))
            # Démonstration : la personne se déclare. En vrai, son identité vient d'une session vérifiée, jamais du corps.
            with contextlib.closing(memoire.ouvrir(str(BASE))) as base:
                if self.path == "/voir":
                    return self.rendre(200, voir(base, qui, fil))
                if self.path == "/traces" and len(d["mot"]) >= 3:
                    return self.rendre(200, traces(d["mot"]))
                if self.path == "/effacer":
                    with VERROU:
                        return self.rendre(200, memoire.effacer(base, {"utilisateur": qui}))
                if self.path == "/dire" and qui and d["texte"].strip():
                    if not VERROU.acquire(blocking=False):
                        return self.rendre(409, {"erreur": "une réponse est déjà en cours"})
                    try:
                        return self.rendre(200, assistant.tour(base, qui, fil, d["texte"].strip()[:2000], jour(d["jour"])))
                    finally:
                        VERROU.release()
            self.rendre(404, {})
        except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
            self.rendre(400, {"erreur": "demande invalide"})
        except (OSError, ValueError) as erreur:
            self.rendre(503, {"erreur": f"modèle indisponible : {type(erreur).__name__}"})

    def log_message(self, *_):                                   # Un journal HTTP qui contiendrait les messages serait une mémoire de plus.
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("", int(sys.argv[2]) if len(sys.argv) > 2 else 8000), Gestionnaire).serve_forever()
