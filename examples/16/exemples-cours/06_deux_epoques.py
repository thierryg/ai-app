"""Un client récent rencontre trois serveurs. Il doit deviner leur époque sans se tromper de conclusion."""
import http.server
import json
import pathlib
import sys
import threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "../workflows/passerelle"))
from client import Client, ErreurMCP  # noqa: E402


def faux_serveur(repondre):
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            m = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            statut, r = repondre(m, self.headers)
            octets = json.dumps({"jsonrpc": "2.0", "id": m.get("id")} | r).encode() if r else b""
            self.send_response(statut)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(octets)))
            self.end_headers()
            self.wfile.write(octets)

        def log_message(self, *_):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}/mcp"


OUTILS = {"result": {"tools": [{"name": "etat_service"}]}}


def recent(m, entetes):
    return 200, OUTILS


def ancien(m, entetes):
    if m["method"] == "initialize":
        return 200, {"result": {"protocolVersion": "2025-11-25"}}
    return (200, OUTILS) if entetes["MCP-Protocol-Version"] == "2025-11-25" else (400, {"error": {"code": -32000, "message": "Server not initialized"}})


def futur(m, entetes):
    return 400, {"error": {"code": -32022, "message": "Unsupported protocol version", "data": {"supported": ["2028-01-01"], "requested": "2026-07-28"}}}


for nom, serveur in (("récent", recent), ("ancien", ancien), ("du futur", futur)):
    c = Client(faux_serveur(serveur), lambda: "x")
    try:
        c.outils()
        fin = "parle " + c.version
    except ErreurMCP as e:
        fin = f"abandon : il exige {e.data['supported']}"
    print(f"serveur {nom:<9}: {' → '.join(t['envoye']['method'] for t in c.trace):<68} {fin}")
