import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
interpreter = importlib.import_module(os.environ.get("MODULE", "corrige")).interpreter


def corps(nom="a/b", archive=False):
    return {"full_name": nom, "archived": archive, "pushed_at": "2026-12-01T10:00:00Z"}


class Vitalite(unittest.TestCase):
    def test_vivant(self):
        etat, detail = interpreter(200, corps(), "a/b")
        self.assertEqual(etat, "vivant")
        self.assertIn("2026-12-01", detail)

    def test_archive(self):
        self.assertEqual(interpreter(200, corps(archive=True), "a/b")[0], "archivé")

    def test_deplace(self):
        self.assertEqual(interpreter(200, corps("nouveau/b"), "a/b"), ("déplacé", "nouveau/b"))

    def test_la_casse_ne_compte_pas(self):
        self.assertEqual(interpreter(200, corps("A/B"), "a/b")[0], "vivant")

    def test_introuvable(self):
        self.assertEqual(interpreter(404, None, "a/b")[0], "introuvable")

    def test_quota_et_panne_ne_prouvent_rien(self):
        for code in (0, 403, 429, 500, 503):
            self.assertEqual(interpreter(code, None, "a/b")[0], "inconnu", code)

    def test_corps_inattendu(self):
        self.assertEqual(interpreter(200, {"message": "maintenance"}, "a/b")[0], "inconnu")


if __name__ == "__main__":
    unittest.main()
