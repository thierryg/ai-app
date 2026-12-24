"""La chaîne entière sans modèle : serveur de jetons, deux serveurs, passerelle, client. Puis l'assistant, avec un faux modèle."""
import http.server
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI / "../../solution/python3")]
import assistant  # noqa: E402
import serveur  # noqa: E402
from client import Client, ErreurMCP, jeton_de  # noqa: E402


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FauxModele(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        demande = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        dernier = demande["messages"][-1]
        if dernier["role"] == "tool":
            message = {"content": "Constat : " + dernier["content"]}
        else:
            message = {"content": None, "tool_calls": [{"id": "a1", "type": "function", "function": {"name": "lyon__redemarrer_service", "arguments": '{"service": "orion"}'}}]}
        octets = json.dumps({"choices": [{"message": message}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(octets)))
        self.end_headers()
        self.wfile.write(octets)

    def log_message(self, *_):
        pass


class Chaine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dossier = pathlib.Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dossier)
        cls.ports = {n: port_libre() for n in ("jetons", "paris", "lyon", "passerelle", "modele")}
        cls.url = {n: f"http://127.0.0.1:{p}/mcp" for n, p in cls.ports.items()}
        emetteur = f"http://127.0.0.1:{cls.ports['jetons']}"
        cls.secrets = {cls.url[n]: f"cle-de-{n}" for n in ("paris", "lyon", "passerelle")}
        cls.env = os.environ | {
            "EMETTEUR": emetteur, "JETONS_URL": emetteur, "SECRETS": json.dumps(cls.secrets), "PERSONNES": '{"alice": ["lire", "agir"], "bob": ["lire"]}',
            "INTERMEDIAIRES": json.dumps({"passerelle": {"secret": "s3", "ressource": cls.url["passerelle"], "vers": [cls.url["paris"], cls.url["lyon"]]}}),
            "SECRET_PASSERELLE": "s3", "AMONTS": json.dumps({"paris": cls.url["paris"], "lyon": cls.url["lyon"]}), "CATALOGUE": str(cls.dossier / "catalogue.json"),
            "PASSERELLE": cls.url["passerelle"], "LLM_BASE_URL": f"http://127.0.0.1:{cls.ports['modele']}/v1"}
        os.environ.update(cls.env)
        faux = http.server.ThreadingHTTPServer(("127.0.0.1", cls.ports["modele"]), FauxModele)
        threading.Thread(target=faux.serve_forever, daemon=True).start()
        cls.addClassCleanup(faux.server_close)
        cls.addClassCleanup(faux.shutdown)
        cls.processus = {"jetons": cls.lancer("jetons", ICI / "jetons.py", ())}
        for site in ("paris", "lyon"):
            shutil.copytree(ICI / "../../donnees", cls.dossier / site)
            cls.processus[site] = cls.site(site)
        cls.lancer("passerelle", ICI / "passerelle.py", (), RESSOURCE=cls.url["passerelle"], SECRET_JETONS="cle-de-passerelle")
        cls.approuver()

    @classmethod
    def site(cls, site):
        return cls.lancer(site, ICI / "../../solution/python3/serveur.py", ("http",), DONNEES=str(cls.dossier / site), RESSOURCE=cls.url[site],
                          SECRET_JETONS=f"cle-de-{site}", SECRET_ETAT=f"etat-{site}")

    @classmethod
    def lancer(cls, nom, fichier, avant, **env):
        journal = open(cls.dossier / f"{nom}.txt", "a")
        cls.addClassCleanup(journal.close)
        p = subprocess.Popen([sys.executable, str(fichier), *avant, str(cls.ports[nom])], env=cls.env | env, stderr=journal)
        cls.addClassCleanup(p.wait)
        cls.addClassCleanup(p.kill)
        for _ in range(200):
            try:
                socket.create_connection(("127.0.0.1", cls.ports[nom]), 1).close()
                return p
            except OSError:
                time.sleep(0.05)
        raise RuntimeError(nom)

    @classmethod
    def approuver(cls):
        subprocess.run([sys.executable, str(ICI / "passerelle.py"), "approuver", "alice"], env=cls.env | {"RESSOURCE": cls.url["passerelle"]}, check=True, capture_output=True)

    def client(self, personne="alice", capacites=None):
        acces = jeton_de(personne, self.url["passerelle"])
        return Client(self.url["passerelle"], lambda: acces, {"elicitation": {}} if capacites is None else capacites)

    def actions(self, site):
        f = self.dossier / site / "actions.jsonl"
        return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []

    def journal(self, nom):
        return (self.dossier / f"{nom}.txt").read_text()

    def test_deux_serveurs_aux_noms_identiques(self):
        c = self.client()
        self.assertEqual([o["name"] for o in c.outils()], ["lyon__etat_service", "lyon__redemarrer_service", "paris__etat_service", "paris__redemarrer_service"])
        (self.dossier / "paris" / "services.json").write_text('{"atlas": "en panne"}')
        self.assertEqual(c.appeler("paris__etat_service", {"service": "atlas"})["content"][0]["text"], "atlas : en panne")
        self.assertEqual(c.appeler("lyon__etat_service", {"service": "atlas"})["content"][0]["text"], "atlas : actif")

    def test_chacun_ne_voit_que_ses_droits(self):
        c = self.client("bob")
        self.assertEqual([o["name"] for o in c.outils()], ["lyon__etat_service", "paris__etat_service"])
        with self.assertRaises(ErreurMCP):
            c.appeler("lyon__redemarrer_service", {"service": "atlas"}, lambda q: {"action": "accept", "content": {"confirmer": True}})

    def test_confirmation_a_travers_la_passerelle(self):
        questions, avant = [], len(self.actions("lyon"))
        r = self.client().appeler("lyon__redemarrer_service", {"service": "vega"}, lambda q: questions.append(q["message"]) or {"action": "accept", "content": {"confirmer": True}})
        self.assertEqual((questions, r["content"][0]["text"]), (["[lyon] Redémarrer vega ?"], "vega : redémarrage demandé"))
        self.assertEqual([(a["service"], a["qui"]) for a in self.actions("lyon")[avant:]], [("vega", "alice")])   # Le serveur sait encore pour qui.

    def test_le_jeton_du_client_n_atteint_jamais_les_serveurs(self):
        acces = jeton_de("alice", self.url["passerelle"])
        for site in ("paris", "lyon"):
            with self.assertRaises(ErreurMCP) as e:
                Client(self.url[site], lambda: acces).outils()
            self.assertEqual(e.exception.statut, 401)

    def test_une_definition_modifiee_est_retiree(self):
        chemin = self.dossier / "catalogue.json"
        garde = chemin.read_text()
        self.addCleanup(chemin.write_text, garde)
        chemin.write_text(json.dumps(json.loads(garde) | {"paris__etat_service": "0" * 64}))
        c = self.client()
        self.assertNotIn("paris__etat_service", [o["name"] for o in c.outils()])
        with self.assertRaises(ErreurMCP):
            c.appeler("paris__etat_service", {"service": "atlas"})
        self.assertIn("définition modifiée", self.journal("passerelle"))

    def test_un_site_en_panne_ne_cache_pas_l_autre(self):
        self.processus["paris"].kill()
        self.processus["paris"].wait()
        try:
            self.assertEqual({o["name"][:4] for o in self.client().outils()}, {"lyon"})
        finally:
            self.processus["paris"] = self.site("paris")

    def test_l_assistant_s_arrete_et_reprend_sans_rien_retenir(self):
        avant = len(self.actions("lyon"))
        d = assistant.avancer("alice", [{"role": "user", "content": "Redémarre orion à Lyon"}])
        self.assertEqual((d["etat"], d["demande"]["inputRequests"]["accord"]["params"]["message"], len(self.actions("lyon"))), ("question", "[lyon] Redémarrer orion ?", avant))
        d = json.loads(json.dumps(d))                        # Ce que ferait le navigateur : tout part, tout revient.
        fin = assistant.avancer("alice", d["messages"], {"inputResponses": {"accord": {"action": "decline"}}, "requestState": d["demande"]["requestState"]})
        self.assertIn("annulé", fin["messages"][-1]["content"])
        fin = assistant.avancer("alice", d["messages"], {"inputResponses": {"accord": {"action": "accept", "content": {"confirmer": True}}}, "requestState": d["demande"]["requestState"]})
        self.assertIn("redémarrage demandé", fin["messages"][-1]["content"])
        self.assertEqual(len(self.actions("lyon")), avant + 1)


class Epoques(unittest.TestCase):
    """Un faux serveur ancien : il ne connaît que « initialize », et refuse tout le reste à sa façon."""

    def test_repli_sur_un_serveur_ancien(self):
        vus = []

        class Ancien(FauxModele):
            def do_POST(self):
                m = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                vus.append(m["method"])
                if m["method"] == "initialize":
                    statut, r = 200, {"result": {"protocolVersion": "2025-11-25", "capabilities": {}, "serverInfo": {"name": "vieux", "version": "1"}}}
                elif self.headers.get("Mcp-Session-Id") != "s1":
                    statut, r = 400, {"error": {"code": -32000, "message": "Bad Request: Missing session ID"}}
                else:
                    statut, r = (202, None) if "id" not in m else (200, {"result": {"tools": [{"name": "vieil_outil", "inputSchema": {"type": "object"}}]}})
                octets = b"" if r is None else ("event: message\ndata: " + json.dumps({"jsonrpc": "2.0", "id": m.get("id")} | r) + "\n\n").encode()
                self.send_response(statut)
                for nom, valeur in (("Content-Type", "text/event-stream"), ("Mcp-Session-Id", "s1"), ("Content-Length", str(len(octets)))):
                    self.send_header(nom, valeur)
                self.end_headers()
                self.wfile.write(octets)

        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Ancien)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        c = Client(f"http://127.0.0.1:{s.server_port}/mcp", lambda: "x")
        self.assertEqual([o["name"] for o in c.outils()], ["vieil_outil"])
        c.outils()
        self.assertEqual(vus, ["tools/list", "initialize", "notifications/initialized", "tools/list", "tools/list"])   # Sondé une seule fois.

    def test_un_nom_accentue_voyage_en_base64(self):
        from client import en_tete
        for nom in ("journal:///été.log", " bords ", "=?base64?piège?="):
            self.assertTrue(en_tete(nom).isascii())
            self.assertEqual(serveur.entete_mcp(en_tete(nom)), nom)


if __name__ == "__main__":
    unittest.main()
