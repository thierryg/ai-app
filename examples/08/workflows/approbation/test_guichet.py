import concurrent.futures
import pathlib
import tempfile
import unittest

import guichet


class Workflow(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.base, self.instant, self.actions = pathlib.Path(temporaire.name) / "g.db", 1000.0, []
        self.g = self.ouvrir()

    def ouvrir(self, agir=None):
        def noter(service):
            self.actions.append(service)
            return f"{service} redémarré"
        g = guichet.Guichet(self.base, lambda: self.instant,
                            {"redemarrer_service": (guichet.verifier_redemarrage, agir or noter)})
        self.addCleanup(g.base.close)
        return g

    def proposer(self, service="web"):
        return self.g.proposer("redemarrer_service", {"service": service}, "ne répond plus")

    def test_parcours(self):
        n = self.proposer()
        self.assertEqual(self.actions, [])
        self.g.decider(n, True, "camille")
        self.assertEqual(self.g.executer(n), "web redémarré")
        faits = [x["fait"] for x in self.g.base.execute("SELECT fait FROM journal ORDER BY rowid")]
        self.assertEqual(faits, ["proposée", "approuvee par camille", "en cours", "faite"])

    def test_sans_accord(self):
        n = self.proposer()
        with self.assertRaises(guichet.Refus):
            self.g.executer(n)
        self.g.decider(n, False, "camille")
        with self.assertRaises(guichet.Refus):
            self.g.executer(n)
        self.assertEqual(self.actions, [])

    def test_validation(self):
        for outil, arguments, raison in (("rm", {}, "r"), ("redemarrer_service", {"service": "web; id"}, "r"),
                                         ("redemarrer_service", ["web"], "r"), ("redemarrer_service", {"service": "web"}, " ")):
            with self.subTest(arguments), self.assertRaises(guichet.Refus):
                self.g.proposer(outil, arguments, raison)

    def test_le_modele_insiste(self):
        self.assertEqual({self.proposer() for _ in range(5)}, {1})
        self.assertEqual(len(self.g.attente()), 1)

    def test_executer_deux_fois(self):
        n = self.proposer()
        self.g.decider(n, True, "camille")
        self.assertEqual({self.g.executer(n) for _ in range(3)}, {"web redémarré"})
        self.assertEqual(self.actions, ["web"])

    def test_deux_guichets_en_meme_temps(self):
        n = self.proposer()
        self.g.decider(n, True, "camille")

        def un(_):
            g = guichet.Guichet(self.base, lambda: self.instant,
                                {"redemarrer_service": (guichet.verifier_redemarrage, lambda service: self.actions.append(1) or "ok")})
            try:
                return g.executer(n)
            except guichet.Refus:
                return None
            finally:
                g.base.close()
        with concurrent.futures.ThreadPoolExecutor(8) as groupe:
            list(groupe.map(un, range(8)))
        self.assertEqual(self.actions, [1])

    def test_accord_perime(self):
        n = self.proposer()
        self.g.decider(n, True, "camille")
        self.instant += guichet.VALIDITE_S + 1
        with self.assertRaisesRegex(guichet.Refus, "périmé"):
            self.g.executer(n)
        self.assertNotEqual(self.proposer(), n)
        self.assertEqual(self.actions, [])

    def test_issue_inconnue(self):
        def casser(service):
            self.actions.append(service)
            raise OSError("connexion perdue")
        g = self.ouvrir(casser)
        n = self.proposer()
        g.decider(n, True, "camille")
        self.assertIn("inconnue", g.executer(n))
        with self.assertRaises(guichet.Refus):
            g.executer(n)
        self.assertEqual(self.actions, ["web"])

    def test_une_seule_decision(self):
        n = self.proposer()
        self.g.decider(n, False, "camille")
        with self.assertRaises(guichet.Refus):
            self.g.decider(n, True, "sacha")


if __name__ == "__main__":
    unittest.main()
