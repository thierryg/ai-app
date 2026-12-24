"""Le workflow entier, avec un faux modèle : une demande avec un schéma est une extraction, les autres sont des réponses."""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent


class FauxModele(http.server.BaseHTTPRequestHandler):
    recues, panne = [], False

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FauxModele.recues.append(d)
        dernier = d["messages"][-1]["content"]
        if "response_format" in d:
            message = dernier.rsplit("Message : ", 1)[1]
            texte = json.dumps({"faits": [{"entite": "Moi", "attribut": "ville", "valeur": v} for v in ("Lyon", "Nantes") if f"habite {v}" in message]})
        else:
            texte = "Résumé court." if "Suite :" in dernier else "D'accord."
        corps = json.dumps({"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": texte}}], "usage": {"prompt_tokens": 10, "total_tokens": 12}}).encode()
        self.send_response(500 if FauxModele.panne else 200)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Souvenirs(unittest.TestCase):
    def setUp(self):
        FauxModele.recues, FauxModele.panne = [], False
        modele = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FauxModele)
        threading.Thread(target=modele.serve_forever, daemon=True).start()
        dossier = tempfile.TemporaryDirectory()
        with http.server.HTTPServer(("127.0.0.1", 0), None) as libre:
            self.port = libre.server_port
        chemins = os.pathsep.join([str(ICI), str(ICI.parent.parent / "solution/python3")])
        programme = subprocess.Popen([sys.executable, ICI / "serveur.py", dossier.name + "/s.sqlite", str(self.port)],
                                     env=os.environ | {"PYTHONPATH": chemins, "LLM_BASE_URL": f"http://127.0.0.1:{modele.server_port}/v1"})
        for nettoyer in (dossier.cleanup, modele.server_close, modele.shutdown, programme.wait, programme.kill):
            self.addCleanup(nettoyer)
        for _ in range(100):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{self.port}/sante").close()
                break
            except OSError:
                time.sleep(0.1)

    def demander(self, chemin, qui="alice", **corps):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{chemin}", json.dumps({"qui": qui, **corps}).encode())
        try:
            with urllib.request.urlopen(r, timeout=30) as reponse:
                return json.load(reponse)
        except urllib.error.HTTPError as erreur:
            with erreur:
                return {"code": erreur.code}

    def test_un_fait_dit_en_mars_sert_en_decembre(self):
        self.assertEqual(self.demander("/dire", texte="J'habite Lyon", jour="2026-03-01")["faits"], [{"sujet": "moi, ville", "valeur": "Lyon", "effet": "nouveau"}])
        r = self.demander("/dire", texte="J'habite Nantes", jour="2026-06-01")
        self.assertEqual((r["envoye"], r["reponse"]), ([], "C'est noté. moi, ville : Nantes (je remplace l'ancienne valeur)."))
        envoye = self.demander("/dire", texte="Quelle est ma ville ?", jour="2026-12-24", fil="autre")["envoye"]
        self.assertIn("- moi, ville : Nantes (depuis le 2026-06-01) ; avant, Lyon du 2026-03-01 au 2026-06-01", envoye[0]["content"])
        envoye = self.demander("/dire", texte="Et en avril 2026 ?", jour="2026-12-24", fil="troisième")["envoye"][0]["content"]
        self.assertIn("tels qu’ils étaient le 2026-04-15 :\n- moi, ville : Lyon", envoye)
        self.assertNotIn("Nantes", envoye)

    def test_le_modele_ne_lit_pas_les_confirmations(self):
        self.demander("/dire", texte="J'habite Lyon", jour="2026-03-01")
        envoye = self.demander("/dire", texte="Où ?", jour="2026-03-02")["envoye"]
        self.assertEqual([m["role"] for m in envoye], ["system", "user", "user"])
        self.assertEqual([m["role"] for m in self.demander("/voir")["messages"]], ["user", "programme", "user", "assistant"])

    def test_bob_ne_voit_rien_d_alice(self):
        self.demander("/dire", texte="J'habite Lyon", jour="2026-03-01")
        self.assertEqual(self.demander("/voir", "bob"), {"faits": [], "messages": [], "resume": None})
        self.assertNotIn("Lyon", json.dumps(self.demander("/dire", "bob", texte="Où ?", jour="2026-03-02")["envoye"]))

    def test_une_longue_conversation_est_resumee(self):
        tours = [self.demander("/dire", texte="mot " * 100, jour="2026-03-01") for _ in range(5)]
        self.assertEqual([t["resume"] for t in tours if t["resume"]][:1], ["Résumé court."])
        self.assertIn("Résumé court.", self.demander("/dire", texte="Suite", jour="2026-03-02")["envoye"][0]["content"])

    def test_effacer_jusque_dans_les_octets(self):
        self.demander("/dire", texte="J'habite Lyon", jour="2026-03-01")
        self.assertGreater(sum(self.demander("/traces", mot="Lyon").values()), 0)
        self.assertTrue(self.demander("/effacer")["complet"])
        self.assertEqual(sum(self.demander("/traces", mot="Lyon").values()), 0)

    def test_modele_en_panne_et_demandes_abimees(self):
        self.assertEqual(self.demander("/dire", texte="Bonjour", jour="hier"), {"code": 400})
        self.assertEqual(self.demander("/dire", jour="2026-03-01"), {"code": 400})
        FauxModele.panne = True
        self.assertEqual(self.demander("/dire", texte="Bonjour", jour="2026-03-01"), {"code": 503})


if __name__ == "__main__":
    unittest.main()
