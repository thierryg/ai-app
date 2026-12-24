"""La console, devant de vrais agents et un faux modèle. Les outils viennent des tests de l'atelier."""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import time
import unittest

ICI = pathlib.Path(__file__).resolve().parent
os.environ["SOLUTION"] = str((ICI / "../../solution/python3").resolve())
spec = importlib.util.spec_from_file_location("communs", ICI / "../../tests/test_equipe.py")
communs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(communs)
Modele, requetes = communs.Modele, communs.urllib.request


class Console(communs.Base):
    def lancer(self, agents):
        port = communs.port_libre()
        p = subprocess.Popen([sys.executable, str(ICI / "console.py"), str(port)], env=self.env | {"AGENTS": json.dumps(agents)})
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        self.base = f"http://127.0.0.1:{port}"
        for _ in range(200):
            try:
                return requetes.urlopen(self.base + "/", timeout=5).close()
            except OSError:
                time.sleep(0.05)
        self.fail("la console ne démarre pas")

    def lire(self, chemin):
        with requetes.urlopen(self.base + chemin, timeout=10) as r:
            return json.load(r)

    def ecrire(self, chemin, corps=None, genre="application/json"):
        with requetes.urlopen(requetes.Request(self.base + chemin, json.dumps(corps or {}).encode(), {"Content-Type": genre}), timeout=10) as r:
            return json.load(r)

    def finir(self, id_):
        for _ in range(300):
            v = self.lire("/enquetes/" + id_)
            if v["resultat"]:
                return v
            time.sleep(0.05)
        self.fail("l'enquête ne finit pas")

    def test_une_enquete(self):
        a, b = self.agent("a", ["api"]), self.agent("b", ["base"])
        self.lancer([a, b, "http://127.0.0.1:1"])
        self.assertEqual([(x["nom"], x["services"]) for x in self.lire("/equipe")], [("a", ["api"]), ("b", ["base"]), (None, [])])
        v = self.finir(self.ecrire("/enquetes", {"demande": "Que s'est-il passé ?"})["id"])
        self.assertEqual((v["resultat"]["etat"], v["resultat"]["premiere"]), ("complet", "base"))
        self.assertEqual({(t["service"], t["agent"], t["etat"]) for t in v["taches"]}, {("api", a + "/a2a", "COMPLETED"), ("base", b + "/a2a", "COMPLETED")})

    def test_annuler(self):
        self.lancer([self.agent()])
        Modele.delais = {"api": 15, "base": 15}
        id_ = self.ecrire("/enquetes")["id"]
        while len(Modele.demandes) < 3:                          # Le plan, puis les deux lectures.
            time.sleep(0.02)
        with self.assertRaises(communs.urllib.error.HTTPError) as e:
            self.ecrire("/enquetes")
        self.assertEqual(e.exception.code, 409)
        e.exception.close()
        self.ecrire(f"/enquetes/{id_}/annuler")
        debut = time.monotonic()
        v = self.finir(id_)
        self.assertLess(time.monotonic() - debut, 8)
        self.assertEqual({t["etat"] for t in v["taches"]}, {"CANCELED"})
        self.assertEqual(v["resultat"]["etat"], "echec")
        self.jusqu_a(lambda: Modele.coupes == 2)

    def test_un_autre_site_ne_lance_rien(self):
        self.lancer([])
        for chemin, corps, genre, code in (("/enquetes", {}, "text/plain", 415), ("/enquetes/x/annuler", {}, "application/json", 404), ("/enquetes", {"demande": "x" * 11_000}, "application/json", 413)):
            with self.assertRaises(communs.urllib.error.HTTPError) as e:
                self.ecrire(chemin, corps, genre)
            self.assertEqual(e.exception.code, code)
            e.exception.close()


if __name__ == "__main__":
    unittest.main()
