"""La chaîne entière, avec de vrais modèles de voix et un faux modèle de langage."""
import json
import os
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

import assistant
import ecouter
import voix

RECUS = []


class Faux(BaseHTTPRequestHandler):
    """Écrit une longue réponse, un mot toutes les 30 ms, comme un vrai modèle."""
    panne = False

    def do_POST(self):
        RECUS.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))["messages"])
        self.send_response(500 if self.panne else 200)
        self.end_headers()
        if self.panne:
            return
        try:
            for mot in "Le parking du Port est ouvert toute la nuit. Il reste des places au dernier étage. Le tarif change après vingt heures.".split(" "):
                self.wfile.write(f"data: {json.dumps({'choices': [{'delta': {'content': mot + ' '}}]})}\n\n".encode())
                self.wfile.flush()
                time.sleep(0.03)
            self.wfile.write(b"data: [DONE]\n\n")
        except OSError:                                        # L'assistant a raccroché : c'est voulu.
            pass

    def log_message(self, *_):
        pass


class Conversation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.serveur = ThreadingHTTPServer(("127.0.0.1", 0), Faux)
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()
        os.environ["LLM_BASE_URL"] = f"http://127.0.0.1:{cls.serveur.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def jouer(self, *repliques):
        RECUS.clear()
        trace = assistant.Assistant({"repliques": list(repliques), "vivante": False}, taille="base").converser(montrer=lambda _: None, limite=60)
        return trace, [o["ordre"] for o in trace]

    def test_une_question(self):
        trace, ordres = self.jouer({"texte": "Bonjour, est-ce que le parking est ouvert ?"})
        self.assertEqual(ordres[-1], "fini")
        self.assertEqual(ordres.count("dire"), 3)
        latence = next(o for o in trace if o["ordre"] == "latence")
        self.assertEqual(latence["total"], latence["attente"] + latence["transcription"] + latence["modele"] + latence["voix"])
        self.assertIn("ouvert", RECUS[0][-1]["content"])

    def test_interruption(self):
        trace, ordres = self.jouer({"texte": "Bonjour, est-ce que le parking est ouvert ?"}, {"texte": "Attendez, attendez, combien ça coûte ?", "coupe_a": 1200})
        entendu = next(o for o in trace if o["ordre"] == "taire")["entendu"]
        self.assertTrue(entendu.startswith("Le parking") and "vingt heures" not in entendu, entendu)
        self.assertEqual(RECUS[1][2], {"role": "assistant", "content": entendu})        # Le modèle sait où il a été coupé.
        self.assertEqual(ordres[-1], "fini")

    def test_panne(self):
        Faux.panne = True
        try:
            trace, _ = self.jouer({"texte": "Bonjour, est-ce que le parking est ouvert ?"})
        finally:
            Faux.panne = False
        self.assertIn("Pouvez-vous répéter", " ".join(o.get("texte", "") for o in trace))


class Voix(unittest.TestCase):
    def test_presence(self):
        self.assertGreater(max(voix.presence(voix.parler("Bonjour à tous."))), 0.9)
        self.assertLess(max(voix.presence(np.zeros(voix.CADENCE, np.float32))), 0.2)

    def test_bruit_au_bon_niveau(self):
        son = voix.parler("Bonjour à tous.")
        bruit = voix.bruiter(son, 10) - son
        self.assertAlmostEqual(10 * np.log10(np.mean(son ** 2) / np.mean(bruit ** 2)), 10, places=1)

    def test_transcrire(self):
        phrase = "Le parking est ouvert toute la nuit."
        self.assertEqual(ecouter.erreurs(phrase, voix.transcrire(voix.parler(phrase, vivante=False), "base")[0])[0], 0)


if __name__ == "__main__":
    unittest.main()
