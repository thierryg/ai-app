"""Un faux collecteur : écrit chaque envoi OTLP dans un fichier, une ligne par envoi. Il a servi à produire signaux.jsonl.

    python3 enregistrer.py signaux.jsonl 8141 &
    OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:8141 python3 ../workflows/plateforme/trafic.py --missions 15 --changement 8 --reel
"""
import http.server
import json
import sys


class Collecteur(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with open(sys.argv[1], "a", encoding="utf-8") as f:
            f.write(json.dumps({"chemin": self.path, "corps": corps}, ensure_ascii=False) + "\n")
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *_):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), Collecteur).serve_forever()
