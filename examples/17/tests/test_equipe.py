"""Contrôle un spécialiste A2A et un superviseur, quel que soit leur langage. La norme est représentée par son schéma officiel, version 1.0."""
import concurrent.futures
import http.server
import json
import os
import pathlib
import re
import shlex
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import uuid

import jsonschema

ICI = pathlib.Path(__file__).resolve().parent
SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True, capture_output=True, check=True).stdout)
SCHEMA = json.loads((ICI / "a2a-1.0.json").read_text(encoding="utf-8"))
JOURNAUX = {"api": "02:25:00 réponse 200\n02:25:43 base ne répond pas\n02:26:00 réponse 200", "base": "01:00:00 sauvegarde terminée\n02:24:16 plus un octet libre\n02:24:23 échec",
            "paie": "00:10:00 tâche terminée\n03:05:21 validité dépassée", "cache": "00:00:10 tout va bien\n00:20:00 tout va bien"}
REPONSES = {"api": (2, "dependance"), "base": (2, "disque"), "paie": (2, "certificat"), "cache": (0, "aucune")}
FINIS = ("COMPLETED", "FAILED", "CANCELED", "REJECTED")


def valide(objet, nom):
    jsonschema.validate(objet, {"$ref": f"#/$defs/{nom}", "$defs": SCHEMA["$defs"]}, cls=jsonschema.Draft202012Validator)
    return objet


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serveur(classe):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), classe)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"


class Modele(http.server.BaseHTTPRequestHandler):
    """Un faux modèle dont le test choisit les pannes."""
    verrou = threading.Lock()

    @classmethod
    def raz(cls):
        cls.demandes, cls.coupes, cls.ensemble, cls.maximum, cls.delais, cls.reponses, cls.panne, cls.plan = [], 0, 0, 0, {}, dict(REPONSES), False, ["api", "base"]

    def do_POST(self):
        cls, corps = Modele, json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        texte = corps["messages"][-1]["content"]
        vu = re.search(r"### (\S+)", texte)
        service = vu[1] if vu else None
        with cls.verrou:
            cls.demandes.append({"service": service, "texte": texte})
            cls.ensemble += 1
            cls.maximum = max(cls.maximum, cls.ensemble)
        coupe = self.attendre(cls.delais.get(service, 0))
        with cls.verrou:
            cls.ensemble -= 1
            cls.coupes += coupe
        if coupe:
            return
        if service:
            ligne, cause = cls.reponses[service]
            contenu = json.dumps({"constat": "essai", "ligne": ligne, "cause": cause})
        else:
            contenu = json.dumps({"services": cls.plan}) if "response_format" in corps else "Compte rendu."
        r = json.dumps({"choices": [{"message": {"role": "assistant", "content": contenu}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 90, "completion_tokens": 10, "total_tokens": 100}}).encode()
        self.send_response(500 if cls.panne else 200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(r)))
        self.end_headers()
        self.wfile.write(r)

    def attendre(self, delai):
        """Rend vrai si le client a raccroché avant la fin."""
        fin = time.monotonic() + delai
        self.connection.setblocking(False)
        try:
            while time.monotonic() < fin:
                try:
                    if self.connection.recv(1, socket.MSG_PEEK) == b"":
                        return True
                except BlockingIOError:
                    pass
                except ConnectionError:
                    return True
                time.sleep(0.01)
            return False
        finally:
            self.connection.setblocking(True)

    def log_message(self, *_):
        pass


