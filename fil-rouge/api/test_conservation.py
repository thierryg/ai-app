"""Ce que l'on ne garde plus ne peut plus fuir. Avec TEST_DATABASE_URL, les mêmes tests visent une vraie base PostgreSQL."""
import contextlib
import io
import os
import pathlib
import sys
import threading
import time
import unittest
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from assistant import adaptateurs, conservation  # noqa: E402

BASE = os.environ.get("TEST_DATABASE_URL")


class Oubli(unittest.TestCase):
    def setUp(self):
        self.depot = adaptateurs.DepotPostgres(BASE) if BASE else adaptateurs.DepotMemoire()
        if BASE:
            self.addCleanup(self.depot.reserve.close)

    def vieillir(self, cle, jours):
        if BASE:
            with self.depot.reserve.connection() as c:
                c.execute("UPDATE echange SET cree_le = now() - make_interval(days => %s) WHERE cle = %s", (jours, cle))
        else:
            self.depot.dates[cle] = time.time() - jours * 86400 - 1

    def test_seuls_les_vieux_partent(self):
        vieux, recent = uuid.uuid4().hex, uuid.uuid4().hex
        for cle in (vieux, recent):
            self.depot.reserver(cle, "Où est la sauvegarde de Léa ?")
            self.depot.terminer(cle, "Sur vega.")
        self.vieillir(vieux, 31)
        self.vieillir(recent, 29)
        self.assertEqual(self.depot.oublier(30), 1)
        self.assertIsNone(self.depot.lire(vieux))
        self.assertEqual(self.depot.lire(recent).reponse, "Sur vega.")
        self.assertIsNone(self.depot.reserver(vieux, "Une autre question"), "la clé est de nouveau libre")

    def test_une_reponse_tardive_ne_ressuscite_rien(self):
        cle = uuid.uuid4().hex
        self.depot.reserver(cle, "Q ?")
        self.vieillir(cle, 40)
        self.depot.oublier(30)
        self.depot.terminer(cle, "R")
        self.assertIsNone(self.depot.lire(cle))


class Entretien(unittest.TestCase):
    def test_reglage(self):
        self.assertEqual((conservation.jours(None), conservation.jours(""), conservation.jours("7")), (30, 30, 7))
        for mauvais in ("0", "-1", "99999", "toujours"):
            with self.assertRaises(ValueError):
                conservation.jours(mauvais)

    def test_une_panne_n_arrete_pas_l_entretien(self):
        class Capricieux:
            tours = 0

            def oublier(self, _):
                self.tours += 1
                if self.tours == 1:
                    raise OSError("base absente")
                fini.set()
                return 3
        fini, arret, sortie = threading.Event(), threading.Event(), io.StringIO()
        with contextlib.redirect_stderr(sortie):
            fil = conservation.entretenir(Capricieux(), 30, arret, periode=0.01)
            self.assertTrue(fini.wait(5))
            arret.set()
            fil.join(5)
        self.assertFalse(fil.is_alive())
        self.assertIn("oubli impossible", sortie.getvalue())
        self.assertIn("3 échanges de plus de 30 jours oubliés", sortie.getvalue())


if __name__ == "__main__":
    unittest.main()
