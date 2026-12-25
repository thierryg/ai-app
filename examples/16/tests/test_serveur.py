"""Contrat commun du serveur MCP. Chaque réponse est validée par le schéma officiel de la révision 2026-07-28."""
import base64
import concurrent.futures
import hashlib
import hmac
import http.client
import json
import os
import pathlib
import shlex
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

import jsonschema

ICI = pathlib.Path(__file__).resolve().parent
SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True, capture_output=True, check=True).stdout)
SCHEMA = json.loads((ICI / "schema-2026-07-28.json").read_text())
P, VERSION = "io.modelcontextprotocol/", "2026-07-28"
RESSOURCE, EMETTEUR = "http://supervision.test/mcp", "http://jetons.test"
SECRET_JETONS, SECRET_ETAT = "secret-des-jetons-de-test", "secret-des-etats-de-test"
TYPES = {"server/discover": "DiscoverResultResponse", "tools/list": "ListToolsResultResponse", "tools/call": "CallToolResultResponse",
         "resources/list": "ListResourcesResultResponse", "resources/read": "ReadResourceResultResponse"}


def conforme(reponse, methode):
    nom = TYPES[methode] if "result" in reponse else "JSONRPCErrorResponse"
    jsonschema.validate(reponse, {"$ref": f"#/$defs/{nom}", "$defs": SCHEMA["$defs"]}, cls=jsonschema.Draft202012Validator)
    return reponse


def b64(octets):
    return base64.urlsafe_b64encode(octets).rstrip(b"=").decode()


def jeton(cle=SECRET_JETONS, alg="HS256", retirer=(), **change):
    charge = {"iss": EMETTEUR, "aud": RESSOURCE, "sub": "alice", "scope": "lire", "exp": time.time() + 60} | change
    texte = b64(json.dumps({"alg": alg, "typ": "JWT"}).encode()) + "." + b64(json.dumps({k: v for k, v in charge.items() if k not in retirer}).encode())
    return texte + "." + ("" if alg == "none" else b64(hmac.new(cle.encode(), texte.encode(), hashlib.sha256).digest()))


def demande(methode, id_=1, version=VERSION, capacites=None, **params):
    return {"jsonrpc": "2.0", "id": id_, "method": methode,
            "params": params | {"_meta": {P + "protocolVersion": version, P + "clientCapabilities": capacites or {}}}}


class Base(unittest.TestCase):
    def setUp(self):
        self.donnees = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.donnees)
        shutil.copytree(ICI.parent / "donnees", self.donnees, dirs_exist_ok=True)
        self.env = {"PATH": os.environ["PATH"], "HOME": "/tmp", "LANG": "C.UTF-8", "DONNEES": str(self.donnees), "SECRET_ETAT": SECRET_ETAT,
                    "SECRET_JETONS": SECRET_JETONS, "RESSOURCE": RESSOURCE, "EMETTEUR": EMETTEUR, "ORIGINES": "http://permis.test"}

    def actions(self):
        f = self.donnees / "actions.jsonl"
        return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


