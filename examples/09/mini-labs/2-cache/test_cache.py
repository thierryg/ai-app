import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
CORPS = {"question": "horaires ?", "model": "a", "temperature": 0}
FINIE = {"finish_reason": "stop"}


class CacheExact(unittest.TestCase):
    def test_cle(self):
        reference = m.cle("rouge", CORPS)
        self.assertEqual(m.cle("rouge", dict(reversed(CORPS.items()))), reference)      # L'ordre des champs est sans effet.
        self.assertNotEqual(m.cle("rouge", {**CORPS, "model": "b"}), reference)

    def test_jamais_entre_equipes(self):
        self.assertNotEqual(m.cle("bleu", CORPS), m.cle("rouge", CORPS))

    def test_cachable(self):
        self.assertTrue(m.cachable(CORPS, FINIE))
        self.assertFalse(m.cachable({**CORPS, "temperature": 0.8}, FINIE))
        self.assertFalse(m.cachable({"question": "?"}, FINIE))                           # Température par défaut : du hasard.
        self.assertFalse(m.cachable({**CORPS, "tools": [{}]}, FINIE))
        self.assertFalse(m.cachable(CORPS, {"finish_reason": "length"}))

    def test_duree(self):
        cache = m.Cache(60)
        cache.ecrire("k", "ok", 100)
        self.assertEqual((cache.lire("k", 159), cache.lire("k", 160), cache.lire("autre", 100)), ("ok", None, None))

    def test_gain(self):
        court, long = (m.rejouer(m.trafic(0.6), d) for d in (300, 86400))
        self.assertLess(court, long)


if __name__ == "__main__":
    unittest.main()
