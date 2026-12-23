import contextlib
import io
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gravite  # noqa: E402


class Contrainte(unittest.TestCase):
    def test_le_resultat_est_toujours_une_valeur_permise(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIn(gravite.principal(), gravite.VALEURS)