class Stdio(Base):
    def dire(self, *messages, **env):
        """Envoie tout, ferme l'entrée, et vérifie que le serveur s'arrête de lui-même."""
        entree = b"".join((m if isinstance(m, bytes) else json.dumps(m, ensure_ascii=False).encode()) + b"\n" for m in messages)
        r = subprocess.run(COMMANDE, cwd=SOLUTION, input=entree, capture_output=True, env=self.env | env, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        self.audit = [json.loads(x) for x in r.stderr.decode().splitlines() if x.startswith("{")]
        return [json.loads(x) for x in r.stdout.decode().splitlines()]

    def test_se_presenter(self):
        r, = self.dire(demande("server/discover", "d-1"))
        conforme(r, "server/discover")
        self.assertEqual(r["id"], "d-1")
        self.assertEqual(r["result"]["supportedVersions"], [VERSION])
        self.assertLessEqual({"tools", "resources"}, set(r["result"]["capabilities"]))
        self.assertIn(P + "serverInfo", r["result"]["_meta"])

    def test_lire_un_etat(self):
        r, = self.dire(demande("tools/call", 7, name="etat_service", arguments={"service": "orion"}))
        self.assertEqual(conforme(r, "tools/call")["result"]["content"][0]["text"], "orion : arrêté")
        self.assertFalse(r["result"].get("isError", False))

    def test_seuls_les_outils_permis_sont_montres(self):
        r, = self.dire(demande("tools/list"))
        self.assertEqual([o["name"] for o in conforme(r, "tools/list")["result"]["tools"]], ["etat_service"])
        self.assertEqual(r["result"]["cacheScope"], "private")               # La liste dépend de la personne.
        r, = self.dire(demande("tools/list"), DROITS="lire agir")
        self.assertEqual([o["name"] for o in r["result"]["tools"]], ["etat_service", "redemarrer_service"])

    def test_erreur_d_outil_ou_de_protocole(self):
        a, b, c = self.dire(demande("tools/call", 1, name="etat_service", arguments={"service": "../atlas"}),
                            demande("tools/call", 2, name="rm", arguments={}),
                            demande("tools/call", 3, name="etat_service", arguments={"service": "atlas", "force": True}))
        self.assertTrue(conforme(a, "tools/call")["result"]["isError"])      # Le modèle doit pouvoir se corriger…
        self.assertIn("atlas, orion, vega", a["result"]["content"][0]["text"])
        self.assertEqual(conforme(b, "tools/call")["error"]["code"], -32602)  # … mais pas inventer un outil.
        self.assertTrue(c["result"]["isError"])

    def test_ressources(self):
        (self.donnees / "journaux" / "fuite.log").symlink_to("/etc/passwd")
        a, b, c, d = self.dire(demande("resources/list"), demande("resources/read", uri="journal:///orion.log"),
                               demande("resources/read", uri="journal:///../services.json"), demande("resources/read", uri="journal:///fuite.log"))
        self.assertEqual([x["uri"] for x in conforme(a, "resources/list")["result"]["resources"]], ["journal:///atlas.log", "journal:///orion.log"])
        self.assertIn("plein à 100 %", conforme(b, "resources/read")["result"]["contents"][0]["text"])
        for r in (c, d):
            self.assertEqual(conforme(r, "resources/read")["error"]["code"], -32602)

    def test_un_long_journal_est_coupe_au_debut_d_une_ligne(self):
        (self.donnees / "journaux" / "atlas.log").write_text("".join(f"ligne {i} é\n" for i in range(2000)))
        r, = self.dire(demande("resources/read", uri="journal:///atlas.log"))
        texte = r["result"]["contents"][0]["text"]
        self.assertLessEqual(len(texte.encode()), 4000)
        self.assertTrue(texte.startswith("ligne ") and texte.endswith("ligne 1999 é\n"))

    def test_sans_etat_chaque_demande_se_suffit(self):
        """Aucune poignée de main : la première demande peut être n'importe laquelle, et chacune redit sa version."""
        nue = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        a, b, c = self.dire(demande("tools/list"), nue, demande("tools/list", 3))
        self.assertIn("result", a)
        self.assertEqual(conforme(b, "tools/list")["error"]["code"], -32602)
        self.assertIn("result", c)

    def test_version_inconnue_et_client_ancien(self):
        ancien = {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
            "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "ancien", "version": "1"}}}
        a, b = self.dire(demande("tools/list", version="1900-01-01"), ancien)
        jsonschema.validate(a["error"], {"$ref": "#/$defs/UnsupportedProtocolVersionError/properties/error", "$defs": SCHEMA["$defs"]})
        self.assertEqual((a["error"]["code"], a["error"]["data"]), (-32022, {"supported": [VERSION], "requested": "1900-01-01"}))
        self.assertEqual((b["error"]["code"], b["error"]["data"]["requested"]), (-32022, "2025-11-25"))
        self.assertIn(VERSION, b["error"]["message"])                        # Peut-être la seule phrase que l'utilisateur verra.

    def test_messages_malformes(self):
        r = self.dire(b"{pas du json", b"[]", {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 9}},
                      {"jsonrpc": "2.0", "id": None, "method": "tools/list"}, {"id": 4, "method": "tools/list"}, demande("sampling/createMessage", 5), demande("tools/list", 6))
        self.assertEqual([x.get("error", {}).get("code") for x in r], [-32700, -32600, -32600, -32600, -32601, None])   # La notification : aucune réponse.
        self.assertTrue(all("id" not in x or x["id"] is not None for x in r))
        self.assertEqual(r[-1]["id"], 6)

    def test_droit_manquant(self):
        r, = self.dire(demande("tools/call", name="redemarrer_service", arguments={"service": "orion"}, capacites={"elicitation": {}}))
        self.assertIn("agir", conforme(r, "tools/call")["error"]["message"])
        self.assertEqual(self.actions(), [])

    def test_journal_d_audit(self):
        self.dire(demande("tools/call", name="etat_service", arguments={"service": "atlas"}), demande("resources/read", uri="journal:///rien"))
        self.assertEqual([(a["audit"], a["cible"], a["qui"], a["verdict"]) for a in self.audit],
                         [("tools/call", "etat_service", "local", "ok"), ("resources/read", "journal:///rien", "local", "-32602")])


class Http(Base):
    def setUp(self):
        super().setUp()
        self.port = self.lancer()

    def lancer(self, **env):
        limite = time.time() + 20
        while time.time() < limite:
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            chemin = self.donnees / f"audit-{port}"
            journal = open(chemin, "w")
            p = subprocess.Popen([*COMMANDE, "http", str(port)], cwd=SOLUTION, env=self.env | env, stderr=journal, stdin=subprocess.DEVNULL)
            self.addCleanup(journal.close)
            self.addCleanup(p.wait)
            self.addCleanup(p.kill)
            # Quelqu'un répond sur ce port, mais est-ce bien nous ? Une suite voisine a pu le prendre avant notre serveur.
            while time.time() < limite and p.poll() is None:
                if "prêt" in chemin.read_text(encoding="utf-8", errors="replace"):
                    return port
                time.sleep(0.05)
        self.fail("le serveur n'écoute pas")

    def envoyer(self, message=None, entetes=None, jeton_=None, methode="POST", chemin="/mcp", port=None, retirer=()):
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": f"Bearer {jeton_ or jeton()}"}
        corps = message
        if isinstance(message, dict):
            corps, p = json.dumps(message, ensure_ascii=False).encode(), message.get("params", {})
            h |= {"MCP-Protocol-Version": p.get("_meta", {}).get(P + "protocolVersion", VERSION), "Mcp-Method": message["method"]}
            if nom := p.get("name") or p.get("uri"):
                h["Mcp-Name"] = nom
        c = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=10)
        c.request(methode, chemin, corps, {k: v for k, v in (h | (entetes or {})).items() if k not in retirer})
        r = c.getresponse()
        self.entetes, octets = r.headers, r.read()
        c.close()
        objet = json.loads(octets) if octets and "json" in (r.headers["Content-Type"] or "") else None
        if objet and isinstance(message, dict) and message["method"] in TYPES:
            conforme(objet, message["method"])
        return r.status, objet

    def test_un_appel(self):
        statut, r = self.envoyer(demande("tools/call", name="etat_service", arguments={"service": "vega"}))
        self.assertEqual((statut, r["result"]["content"][0]["text"]), (200, "vega : actif"))
        self.assertTrue(self.entetes["Content-Type"].startswith("application/json"))

    def test_en_tetes_et_corps_doivent_concorder(self):
        appel = demande("tools/call", name="etat_service", arguments={"service": "vega"})
        for nom, valeur in (("Mcp-Name", "autre_outil"), ("Mcp-Method", "tools/list"), ("MCP-Protocol-Version", "2025-11-25")):
            for options in ({"entetes": {nom: valeur}}, {"retirer": (nom,)}):
                with self.subTest(nom=nom, **options):
                    statut, r = self.envoyer(appel, **options)
                    self.assertEqual((statut, r["error"]["code"]), (400, -32020))
        self.assertEqual(self.envoyer(appel, {"mcp-name": "etat_service"}, retirer=("Mcp-Name",))[0], 200)   # Le nom d'un en-tête ignore la casse.
        self.assertEqual(self.envoyer(appel, {"Mcp-Name": "  etat_service \t"})[0], 200)                      # Ni les blancs qui l'entourent (RFC 9110).
        encode = "=?base64?" + base64.b64encode(b"etat_service").decode() + "?="
        self.assertEqual(self.envoyer(appel, {"Mcp-Name": encode})[0], 200)

    def test_statuts(self):
        self.assertEqual(self.envoyer(demande("prompts/list"))[0], 404)      # Méthode inconnue : 404 avec un corps JSON-RPC…
        self.assertEqual(self.envoyer(demande("prompts/list"))[1]["error"]["code"], -32601)
        self.assertEqual(self.envoyer(demande("tools/list"), chemin="/")[0], 404)
        self.assertEqual(self.envoyer(methode="GET")[0], 405)                # Un client ancien ouvrirait ici un flux.
        self.assertEqual(self.envoyer(methode="DELETE")[0], 405)
        self.assertEqual(self.envoyer({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {}}), (202, None))
        statut, r = self.envoyer(b"{pas du json")
        self.assertEqual((statut, r["error"]["code"]), (400, -32700))
        statut, r = self.envoyer(demande("tools/list", version="2030-01-01"))
        self.assertEqual((statut, r["error"]["code"]), (400, -32022))
        self.assertEqual(self.envoyer(b"x" * 10, {"Content-Length": str(50 << 20)})[0], 413)

    def test_un_client_ancien_recoit_une_explication(self):
        statut, r = self.envoyer({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
                                 retirer=("MCP-Protocol-Version", "Mcp-Method"))
        self.assertEqual((statut, r["error"]["code"]), (400, -32022))
        self.assertIn(VERSION, r["error"]["message"])
        self.assertIsNone(self.entetes["Mcp-Session-Id"])
        statut, r = self.envoyer(demande("initialize"))                      # Avec les métadonnées récentes : une méthode inconnue parmi d'autres.
        self.assertEqual((statut, r["error"]["code"]), (404, -32601))

    def test_origine(self):
        self.assertEqual(self.envoyer(demande("tools/list"), {"Origin": "http://hostile.test"})[0], 403)
        self.assertEqual(self.envoyer(demande("tools/list"), {"Origin": "http://permis.test"})[0], 200)

    def test_sans_jeton_le_refus_dit_ou_aller(self):
        self.assertEqual(self.envoyer(demande("tools/list"), retirer=("Authorization",)), (401, None))
        defi = self.entetes["WWW-Authenticate"]
        self.assertIn('scope="lire"', defi)
        self.assertNotIn("invalid_token", defi)
        self.assertIn('resource_metadata="http://supervision.test/.well-known/oauth-protected-resource/mcp"', defi)
        statut, r = self.envoyer(methode="GET", chemin="/.well-known/oauth-protected-resource/mcp", retirer=("Authorization",))
        self.assertEqual((statut, r["resource"], r["authorization_servers"]), (200, RESSOURCE, [EMETTEUR]))

    def test_jetons_refuses(self):
        mauvais = {"périmé": jeton(exp=time.time() - 1), "d'un autre service": jeton(aud="http://facturation.test/mcp"), "d'un autre émetteur": jeton(iss="http://ailleurs.test"),
                   "autre clé": jeton("autre-cle"), "sans signature": jeton(alg="none"), "sans fin": jeton(retirer=("exp",)), "illisible": "abc", "vide": "a.b.c"}
        for nom, valeur in mauvais.items():
            with self.subTest(nom):
                self.assertEqual(self.envoyer(demande("tools/list"), jeton_=valeur)[0], 401)
                self.assertIn('error="invalid_token"', self.entetes["WWW-Authenticate"])

    def test_droit_insuffisant(self):
        statut, r = self.envoyer(demande("tools/call", name="redemarrer_service", arguments={"service": "orion"}, capacites={"elicitation": {}}))
        self.assertEqual(statut, 403)
        self.assertIn('error="insufficient_scope"', self.entetes["WWW-Authenticate"])
        self.assertIn('scope="agir lire"', self.entetes["WWW-Authenticate"])
        self.assertEqual(self.actions(), [])

    # ---- La demande en cours d'appel ----

    def redemarrer(self, qui="alice", service="orion", port=None, id_=1, capacites=None, **suite):
        return self.envoyer(demande("tools/call", id_, name="redemarrer_service", arguments={"service": service}, capacites={"elicitation": {}} if capacites is None else capacites, **suite),
                            jeton_=jeton(sub=qui, scope="lire agir"), port=port)

    OUI = {"accord": {"action": "accept", "content": {"confirmer": True}}}

    def test_confirmer_sur_un_autre_serveur(self):
        """L'état voyage avec la demande : la réponse peut arriver sur une autre machine."""
        statut, r = self.redemarrer()
        jsonschema.validate(r["result"], {"$ref": "#/$defs/InputRequiredResult", "$defs": SCHEMA["$defs"]}, cls=jsonschema.Draft202012Validator)
        self.assertEqual((statut, r["result"]["resultType"], self.actions()), (200, "input_required", []))
        question = r["result"]["inputRequests"]["accord"]
        self.assertEqual(question["method"], "elicitation/create")
        self.assertIn("orion", question["params"]["message"])
        statut, r = self.redemarrer(port=self.lancer(), id_=2, inputResponses=self.OUI, requestState=r["result"]["requestState"])
        self.assertEqual((statut, r["result"]["resultType"]), (200, "complete"))
        self.assertEqual([(a["service"], a["qui"]) for a in self.actions()], [("orion", "alice")])

    def test_refus_silence_et_client_incapable(self):
        etat = self.redemarrer()[1]["result"]["requestState"]
        for reponses in ({"accord": {"action": "decline"}}, {"accord": {"action": "accept", "content": {"confirmer": False}}},
                         {"accord": {"action": "accept", "content": {"confirmer": "true"}}}, {}):
            self.assertIn("annulé", self.redemarrer(inputResponses=reponses, requestState=etat)[1]["result"]["content"][0]["text"])
        statut, r = self.redemarrer(capacites={"roots": {}})
        self.assertEqual((statut, r["error"]["code"]), (400, -32021))
        self.assertEqual(r["error"]["data"], {"requiredCapabilities": {"elicitation": {}}})
        self.assertEqual(self.actions(), [])

    def test_etat_vole_detourne_falsifie_ou_perime(self):
        etat = self.redemarrer()[1]["result"]["requestState"]
        self.assertEqual(self.redemarrer(qui="bob", inputResponses=self.OUI, requestState=etat)[1]["error"]["code"], -32602)
        self.assertEqual(self.redemarrer(service="vega", inputResponses=self.OUI, requestState=etat)[1]["error"]["code"], -32602)
        for faux in (("A" if etat[0] != "A" else "B") + etat[1:], jeton(SECRET_ETAT, "none"), jeton(), "", 12):
            self.assertEqual(self.redemarrer(inputResponses=self.OUI, requestState=faux)[1]["error"]["code"], -32602)
        court = self.lancer(DUREE_ETAT="0.2")
        etat = self.redemarrer(port=court)[1]["result"]["requestState"]
        time.sleep(0.5)
        self.assertEqual(self.redemarrer(port=court, inputResponses=self.OUI, requestState=etat)[1]["error"]["code"], -32602)
        self.assertEqual(self.actions(), [])

    def test_rejouer_ne_redemarre_pas_deux_fois(self):
        etat = self.redemarrer()[1]["result"]["requestState"]
        with concurrent.futures.ThreadPoolExecutor(8) as groupe:
            codes = [f.result().returncode for f in [groupe.submit(self.rejouer, etat) for _ in range(8)]]
        self.assertEqual((codes, len(self.actions())), ([0] * 8, 1))

    def rejouer(self, etat):
        """Un client séparé, pour ne pas partager self.entetes entre les fils."""
        corps = json.dumps(demande("tools/call", name="redemarrer_service", arguments={"service": "orion"}, capacites={"elicitation": {}}, inputResponses=self.OUI, requestState=etat))
        return subprocess.run(["curl", "-sf", f"http://127.0.0.1:{self.port}/mcp", "-H", f"Authorization: Bearer {jeton(scope='lire agir')}", "-H", "Content-Type: application/json",
                               "-H", f"MCP-Protocol-Version: {VERSION}", "-H", "Mcp-Method: tools/call", "-H", "Mcp-Name: redemarrer_service", "-d", corps], capture_output=True)

    def test_un_client_lent_ne_bloque_pas_les_autres(self):
        lents = [socket.create_connection(("127.0.0.1", self.port)) for _ in range(5)]
        for s in lents:
            s.sendall(b"POST /mcp HTTP/1.1\r\nHost: x\r\n")
        debut = time.time()
        self.assertEqual(self.envoyer(demande("tools/list"))[0], 200)
        self.assertLess(time.time() - debut, 3)
        for s in lents:
            s.close()


if __name__ == "__main__":
    unittest.main()
