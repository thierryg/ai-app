import importlib
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
exercice = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Ressource(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.racine = pathlib.Path(d.name)
        self.dossier = self.racine / "docs"
        for chemin, texte in {"docs/guide.md": "Bonjour", "docs/.env": "SECRET=1", "docs_prives/paie.md": "SALAIRES", "cle.md": "CLE"}.items():
            f = self.racine / chemin
            f.parent.mkdir(exist_ok=True)
            f.write_text(texte)
        (self.dossier / "raccourci.md").symlink_to(self.racine / "cle.md")

    def lire(self, uri):
        try:
            return exercice.lire(self.dossier, uri)
        except (OSError, ValueError):
            return None

    def test_l_usage_normal(self):
        self.assertEqual(exercice.lister(self.dossier), ["doc:///guide.md"])
        self.assertEqual(self.lire("doc:///guide.md"), "Bonjour")
        self.assertIsNone(self.lire("doc:///absent.md"))

    def test_le_voisin_au_nom_semblable(self):
        self.assertIsNone(self.lire("doc:///../docs_prives/paie.md"))

    def test_le_lien_symbolique(self):
        self.assertIsNone(self.lire("doc:///raccourci.md"))

    def test_le_fichier_cache(self):
        self.assertIsNone(self.lire("doc:///.env"))


if __name__ == "__main__":
    unittest.main()
