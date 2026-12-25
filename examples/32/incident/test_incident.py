import pathlib
import unittest

import regarder

ICI = pathlib.Path(__file__).resolve().parent


class Incident(unittest.TestCase):
    def test_caractere_trop_petit(self):
        png = (ICI / "image-envoyee.png").read_bytes()
        self.assertEqual(regarder.taille(png), (353, 500))     # Comme dans le journal.
        self.assertIn("353 x 500", (ICI / "journal.txt").read_text(encoding="utf-8"))
        reste, voulu = regarder.caractere(png, 3508, 36)
        self.assertAlmostEqual(reste, 5.13, places=2)
        self.assertEqual(voulu, 877)

    def test_pas_un_png(self):
        with self.assertRaises(ValueError):
            regarder.taille(b"GIF89a")


if __name__ == "__main__":
    unittest.main()
