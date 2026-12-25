import os
import pathlib
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
import version  # noqa: E402


class Version(unittest.TestCase):
    def setUp(self):
        self.ici = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.ici)
        self.d, self.m = self.ici / "donnees", self.ici / "magasin"
        (self.d / "2026").mkdir(parents=True)
        (self.d / "2026/a.csv").write_text("83\n91\n")
        (self.d / "b.csv").write_text("83\n91\n")

    def test_une_copie_a_la_meme_empreinte(self):
        time.sleep(0.01)
        shutil.copytree(self.d, self.ici / "copie")
        self.assertEqual(version.empreinte(self.d), version.empreinte(self.ici / "copie"))

    def test_un_octet_change_tout(self):
        avant = version.empreinte(self.d)
        (self.d / "b.csv").write_text("83\n92\n")
        self.assertNotEqual(version.empreinte(self.d), avant)

    def test_le_nom_compte(self):
        avant = version.empreinte(self.d)
        (self.d / "b.csv").rename(self.d / "c.csv")
        self.assertNotEqual(version.empreinte(self.d), avant)

    def test_aller_et_retour(self):
        v1 = version.figer(self.d, self.m)
        self.assertEqual(v1, version.empreinte(self.d))
        (self.d / "b.csv").write_text("autre")
        (self.d / "nouveau.csv").write_text("1")
        v2 = version.figer(self.d, self.m)
        version.reprendre(v1, self.m, self.d)
        self.assertEqual(version.empreinte(self.d), v1)
        self.assertFalse((self.d / "nouveau.csv").exists())
        version.reprendre(v2, self.m, self.d)
        self.assertEqual((self.d / "b.csv").read_text(), "autre")

    def test_pas_de_doublon(self):
        """Deux fichiers identiques, deux versions : le contenu n'est rangé qu'une fois."""
        version.figer(self.d, self.m)
        avant = len(list(self.m.iterdir()))
        self.assertEqual(avant, 2)            # Un contenu, un inventaire.
        version.figer(self.d, self.m)
        self.assertEqual(len(list(self.m.iterdir())), avant)

    def test_magasin_abime(self):
        v = version.figer(self.d, self.m)
        for f in self.m.iterdir():
            if f.read_bytes() == b"83\n91\n":
                f.write_text("83\n19\n")
        with self.assertRaises(ValueError):
            version.reprendre(v, self.m, self.d)
        self.assertTrue((self.d / "b.csv").exists(), "un échec ne doit pas effacer les données en place")
