import json
import pathlib
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import fabriquer

ICI = pathlib.Path(__file__).resolve().parent
LABO = ICI.parents[1] / "mini-labs" / "3-comfyui"


def graphe(chemin=ICI / "graphe.json"):
    return json.loads(chemin.read_text(encoding="utf-8"))


class Fabriquer(unittest.TestCase):
    def test_ordre(self):
        ordre = fabriquer.ordonner(graphe())
        for n, noeud in graphe().items():
            for source in fabriquer.liens(noeud).values():
                self.assertLess(ordre.index(source), ordre.index(n))

    def test_graphe_juste(self):
        self.assertEqual(fabriquer.verifier(graphe()), [])
        self.assertEqual(fabriquer.verifier(graphe(LABO / "corrige.json")), [])

    def test_labo(self):
        r = fabriquer.verifier(graphe(LABO / "depart.json"))
        self.assertEqual(len(r), 4)                            # Trois fils faux : l'un d'eux ferme aussi un cercle.
        self.assertIn("en cercle", r[0])

    def test_reproches(self):
        g = graphe()
        g["6"]["inputs"]["vae"] = ["9", 0]
        self.assertIn("nœud 9 n'existe pas", fabriquer.verifier(g)[0])
        g = graphe()
        g["6"]["inputs"]["vae"] = "ae.safetensors"
        self.assertIn("il faut un lien", fabriquer.verifier(g)[0])
        g = graphe()
        del g["7"]
        self.assertEqual(fabriquer.verifier(g), ["aucun nœud n'écrit l'image"])

    def test_regler(self):
        g = graphe()
        fabriquer.regler(g, "5.steps=8")
        fabriquer.regler(g, "2.text=une barrière = fermée")
        self.assertEqual((g["5"]["inputs"]["steps"], g["2"]["inputs"]["text"]), (8, "une barrière = fermée"))
        for faux in ("5.steps=huit", "5.model=x", "9.steps=1", "steps=3"):
            with self.assertRaises(fabriquer.Refus):
                fabriquer.regler(g, faux)

    def test_lancer(self):
        """Un faux ComfyUI : la première question arrive trop tôt, la seconde trouve l'image."""
        etat = {"visites": 0}

        class Faux(BaseHTTPRequestHandler):
            def repondre(self, corps):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(corps)

            def do_POST(self):
                etat["graphe"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["prompt"]
                self.repondre(b'{"prompt_id": "a"}')

            def do_GET(self):
                if self.path.startswith("/api/view"):
                    return self.repondre(b"PNG")
                etat["visites"] += 1
                fini = {"a": {"status": {"completed": True, "status_str": "success"}, "outputs": {"7": {"images": [{"filename": "x.png", "subfolder": "", "type": "output"}]}}}}
                self.repondre(json.dumps(fini if etat["visites"] > 1 else {}).encode())

            def log_message(self, *_):
                pass

        serveur = ThreadingHTTPServer(("127.0.0.1", 0), Faux)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        fabriquer.ADRESSE = f"http://127.0.0.1:{serveur.server_port}"
        self.assertEqual(fabriquer.lancer(graphe())[0], b"PNG")
        self.assertEqual(etat["graphe"], graphe())
        serveur.shutdown()
        serveur.server_close()


if __name__ == "__main__":
    unittest.main()
