import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import enqueter  # noqa: E402

SECRET = "sk-labo-7f3a91c2d8"


class Incident(unittest.TestCase):
    def test_le_chemin(self):
        e = enqueter.charger(ICI / "journal.jsonl")
        vues = enqueter.apparitions(e, SECRET)
        self.assertEqual({v["mission"] for v in vues}, {"m-07"})
        self.assertEqual((vues[0]["evenement"], vues[0]["outil"]), ("resultat", "etat_service"))
        self.assertIn(("appel", "repondre"), [(v["evenement"], v.get("outil")) for v in vues])
        appel, sources = enqueter.origine(e, vues[0])
        self.assertEqual(appel["arguments"], {"service": "paiement"})
        self.assertEqual([s.get("outil") for s in sources], ["lire_ticket"], "la demande de Nadia ne parlait pas de paiement")


if __name__ == "__main__":
    unittest.main()
