"""MODULE=depart python3 -m unittest … teste votre version ; « corrige » par défaut."""
import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import corrige as outils  # noqa: E402  Pour fabriquer les jetons de test.
module = importlib.import_module(os.environ.get("MODULE", "corrige"))
sys.path.pop(0)
for nom in {"corrige", module.__name__}:
    sys.modules.pop(nom)
CLE, MAINTENANT = b"cle-de-test-uniquement", 1000
CONTENU = {"sub": "alice", "aud": "api", "exp": 2000}


class Jwt(unittest.TestCase):
    def refuse(self, jeton):
        with self.assertRaises(Exception):
            module.verifier(jeton, CLE, "api", MAINTENANT)

    def test_valide(self):
        self.assertEqual(module.verifier(outils.signer(CONTENU, CLE), CLE, "api", MAINTENANT)["sub"], "alice")

    def test_contenu_modifie(self):
        entete, _, signature = outils.signer(CONTENU, CLE).split(".")
        faux = outils.signer({**CONTENU, "sub": "admin"}, b"autre").split(".")[1]
        self.refuse(f"{entete}.{faux}.{signature}")

    def test_autre_cle(self):
        self.refuse(outils.signer(CONTENU, b"autre"))

    def test_algorithme_none(self):
        entete, corps, _ = outils.signer(CONTENU, CLE, {"alg": "none"}).split(".")
        self.refuse(f"{entete}.{corps}.")

    def test_expire_ou_sans_expiration(self):
        self.refuse(outils.signer({**CONTENU, "exp": 1000}, CLE))
        self.refuse(outils.signer({"sub": "alice", "aud": "api"}, CLE))

    def test_autre_destinataire(self):
        self.refuse(outils.signer({**CONTENU, "aud": "facturation"}, CLE))

    def test_format_invalide(self):
        for jeton in ("", "a.b", "a.b.c", "...."):
            self.refuse(jeton)


if __name__ == "__main__":
    unittest.main()
