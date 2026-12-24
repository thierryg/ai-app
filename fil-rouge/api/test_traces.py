"""L'API observée : un vrai collecteur factice, un vrai modèle factice, de vraies requêtes."""
import http.server
import json
import pathlib
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from assistant import adaptateurs, domaine, traces, web  # noqa: E402

PARENT = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"


def serveur(repondre):
    class G(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            code, corps = repondre(self, json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            corps = json.dumps(corps).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *_):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), G)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"


class Traces(unittest.TestCase):
    def setUp(self):
        self.spans, self.entetes, self.panne = [], [], False

        def collecter(_, corps):
            self.spans += corps["resourceSpans"][0]["scopeSpans"][0]["spans"]
            return 200, {}

        def modele(requete, _):
            self.entetes.append(requete.headers.get("traceparent"))
            return (503, {}) if self.panne else (200, {"choices": [{"message": {"content": "Quatorze."}, "finish_reason": "stop"}]})
        self.collecteur, adresse = serveur(collecter)
        self.modele, base = serveur(modele)
        self.traceur = traces.Traceur(adresse)
        self.api = web.creer(domaine.Assistant(adaptateurs.ModeleHttp(base + "/v1", "m"), adaptateurs.DepotMemoire()), traceur=self.traceur)
        self.api.RequestHandlerClass.log_message = lambda *_: None
        threading.Thread(target=self.api.serve_forever, daemon=True).start()

    def tearDown(self):
        urllib.request.install_opener(None)
        for s in (self.api, self.modele, self.collecteur):
            s.shutdown()
            s.server_close()

    def demander(self, cle="cle-0001", **entetes):
        requete = urllib.request.Request(f"http://127.0.0.1:{self.api.server_port}/v1/questions", json.dumps({"question": "Le code de lea@exemple.fr ?"}).encode(),
                                         {"Content-Type": "application/json", "Idempotency-Key": cle, **entetes})
        try:
            with urllib.request.build_opener().open(requete, timeout=5) as r:
                return r.status, r.headers["X-Trace-Id"]
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.headers["X-Trace-Id"]

    def attendre(self, nombre):
        limite = time.time() + 5
        while len(self.spans) < nombre and time.time() < limite:
            time.sleep(0.02)
        return {s["name"]: s for s in self.spans}

    def test_une_requete_deux_spans_une_trace(self):
        code, trace = self.demander(traceparent=PARENT)
        spans = self.attendre(2)
        entree, appel = spans["POST /v1/questions"], spans["POST /v1/chat/completions"]
        self.assertEqual((code, trace, entree["traceId"], appel["traceId"]), (201, *["4bf92f3577b34da6a3ce929d0e0e4736"] * 3))
        self.assertEqual((entree["parentSpanId"], appel["parentSpanId"]), ("00f067aa0ba902b7", entree["spanId"]))
        self.assertEqual(self.entetes, [f"00-{trace}-{appel['spanId']}-01"], "le modèle reçoit la suite de la trace")

    def test_une_panne_se_voit_et_ne_dit_rien_de_personnel(self):
        self.panne = True
        code, _ = self.demander()
        spans = self.attendre(2)
        self.assertEqual(code, 503)
        self.assertEqual([s.get("status") for s in spans.values()], [{"code": 2}] * 2)
        self.assertNotIn("lea", json.dumps(self.spans))

    def test_le_collecteur_en_panne_ne_retarde_rien(self):
        self.collecteur.shutdown()
        self.collecteur.server_close()
        debut = time.time()
        codes = [self.demander(f"cle-{n:04}")[0] for n in range(20)]
        self.assertEqual(codes, [201] * 20)
        self.assertLess(time.time() - debut, 2)

    def test_un_en_tete_faux_est_ignore(self):
        code, trace = self.demander(traceparent="00-" + "0" * 32 + "-00f067aa0ba902b7-01")
        self.assertEqual(code, 201)
        self.assertNotEqual(trace, "0" * 32)


if __name__ == "__main__":
    unittest.main()
