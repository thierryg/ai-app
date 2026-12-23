import json
import unittest

import boucle


class Traces(unittest.TestCase):
    def test_ce_que_dit_le_cours(self):
        t = json.loads((boucle.ICI / "traces.json").read_text(encoding="utf-8"))
        self.assertEqual(set(t), set(boucle.VERSIONS))
        vide, suivant, date = t["réponse vide"], t["« numéro suivant »"], t["état daté, sans invitation"]
        self.assertEqual((len(vide["appels"]), len(set(vide["appels"])), vide["reponse"]), (12, 1, None))
        self.assertGreater(len(set(suivant["appels"])), 2)      # Invisible pour qui ne cherche que les répétitions.
        self.assertEqual(len(date["appels"]), 1)


if __name__ == "__main__":
    unittest.main()
