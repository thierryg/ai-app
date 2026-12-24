import base64
import hashlib
import hmac
import importlib
import json
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
exercice = importlib.import_module(os.environ.get("MODULE", "corrige"))
CLE, NOUS = b"cle", "http://notes.test/mcp"


def b64(o):
    return base64.urlsafe_b64encode(o).rstrip(b"=").decode()


def jeton(alg="HS256", cle=CLE, **change):
    c = {"sub": "alice", "aud": NOUS, "scope": "lire", "exp": 1000} | change
    t = b64(json.dumps({"alg": alg}).encode()) + "." + b64(json.dumps(c).encode())
    return "Bearer " + t + "." + ("" if alg == "none" else b64(hmac.new(cle, t.encode(), hashlib.sha256).digest()))


class Jeton(unittest.TestCase):
    def verifier(self, autorisation, droit="lire"):
        return exercice.verifier(autorisation, CLE, NOUS, droit, 900)

    def test_un_bon_jeton(self):
        self.assertEqual(self.verifier(jeton()), (200, "alice"))

    def test_absent(self):
        statut, defi = self.verifier(None)
        self.assertEqual(statut, 401)
        self.assertNotIn("error", defi)

    def test_refuses(self):
        for nom, j in {"périmé": jeton(exp=899), "autre service": jeton(aud="http://paie.test/mcp"), "sans signature": jeton("none"),
                       "autre clé": jeton(cle=b"x"), "illisible": "Bearer abc"}.items():
            with self.subTest(nom):
                statut, defi = self.verifier(j)
                self.assertEqual(statut, 401)
                self.assertIn("invalid_token", defi)

    def test_droit_insuffisant(self):
        statut, defi = self.verifier(jeton(), "agir")
        self.assertEqual(statut, 403)
        self.assertIn('scope="agir"', defi)
        self.assertEqual(self.verifier(jeton(scope="reagir"), "agir")[0], 403)


if __name__ == "__main__":
    unittest.main()
