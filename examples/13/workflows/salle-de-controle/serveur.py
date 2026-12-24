"""La salle de contrôle : lance une mission, montre chaque état dès qu'il arrive, et laisse un humain l'arrêter."""
import http.server
import json
import os
import pathlib
import queue
import threading

import agent

PAGE = (pathlib.Path(__file__).parent / "page.html").read_bytes()
UNE_SEULE, EN_COURS = threading.Lock(), {}


class MissionSuivie(agent.Mission):
    """La même mission que dans l'atelier. Chaque ligne du journal part aussi vers la page."""

    def __init__(self, demande, file):
        self.file = file
        super().__init__(demande)

    def noter(self, etat, **details):
        super().noter(etat, **details)
        self.file.put(self.journal[-1] | {"jetons": self.jetons, "etapes_du_plan": self.plan})

    def appeler(self, messages, **options):
        if EN_COURS.get("arret"):                               # Lu avant chaque appel, comme le budget.
            raise agent.Arret("arrete", "arrêt demandé par une personne")
        return super().appeler(messages, **options)


def conduire(demande, file):
    etat, texte, mission = "erreur", "", None
    try:
        mission = MissionSuivie(demande, file)
        fin = mission.conduire()
        etat, texte = fin["issue"], fin["compte_rendu"]
    except agent.Arret as arret:
        etat, texte = arret.etat, str(arret)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as erreur:
        texte = type(erreur).__name__
    file.put({"fin": etat, "reponse": texte, "tours": mission.tours if mission else 0, "jetons": mission.jetons if mission else 0})


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def rendre(self, code, octets, genre="application/json; charset=utf-8"):
        self.send_response(code)
        for nom, valeur in (("Content-Type", genre), ("Content-Length", str(len(octets))),
                            ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):
        if self.path == "/":
            return self.rendre(200, PAGE, "text/html; charset=utf-8")
        if self.path in ("/taches", "/monde"):
            return self.rendre(200, json.dumps(agent.http(os.environ["OUTILS_URL"] + self.path), ensure_ascii=False).encode())
        self.rendre(200 if self.path == "/sante" else 404, b"{}")

    def do_POST(self):
        corps = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 5000))
        if self.path == "/arret":
            EN_COURS["arret"] = True
            return self.rendre(200, b"{}")
        if self.path != "/missions":
            return self.rendre(404, b"{}")
        if not UNE_SEULE.acquire(blocking=False):               # Un seul monde, donc une seule mission à la fois.
            return self.rendre(409, '{"erreur": "une mission est déjà en cours"}'.encode())
        try:
            choix = json.loads(corps)
            tache = agent.http(os.environ["OUTILS_URL"] + "/monde", {"tache": choix["tache"]})["demande"]
            EN_COURS["arret"], file = False, queue.Queue()
            fil = threading.Thread(target=conduire, args=({"tache": tache, "mode": choix.get("mode", "react")}, file))
            fil.start()
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.end_headers()
            ligne = {}
            while "fin" not in ligne:
                ligne = file.get()
                self.wfile.write(json.dumps(ligne, ensure_ascii=False).encode() + b"\n")
        except OSError:
            EN_COURS["arret"] = True                            # La page est partie : personne ne regarde, on s'arrête.
        except (ValueError, KeyError, TypeError):
            return self.rendre(400, b"{}")
        finally:
            if "fil" in locals():
                fil.join()
            UNE_SEULE.release()

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("", 8000), Gestionnaire).serve_forever()
