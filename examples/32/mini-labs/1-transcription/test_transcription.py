import unittest

import essayer


class Transcription(unittest.TestCase):
    def test_depart_et_corrige(self):
        self.assertLess(sum(essayer.essayer("depart")), 5)
        self.assertEqual(sum(essayer.essayer("corrige")), 5)


if __name__ == "__main__":
    unittest.main()
