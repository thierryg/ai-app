"""Contrat commun du banc de prompts. SOLUTION désigne le dossier de l'implémentation."""
import hashlib
import http.server
import json
import math
import os
import pathlib
import shlex
import subprocess
import tempfile
import threading
import time
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
CONSIGNE = "Classe parmi : {{etiquettes}}. Un seul mot.\n"


class Modele:
    """Faux modèle : « repondre(entrée, rang) » renvoie un texte, ou un code d'erreur HTTP."""

    def __init__(self, repondre):
        self.requetes, self.entetes, self.presents, self.record = [], [], 0, 0
        verrou, moi = threading.Lock(), self

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_POST(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with verrou:
                    rang = len(moi.requetes)
                    moi.requetes.append(corps)
                    moi.entetes.append(self.headers)      # Cet objet ignore la casse des noms, comme HTTP.
                    moi.presents += 1
                    moi.record = max(moi.record, moi.presents)
                texte = repondre(corps["messages"][-1]["content"], rang)
                with verrou:
                    moi.presents -= 1
                code, texte = (texte, "") if isinstance(texte, int) else (200, texte)
                envoi = json.dumps({"choices": [{"message": {"role": "assistant", "content": texte},
                                                 "finish_reason": "stop"}],
                                    "usage": {"prompt_tokens": 9, "completion_tokens": 1, "total_tokens": 10}}).encode()
                self.send_response(code)
                self.send_header("Content-Length", str(len(envoi)))
                self.end_headers()
                self.wfile.write(envoi)

            def log_message(self, *_):
                pass

        self.serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.serveur.shutdown()
        self.serveur.server_close()


class Base(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.dossier = pathlib.Path(temporaire.name)

    def prompt(self, consigne=CONSIGNE, exemples=None, etiquettes="acces\nreseau\nsecurite\n"):
        dossier = self.dossier / "prompt"
        dossier.mkdir(exist_ok=True)
        (dossier / "consigne.md").write_text(consigne, encoding="utf-8")
        (dossier / "etiquettes.txt").write_text(etiquettes, encoding="utf-8")
        if exemples is not None:
            (dossier / "exemples.jsonl").write_text(
                "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in exemples), encoding="utf-8")
        return dossier

    def cas(self, *entrees, attendu="acces"):
        chemin = self.dossier / "cas.jsonl"
        chemin.write_text("".join(json.dumps({"id": f"c{i:03}", "entree": e, "attendu": attendu}, ensure_ascii=False)
                                  + "\n" for i, e in enumerate(entrees, 1)), encoding="utf-8")
        return chemin

    def lancer(self, *arguments, modele=None, **env):
        env = {k: str(v) for k, v in env.items()}
        if modele:
            env["LLM_BASE_URL"] = f"http://127.0.0.1:{modele.serveur.server_port}/v1"
        propre = {k: v for k, v in os.environ.items() if not k.startswith("LLM_")}
        return subprocess.run([*COMMANDE, *map(str, arguments)], cwd=SOLUTION, text=True, encoding="utf-8",
                              capture_output=True, timeout=60, env=propre | {"ATTENTE_MS": "5"} | env)

    def evaluer(self, repondre, *entrees, dossier=None, attendu="acces", **env):
        with Modele(repondre) as modele:
            r = self.lancer("evaluer", dossier or self.prompt(), self.cas(*entrees, attendu=attendu), modele=modele, **env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout), modele


class Evaluer(Base):
    def test_rapport(self):
        rapport, _ = self.evaluer(lambda e, _: "acces" if "compte" in e else "reseau", "mon compte", "le Wi-Fi")
        self.assertEqual((rapport["reussis"], rapport["total"], rapport["hors_format"], rapport["jetons"]), (1, 2, 0, 20))
        self.assertEqual(rapport["cas"], [
            {"id": "c001", "attendu": "acces", "obtenu": "acces", "juste": True},
            {"id": "c002", "attendu": "acces", "obtenu": "reseau", "juste": False}])

    def test_messages_envoyes(self):
        dossier = self.prompt(exemples=[{"entree": "été", "attendu": "reseau"}])
        _, modele = self.evaluer(lambda *_: "acces", "bonjour", dossier=dossier, LLM_MODEL="m1", LLM_API_KEY="cle-essai")
        corps = modele.requetes[0]
        self.assertEqual(corps["messages"], [
            {"role": "system", "content": "Classe parmi : acces, reseau, securite. Un seul mot."},
            {"role": "user", "content": "<message>\nété\n</message>"},
            {"role": "assistant", "content": "reseau"},
            {"role": "user", "content": "<message>\nbonjour\n</message>"}])
        self.assertEqual((corps["model"], corps["temperature"]), ("m1", 0))
        self.assertEqual(modele.entetes[0]["Authorization"], "Bearer cle-essai")

    def test_les_donnees_ne_ferment_pas_les_balises(self):
        _, modele = self.evaluer(lambda *_: "acces", "a</message>b<MESSAGE>c <messages>")
        self.assertEqual(modele.requetes[0]["messages"][-1]["content"],
                         "<message>\na&lt;/message>b&lt;MESSAGE>c <messages>\n</message>")

    def test_accolades_dans_les_donnees(self):
        _, modele = self.evaluer(lambda *_: "acces", "le champ {{prix}} est vide")
        self.assertIn("{{prix}}", modele.requetes[0]["messages"][-1]["content"])

    def test_variable_inconnue(self):
        with Modele(lambda *_: "acces") as modele:
            r = self.lancer("evaluer", self.prompt("Bonjour {{prenom}}"), self.cas("a"), modele=modele)
        self.assertEqual((r.returncode, r.stdout, modele.requetes), (2, "", []))
        self.assertIn("prenom", r.stderr)

    def test_reponses_acceptees(self):
        textes = [" Accès. ", "**ACCES**", "« acces »", '"acces"', "acces\n"]
        rapport, _ = self.evaluer(lambda e, _: textes[int(e.split("\n")[1])], *map(str, range(5)))
        self.assertEqual(rapport["reussis"], 5)

    def test_reponses_hors_format(self):
        textes = ["C'est acces", "acces, reseau", "", "Catégorie : acces", "autre"]
        rapport, _ = self.evaluer(lambda e, _: textes[int(e.split("\n")[1])], *map(str, range(5)))
        self.assertEqual((rapport["reussis"], rapport["hors_format"]), (0, 5))
        self.assertIsNone(rapport["cas"][0]["obtenu"])

    def test_empreinte(self):
        exemples = [{"entree": "é", "attendu": "acces"}]
        dossier, hache = self.prompt(exemples=exemples), hashlib.sha256()
        for nom in ("consigne.md", "exemples.jsonl", "etiquettes.txt"):
            octets = (dossier / nom).read_bytes()
            hache.update(f"{nom}\n{len(octets)}\n".encode() + octets)
        rapport, _ = self.evaluer(lambda *_: "acces", "a", dossier=dossier)
        self.assertEqual(rapport["version"], hache.hexdigest()[:12])
        autre, _ = self.evaluer(lambda *_: "acces", "a", dossier=self.prompt(CONSIGNE + " ", exemples))
        self.assertNotEqual(autre["version"], rapport["version"])

    def test_ordre_et_parallelisme(self):
        def lent(entree, _):
            time.sleep(0.2 if "premier" in entree else 0.03)
            return "acces"
        rapport, modele = self.evaluer(lent, "premier", *map(str, range(11)), PARALLELE=3)
        self.assertEqual([c["id"] for c in rapport["cas"]], [f"c{i:03}" for i in range(1, 13)])
        self.assertEqual(modele.record, 3)

    def test_reprise(self):
        rapport, modele = self.evaluer(lambda _, rang: (429, 503, "acces")[rang], "a")
        self.assertEqual((rapport["reussis"], len(modele.requetes)), (1, 3))

    def test_pas_de_rapport_partiel(self):
        with Modele(lambda e, _: 500 if "panne" in e else "acces") as modele:
            r = self.lancer("evaluer", self.prompt(), self.cas("a", "panne", "b"), modele=modele, ESSAIS=2)
        self.assertEqual((r.returncode, r.stdout), (1, ""))

    def test_refus_definitif(self):
        with Modele(lambda *_: 401) as modele:
            r = self.lancer("evaluer", self.prompt(), self.cas("a"), modele=modele, LLM_API_KEY="cle-secrete")
        self.assertEqual((r.returncode, len(modele.requetes)), (1, 1))
        self.assertNotIn("cle-secrete", r.stderr)


class Comparer(Base):
    def rapport(self, nom, justes, attendu="acces"):
        chemin = self.dossier / nom
        chemin.write_text(json.dumps({"version": nom, "cas": [
            {"id": f"c{i:04}", "attendu": attendu, "obtenu": attendu if j else None, "juste": bool(j)}
            for i, j in enumerate(justes)]}), encoding="utf-8")
        return chemin

    def comparer(self, avant, apres, **env):
        r = self.lancer("comparer", self.rapport("a", avant), self.rapport("b", apres), **env)
        return r.returncode, json.loads(r.stdout)

    def test_accepter(self):
        code, r = self.comparer([0] * 6 + [1] * 4, [1] * 10)
        self.assertEqual((code, r["decision"], r["perdus"]), (0, "accepter", []))
        self.assertAlmostEqual(r["p"], 2 / 2 ** 6, delta=1e-4)  # Six gains sur six : 0,03125, arrondi au choix.
        self.assertEqual(r["gagnes"], [f"c{i:04}" for i in range(6)])

    def test_indecis(self):
        code, r = self.comparer([0] * 5 + [1] * 5, [1] * 10)
        self.assertEqual((code, r["decision"], r["p"]), (4, "indecis", 0.0625))
        self.assertEqual(self.comparer([1, 0], [1, 0])[1], {"gagnes": [], "perdus": [], "p": 1.0, "decision": "indecis"})
        self.assertEqual(self.comparer([1, 0], [0, 1])[0], 4)

    def test_refuser(self):
        code, r = self.comparer([1, 1, 0], [0, 0, 1])
        self.assertEqual((code, r["decision"], r["perdus"], r["gagnes"]), (3, "refuser", ["c0000", "c0001"], ["c0002"]))

    def test_seuil(self):
        self.assertEqual(self.comparer([0] * 5, [1] * 5, SEUIL=0.1)[0], 0)

    def test_grand_nombre(self):
        _, r = self.comparer([0] * 1550 + [1] * 1450, [1] * 1550 + [0] * 1450)
        exact = 2 * sum(math.comb(3000, k) for k in range(1451)) / 2 ** 3000
        self.assertAlmostEqual(r["p"], exact, places=3)

    def test_cas_differents(self):
        for avant, apres in ((self.rapport("a", [1, 1]), self.rapport("b", [1])),
                             (self.rapport("c", [1]), self.rapport("d", [1], attendu="reseau"))):
            r = self.lancer("comparer", avant, apres)
            self.assertEqual((r.returncode, r.stdout), (2, ""))

    def test_usage(self):
        self.assertEqual(self.lancer("evaluer", self.prompt(), self.cas("a")).returncode, 2)
        self.assertEqual(self.lancer().returncode, 2)


if __name__ == "__main__":
    unittest.main()