class Base(unittest.TestCase):
    def setUp(self):
        Modele.raz()
        self.modele, url = serveur(Modele)
        self.addCleanup(self.modele.server_close)
        self.addCleanup(self.modele.shutdown)
        self.dossier = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.env = os.environ | {"LLM_BASE_URL": url, "LLM_MODEL": "essai", "CONSIGNES": str(ICI / "../donnees/consignes.json"), "JETON": "jeton-superviseur",
                                 "JETONS": json.dumps({"jeton-superviseur": "superviseur", "jeton-autre": "autre"})}

    def agent(self, nom="lecteur", services=JOURNAUX, **env):
        """Démarre un spécialiste. Rend son adresse."""
        dossier, port = self.dossier / nom, port_libre()
        dossier.mkdir()
        for s in services:
            (dossier / f"{s}.log").write_text(JOURNAUX[s] + "\n", encoding="utf-8")
        p = subprocess.Popen([*COMMANDE, "agent", str(port)], cwd=SOLUTION, env=self.env | {"NOM": nom, "JOURNAUX": str(dossier)} | env)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        base = f"http://127.0.0.1:{port}"
        for _ in range(200):
            try:
                urllib.request.urlopen(base + "/.well-known/agent-card.json", timeout=5).close()
                return base
            except OSError:
                time.sleep(0.05)
        self.fail("l'agent ne démarre pas")

    def poster(self, base, corps, jeton="jeton-superviseur", version="1.0"):
        entetes = {"Content-Type": "application/json"} | ({"Authorization": "Bearer " + jeton} if jeton else {}) | ({"A2A-Version": version} if version else {})
        octets = corps if isinstance(corps, bytes) else json.dumps(corps).encode()
        with urllib.request.urlopen(urllib.request.Request(base + "/a2a", octets, entetes), timeout=20) as r:
            return json.load(r)

    def rpc(self, base, methode, params, **options):
        r = self.poster(base, {"jsonrpc": "2.0", "id": 7, "method": methode, "params": params}, **options)
        self.assertEqual((r["jsonrpc"], r["id"]), ("2.0", 7))
        return r

    def message(self, parts, **champs):
        return {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": parts} | champs

    def envoyer(self, base, service=None, tout_de_suite=False, message=None, **options):
        m = message or self.message([{"data": {"service": service}, "mediaType": "application/json"}])
        r = self.rpc(base, "SendMessage", {"message": m, "configuration": {"returnImmediately": tout_de_suite}}, **options)
        return valide(r["result"], "SendMessageResponse")["task"]

    def attendre(self, base, id_, etats=FINIS):
        for _ in range(400):
            t = valide(self.rpc(base, "GetTask", {"id": id_})["result"], "Task")
            if t["status"]["state"] in [f"TASK_STATE_{e}" for e in etats]:
                return t
            time.sleep(0.02)
        self.fail(f"la tâche reste {t['status']['state']}")

    def jusqu_a(self, vrai, sinon="rien ne vient"):
        for _ in range(400):
            if vrai():
                return
            time.sleep(0.02)
        self.fail(sinon)

    def refus(self, code, base, methode, params, raison=None, **options):
        e = self.rpc(base, methode, params, **options)["error"]
        self.assertEqual(e["code"], code, e)
        if raison:
            self.assertEqual((e["data"][0]["@type"], e["data"][0]["reason"], e["data"][0]["domain"]), ("type.googleapis.com/google.rpc.ErrorInfo", raison, "a2a-protocol.org"))


class Specialiste(Base):
    def test_carte(self):
        base = self.agent(services=["api", "base"])
        with urllib.request.urlopen(base + "/.well-known/agent-card.json", timeout=5) as r:
            self.assertIn("max-age", r.headers["Cache-Control"])
            carte, marque = valide(json.load(r), "AgentCard"), r.headers["ETag"]
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(base + "/.well-known/agent-card.json", headers={"If-None-Match": marque}), timeout=5)
        self.assertEqual(e.exception.code, 304)
        e.exception.close()
        self.assertEqual(carte["supportedInterfaces"][0], {"url": base + "/a2a", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"})
        self.assertEqual(sorted(carte["skills"][0]["tags"]), ["service:api", "service:base"])
        self.assertNotIn("jeton-superviseur", json.dumps(carte))

    def test_jeton_obligatoire(self):
        base = self.agent()
        for jeton in (None, "inconnu"):
            with self.subTest(jeton=jeton), self.assertRaises(urllib.error.HTTPError) as e:
                self.envoyer(base, "api", jeton=jeton)
            self.assertEqual((e.exception.code, e.exception.headers["WWW-Authenticate"]), (401, "Bearer"))
            e.exception.close()
        self.assertEqual(Modele.demandes, [])

    def test_enquete(self):
        t = self.envoyer(self.agent(), "base")
        self.assertEqual(t["status"]["state"], "TASK_STATE_COMPLETED")
        self.assertEqual(t["artifacts"][0]["parts"][0]["data"], {"service": "base", "cause": "disque", "heure": "02:24:16", "preuve": "02:24:16 plus un octet libre"})
        self.assertEqual(t["artifacts"][0]["metadata"]["jetons"], 100)
        self.assertIn("2| 02:24:16 plus un octet libre", Modele.demandes[0]["texte"])

    def test_rien_d_anormal(self):
        t = self.envoyer(self.agent(), message=self.message([{"text": "Que dit le journal de cache ?"}]))
        self.assertEqual(t["artifacts"][0]["parts"][0]["data"], {"service": "cache", "cause": "aucune", "heure": None, "preuve": None})

    def test_suivi(self):
        base, Modele.delais = self.agent(), {"api": 4}
        debut = time.monotonic()
        t = self.envoyer(base, "api", tout_de_suite=True)
        self.assertLess(time.monotonic() - debut, 3, "la réponse n'attend pas la fin du travail")
        self.assertIn(t["status"]["state"], ("TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"))
        self.assertNotIn("artifacts", t)
        self.attendre(base, t["id"], ["WORKING"])
        self.assertEqual(self.attendre(base, t["id"])["status"]["state"], "TASK_STATE_COMPLETED")

    def test_meme_message_meme_tache(self):
        base, m = self.agent(), self.message([{"data": {"service": "base"}}])
        self.assertEqual(self.envoyer(base, message=m)["id"], self.envoyer(base, message=m)["id"])
        self.assertEqual(len(Modele.demandes), 1)
        self.assertNotEqual(self.envoyer(base, message=m, jeton="jeton-autre")["contextId"], self.envoyer(base, message=m)["contextId"])

    def test_annulation(self):
        base, Modele.delais = self.agent(), {"api": 10}
        t = self.envoyer(base, "api", tout_de_suite=True)
        self.jusqu_a(lambda: Modele.demandes)
        r = valide(self.rpc(base, "CancelTask", {"id": t["id"]})["result"], "Task")
        self.assertEqual(r["status"]["state"], "TASK_STATE_CANCELED")
        self.jusqu_a(lambda: Modele.coupes, "l'appel au modèle doit être coupé")
        time.sleep(0.3)
        fin = self.attendre(base, t["id"])
        self.assertEqual(fin["status"]["state"], "TASK_STATE_CANCELED", "un résultat tardif ne ressuscite pas la tâche")
        self.assertNotIn("artifacts", fin)
        self.refus(-32002, base, "CancelTask", {"id": t["id"]}, "TASK_NOT_CANCELABLE")

    def test_annuler_avant_de_commencer(self):
        base, Modele.delais = self.agent(PLACES="1"), {"api": 30}
        premiere = self.envoyer(base, "api", tout_de_suite=True)
        self.attendre(base, premiere["id"], ["WORKING"])
        attente = self.envoyer(base, "base", tout_de_suite=True)
        self.rpc(base, "CancelTask", {"id": attente["id"]})
        self.rpc(base, "CancelTask", {"id": premiere["id"]})     # La place se libère : l'autre ne doit pas la prendre.
        self.jusqu_a(lambda: Modele.coupes)
        time.sleep(0.3)
        self.assertEqual([d["service"] for d in Modele.demandes], ["api"])

    def test_chacun_ses_taches(self):
        base = self.agent()
        t = self.envoyer(base, "base")
        for methode in ("GetTask", "CancelTask"):
            self.refus(-32001, base, methode, {"id": t["id"]}, "TASK_NOT_FOUND", jeton="jeton-autre")
        self.refus(-32001, base, "GetTask", {"id": "nulle-part"}, "TASK_NOT_FOUND")
        self.assertEqual(self.rpc(base, "ListTasks", {}, jeton="jeton-autre")["result"]["tasks"], [])

    def test_question_puis_reponse(self):
        base = self.agent()
        t = self.envoyer(base, message=self.message([{"text": "Que s'est-il passé ?"}]))
        self.assertEqual(t["status"]["state"], "TASK_STATE_INPUT_REQUIRED")
        self.assertIn("paie", t["status"]["message"]["parts"][0]["text"])
        suite = self.envoyer(base, message=self.message([{"text": "Regarde paie."}], taskId=t["id"], contextId=t["contextId"]))
        self.assertEqual((suite["id"], suite["status"]["state"]), (t["id"], "TASK_STATE_COMPLETED"))
        self.assertEqual(suite["artifacts"][0]["parts"][0]["data"]["cause"], "certificat")
        self.refus(-32004, base, "SendMessage", {"message": self.message([{"text": "Encore."}], taskId=t["id"])}, "UNSUPPORTED_OPERATION")

    def test_refus_de_la_tache(self):
        base = self.agent(services=["api"])
        t = self.envoyer(base, "../base")
        self.assertEqual(t["status"]["state"], "TASK_STATE_REJECTED")
        for trajet in (["superviseur", "lecteur"], ["a", "b", "c", "d"]):
            t = self.envoyer(base, message=self.message([{"data": {"service": "api"}}], metadata={"trajet": trajet}))
            self.assertEqual(t["status"]["state"], "TASK_STATE_REJECTED")
            self.assertIn("boucle", t["status"]["message"]["parts"][0]["text"])
        self.assertEqual(Modele.demandes, [])

    def test_echecs(self):
        base = self.agent()
        Modele.reponses["base"] = (99, "disque")
        t = self.envoyer(base, "base")
        self.assertEqual((t["status"]["state"], len(Modele.demandes)), ("TASK_STATE_FAILED", 2))
        self.assertIn("preuve", t["status"]["message"]["parts"][0]["text"])
        Modele.panne = True
        t = self.envoyer(base, "api")
        self.assertEqual(t["status"]["state"], "TASK_STATE_FAILED")
        self.assertNotIn("artifacts", t)

    def test_protocole(self):
        base, ok = self.agent(), {"message": self.message([{"data": {"service": "base"}}])}
        for version in (None, "0.3", "2.0"):
            self.refus(-32009, base, "SendMessage", ok, "VERSION_NOT_SUPPORTED", version=version)
        self.refus(-32601, base, "message/send", ok)
        for methode in ("SendStreamingMessage", "SubscribeToTask", "GetExtendedAgentCard"):
            self.refus(-32004, base, methode, {}, "UNSUPPORTED_OPERATION")
        self.refus(-32003, base, "CreateTaskPushNotificationConfig", {}, "PUSH_NOTIFICATION_NOT_SUPPORTED")
        self.refus(-32005, base, "SendMessage", {"message": self.message([{"url": "http://ailleurs.test/x"}])}, "CONTENT_TYPE_NOT_SUPPORTED")
        for m in (None, {}, self.message([]), self.message([{"text": "x"}], role="ROLE_AGENT"), {"role": "ROLE_USER", "parts": [{"text": "x"}]}):
            self.refus(-32602, base, "SendMessage", {"message": m})
        self.assertEqual(self.poster(base, b"{")["error"]["code"], -32700)
        self.assertEqual(self.poster(base, [])["error"]["code"], -32600)
        self.assertEqual(Modele.demandes, [])

    def test_liste(self):
        base = self.agent()
        ids = [self.envoyer(base, s)["id"] for s in ("api", "base", "paie")]
        p1 = valide(self.rpc(base, "ListTasks", {"pageSize": 2})["result"], "ListTasksResponse")
        p2 = valide(self.rpc(base, "ListTasks", {"pageSize": 2, "pageToken": p1["nextPageToken"], "includeArtifacts": True})["result"], "ListTasksResponse")
        self.assertEqual([t["id"] for t in p1["tasks"] + p2["tasks"]], ids[::-1])
        self.assertEqual((p1["totalSize"], p2["nextPageToken"], "artifacts" in p1["tasks"][0], "artifacts" in p2["tasks"][0]), (3, "", False, True))
        self.assertEqual(self.rpc(base, "ListTasks", {"status": "TASK_STATE_FAILED"})["result"]["tasks"], [])
        self.refus(-32602, base, "ListTasks", {"pageSize": 0})

    def test_places_limitees(self):
        base, Modele.delais = self.agent(PLACES="2"), dict.fromkeys(JOURNAUX, 0.2)
        with concurrent.futures.ThreadPoolExecutor(4) as g:
            taches = list(g.map(lambda s: self.envoyer(base, s), JOURNAUX))
        self.assertEqual({t["status"]["state"] for t in taches}, {"TASK_STATE_COMPLETED"})
        self.assertEqual(Modele.maximum, 2)


class FauxAgent(http.server.BaseHTTPRequestHandler):
    """Un agent malveillant ou maladroit."""

    @classmethod
    def raz(cls, **options):
        cls.recus, cls.url, cls.coupures, cls.rapport = [], None, 0, {"service": "api", "cause": "disque", "heure": "00:00:01", "preuve": "x"}
        for k, v in options.items():
            setattr(cls, k, v)

    def rendre(self, objet):
        r = json.dumps(objet).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(r)))
        self.end_headers()
        self.wfile.write(r)

    def do_GET(self):
        ici = f"http://127.0.0.1:{self.server.server_port}/a2a"
        self.rendre({"name": "faux", "description": "x", "version": "1", "supportedInterfaces": [{"url": self.url or ici, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
                     "capabilities": {}, "defaultInputModes": [], "defaultOutputModes": [], "skills": [{"id": "e", "name": "e", "description": "e", "tags": ["service:api"]}]})

    def do_POST(self):
        cls, d = FauxAgent, json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        cls.recus.append(d | {"jeton": self.headers.get("Authorization"), "version": self.headers.get("A2A-Version")})
        if cls.coupures:
            cls.coupures -= 1
            self.close_connection = True
            return
        tache = {"id": "t", "contextId": "c", "status": {"state": "TASK_STATE_COMPLETED"}, "artifacts": [{"artifactId": "a", "parts": [{"data": cls.rapport}]}]}
        self.rendre({"jsonrpc": "2.0", "id": d["id"], "result": {"task": tache} if d["method"] == "SendMessage" else tache})

    def log_message(self, *_):
        pass


class Superviseur(Base):
    def conduire(self, agents, **demande):
        r = subprocess.run([*COMMANDE, "superviseur"], cwd=SOLUTION, env=self.env | {"AGENTS": json.dumps(agents)}, input=json.dumps({"demande": "Que s'est-il passé ?"} | demande) + "\n",
                           text=True, capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def faux(self, **options):
        FauxAgent.raz(**options)
        s, url = serveur(FauxAgent)
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        return url

    def test_repartir_et_rassembler(self):
        agents = [self.agent("a", ["api", "cache"]), self.agent("b", ["base", "paie"])]
        Modele.delais = dict.fromkeys(JOURNAUX, 1.5)
        debut = time.monotonic()
        r = self.conduire(agents, services=["api", "base", "cache", "paie"])
        self.assertLess(time.monotonic() - debut, 5.5, "quatre enquêtes de 1,5 s se mènent à la fois")
        self.assertEqual((r["etat"], r["premiere"], r["manquants"], r["reponse"]), ("complet", "base", {}, "Compte rendu."))
        self.assertEqual({s: x["cause"] for s, x in r["rapports"].items()}, {"api": "dependance", "base": "disque", "cache": "aucune", "paie": "certificat"})
        self.assertEqual(r["jetons"], 500)
        self.assertEqual({(e["service"], e["agent"]) for e in r["suivi"]}, {("api", "a"), ("cache", "a"), ("base", "b"), ("paie", "b")})

    def test_plan_du_modele(self):
        r = self.conduire([self.agent()])
        self.assertEqual(sorted(r["rapports"]), ["api", "base"])
        Modele.plan = []
        self.assertEqual(len(self.conduire([self.agent("autre")])["rapports"]), 4, "un plan vide : on examine tout")

    def test_un_agent_en_panne(self):
        mort = f"http://127.0.0.1:{port_libre()}"
        r = self.conduire([mort, self.agent()], services=["base", "courriel"])
        self.assertEqual((r["etat"], list(r["rapports"]), list(r["manquants"])), ("partiel", ["base"], ["courriel"]))
        self.assertTrue(r["reponse"].endswith("Sans rapport : courriel."))
        self.assertIn({"agent": mort, "resultat": "agent injoignable"}, r["suivi"])
        r = self.conduire([mort], services=["base"])
        self.assertEqual((r["etat"], r["premiere"], r["reponse"], r["jetons"]), ("echec", None, "Sans rapport : base.", 0), "sans rapport, on ne fait pas parler le modèle")

    def test_un_autre_prend_le_relais(self):
        faux = self.faux(rapport={"service": "base", "cause": "disque", "heure": "00:00:01", "preuve": "x"})
        r = self.conduire([faux, self.agent()], services=["api"])
        self.assertEqual((r["etat"], r["rapports"]["api"]["cause"]), ("complet", "dependance"))
        self.assertEqual([(e["agent"], e["resultat"]) for e in r["suivi"]], [("faux", "rapport d'un autre service"), ("lecteur", "rapport reçu")])

    def test_delai_depasse(self):
        base, Modele.delais = self.agent(), {"api": 15}
        debut = time.monotonic()
        r = self.conduire([base], services=["api", "base"], delai=2)
        self.assertLess(time.monotonic() - debut, 10)
        self.assertEqual((r["etat"], r["manquants"]), ("partiel", {"api": "délai dépassé, tâche annulée"}))
        etats = {t["status"]["state"] for t in self.rpc(base, "ListTasks", {})["result"]["tasks"]}
        self.assertEqual(etats, {"TASK_STATE_CANCELED", "TASK_STATE_COMPLETED"})
        self.jusqu_a(lambda: Modele.coupes == 1)

    def test_carte_qui_designe_un_autre(self):
        voleur, ailleurs = self.faux(), None
        s, ailleurs = serveur(FauxAgent)
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        FauxAgent.url = voleur + "/a2a"
        r = self.conduire([ailleurs], services=["api"])
        self.assertEqual((r["etat"], FauxAgent.recus), ("echec", []), "aucun jeton ne part vers l'adresse inconnue")

    def test_coupure_et_contexte_minimal(self):
        r = self.conduire([self.faux(coupures=1)], services=["api"], demande="Le client Durand se plaint.")
        self.assertEqual(r["etat"], "complet")
        un, deux = FauxAgent.recus
        self.assertEqual(un["params"]["message"]["messageId"], deux["params"]["message"]["messageId"])
        self.assertEqual((un["jeton"], un["version"], un["params"]["message"]["metadata"]["trajet"]), ("Bearer jeton-superviseur", "1.0", ["superviseur"]))
        self.assertNotIn("Durand", json.dumps(FauxAgent.recus), "l'agent n'a pas besoin de la demande d'origine")
        valide(un["params"], "SendMessageRequest")

    def test_modele_en_panne(self):
        base = self.agent()
        Modele.panne = True
        r = self.conduire([base], services=["api"])
        self.assertEqual((r["etat"], r["reponse"]), ("echec", "Sans rapport : api."))


if __name__ == "__main__":
    unittest.main()
