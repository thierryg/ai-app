"""Contrat commun du banc de mesure, contre un serveur dont on connaît les délais. SOLUTION désigne l'implémentation."""
import json
import os
import shlex
import subprocess
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)


class Serveur(ThreadingHTTPServer):
    request_queue_size = 64
    daemon_threads = True

    def __init__(self, reponses):
        super().__init__(("127.0.0.1", 0), Reponse)
        self.reponses, self.recues, self.verrou = reponses, [], threading.Lock()
        self.actives = self.maximum = 0


class Reponse(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def bloc(self, contenu):
        self.wfile.write(b"data: " + (contenu if isinstance(contenu, bytes) else json.dumps(contenu).encode()) + b"\n\n")
        self.wfile.flush()

    def do_POST(self):
        s = self.server
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with s.verrou:
            r = s.reponses[min(len(s.recues), len(s.reponses) - 1)]
            s.recues.append((self.path, corps))
            s.actives += 1
            s.maximum = max(s.maximum, s.actives)
        try:
            self.repondre(r)
        except OSError:
            pass
        finally:
            with s.verrou:
                s.actives -= 1

    def repondre(self, r):
        if r.get("code", 200) != 200:
            self.send_error(r["code"])
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.bloc({"choices": [{"delta": {"role": "assistant", "content": ""}}]})      # Le rôle part tout de suite.
        time.sleep(r.get("attente", 0.05))
        blocs = r.get("blocs", 5)
        for i in range(blocs):
            if i:
                time.sleep(r.get("ecart", 0.02))
            self.bloc({"choices": [{"delta": {r.get("champ", "content"): "mot " * r.get("groupe", 1)}}]})
        if r.get("coupure"):
            return
        self.bloc({"choices": [], "usage": {"completion_tokens": blocs * r.get("groupe", 1)}})
        self.bloc(b"[DONE]")


class Contrat(unittest.TestCase):
    def lancer(self, *reponses, **changements):
        serveur = Serveur(reponses or ({},))
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        demande = {"modele": "m", "prompt": "Bonjour", "max_jetons": 50, "passages": 3, "chauffe": 0, "simultanees": 1} | changements
        r = subprocess.run(COMMANDE, cwd=SOLUTION, input=json.dumps(demande), capture_output=True, text=True, timeout=30,
                           env=os.environ | {"LLM_BASE_URL": f"http://127.0.0.1:{serveur.server_port}/v1"})
        return r.returncode, json.loads(r.stdout) if r.stdout.strip() else None, serveur

    def proche(self, valeur, attendu, tolerance):
        self.assertGreaterEqual(valeur, attendu * 0.9)
        self.assertLessEqual(valeur, attendu * (1 + tolerance))

    def test_la_requete_envoyee(self):
        _, _, serveur = self.lancer(passages=1)
        chemin, corps = serveur.recues[0]
        self.assertEqual(chemin, "/v1/chat/completions")
        self.assertEqual((corps["model"], corps["max_tokens"], corps["stream"], corps["temperature"]), ("m", 50, True, 0))
        self.assertTrue(corps["stream_options"]["include_usage"])

    def test_le_role_n_est_pas_le_premier_jeton(self):
        code, r, _ = self.lancer({"attente": 0.3})
        self.assertEqual((code, r["reussies"], r["echecs"]), (0, 3, {}))
        self.proche(r["ttft_ms"]["mediane"], 300, 0.4)

    def test_la_reflexion_compte_comme_premier_jeton(self):
        _, r, _ = self.lancer({"champ": "reasoning_content"})
        self.assertEqual(r["reussies"], 3)

    def test_le_debit_ne_contient_pas_l_attente(self):
        _, r, _ = self.lancer({"attente": 0.4, "ecart": 0.05, "blocs": 6})
        self.assertLess(r["debit"]["mediane"], 20.5)            # 5 intervalles de 50 ms : 20 jetons par seconde.
        self.assertGreater(r["debit"]["mediane"], 14)

    def test_les_jetons_ne_sont_pas_les_blocs(self):
        _, r, _ = self.lancer({"ecart": 0.05, "blocs": 6, "groupe": 4})
        self.assertGreater(r["debit"]["mediane"], 60)           # 23 jetons en 250 ms : 92 par seconde.

    def test_la_chauffe_est_ecartee(self):
        _, r, serveur = self.lancer({"attente": 0.6}, {}, chauffe=1)
        self.assertEqual(len(serveur.recues), 4)
        self.assertLess(r["ttft_ms"]["max"], 400)

    def test_mediane_minimum_maximum(self):
        _, r, _ = self.lancer({"attente": 0.1}, {"attente": 0.6}, {"attente": 0.2}, {"attente": 0.3}, passages=4)
        t = r["ttft_ms"]
        self.proche(t["min"], 100, 0.8)
        self.proche(t["mediane"], 250, 0.4)
        self.proche(t["max"], 600, 0.3)

    def test_un_echec_est_compte_mais_pas_mesure(self):
        code, r, _ = self.lancer({"code": 503}, {"coupure": True}, {})
        self.assertEqual((code, r["reussies"], r["echecs"]), (0, 1, {"http_503": 1, "coupure": 1}))

    def test_tout_echoue(self):
        code, r, _ = self.lancer({"code": 500})
        self.assertEqual((code, r["reussies"], r["ttft_ms"], r["debit"]), (1, 0, None, None))

    def test_delai_depasse(self):
        code, r, _ = self.lancer({"attente": 3}, {}, passages=2, delai_s=1)
        self.assertEqual((code, r["echecs"]), (0, {"delai": 1}))

    def test_simultanees(self):
        _, r, serveur = self.lancer({"attente": 0.3}, passages=8, simultanees=4)
        self.assertEqual((serveur.maximum, r["reussies"]), (4, 8))
        _, seul, _ = self.lancer({"attente": 0.3}, passages=2, simultanees=1)
        self.assertGreater(r["debit_total"], 2 * seul["debit_total"])

    def test_demande_invalide(self):
        for changement in ({"passages": 0}, {"simultanees": 0}, {"prompt": None}, {"chauffe": -1}):
            code, r, serveur = self.lancer(**changement)
            self.assertEqual((code, r, len(serveur.recues)), (2, None, 0), changement)


if __name__ == "__main__":
    unittest.main()
