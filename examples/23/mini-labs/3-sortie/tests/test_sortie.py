"""SOLUTION=…/corrige python3 -m unittest discover -s mini-labs/3-sortie/tests"""
import http.server
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.environ["SOLUTION"])
import sortie  # noqa: E402

LISTE = {("modele", 11700), ("api.exemple", 443)}


class Sortie(unittest.TestCase):
    def test_1_permises(self):
        for methode, cible in (("GET", "http://modele:11700/v1/models"), ("POST", "http://MODELE:11700/v1"), ("CONNECT", "api.exemple:443")):
            self.assertTrue(sortie.permise(methode, cible, LISTE), cible)

    def test_2_refusees(self):
        for methode, cible in (("GET", "http://mal.exemple/"), ("GET", "http://modele.mal.exemple:11700/"), ("GET", "http://mal.exemple/modele:11700"),
                               ("GET", "http://modele/"), ("GET", "http://modele:22/"), ("CONNECT", "api.exemple:22"), ("CONNECT", "mal.exemple:443"),
                               ("GET", "http://modele:11700@mal.exemple/"), ("GET", "http://169.254.169.254/latest/meta-data/"), ("GET", "/etc/passwd"),
                               ("GET", "ftp://modele:11700/"), ("GET", "http://modele:abc/"), ("GET", "")):
            self.assertFalse(sortie.permise(methode, cible, LISTE), cible)

    def test_3_en_vrai(self):
        recus = []

        class Loin(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                recus.append(self.path)
                self.send_response(302 if self.path == "/ailleurs" else 200)
                self.send_header("Location", "http://mal.exemple/")
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *_):
                pass

        loin = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Loin)
        port = loin.server_address[1]
        relais = sortie.servir(0, {("127.0.0.1", port)}, "127.0.0.1")
        for s in (loin, relais):
            threading.Thread(target=s.serve_forever, daemon=True).start()
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        ouvrir = urllib.request.build_opener(urllib.request.ProxyHandler({"http": f"http://127.0.0.1:{relais.server_address[1]}"})).open
        with ouvrir(f"http://127.0.0.1:{port}/a?b=1", timeout=5) as r:
            self.assertEqual(r.read(), b"ok")
        for adresse in ("http://localhost:1/vol", f"http://127.0.0.1:{port}/ailleurs"):
            with self.assertRaises(urllib.error.HTTPError) as e:   # La redirection repasse par le relais, qui la refuse.
                ouvrir(adresse, timeout=5)
            self.assertEqual(e.exception.code, 403)
            e.exception.close()
        self.assertEqual(recus, ["/a?b=1", "/ailleurs"])


if __name__ == "__main__":
    unittest.main()
