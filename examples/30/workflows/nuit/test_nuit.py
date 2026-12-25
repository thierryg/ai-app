"""Le workflow, nœud par nœud. Aucun modèle : ses réponses sont écrites ici."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import evaluer  # noqa: E402
import expliquer  # noqa: E402
import parc  # noqa: E402
import retour  # noqa: E402
from nuit import DEBUT, nuit  # noqa: E402
from runbook import REMEDES, RUNBOOKS, Monde, executer  # noqa: E402

INSTRUIT, SEUILS = evaluer.apprendre()


def muet(*_):
    pass


class Nuit(unittest.TestCase):
    def jouer(self, panne, accord=True):
        return nuit(panne, lambda nom, geste: accord, copy.deepcopy(INSTRUIT), dire=muet)

    def test_le_parc_est_reproductible(self):
        self.assertEqual(list(parc.mesures(0, 3600)), list(parc.mesures(0, 3600)))
        self.assertEqual(len(list(parc.mesures(0, parc.PAS))), 25)

    def test_une_semaine_calme(self):
        self.assertEqual(evaluer.jouer(INSTRUIT, parc.scenario(None)).incidents, [])

    def test_chaque_panne_est_vue_et_expliquee(self):
        for panne, (coupable, _, _) in parc.PANNES.items():
            with self.subTest(panne):
                debut = evaluer.debut_au_hasard(panne, 0)
                v = evaluer.jouer(INSTRUIT, parc.scenario(panne, debut, graine=100))
                self.assertEqual(len(v.incidents), 1)
                self.assertIn(coupable, [c["service"] for c in v.causes(v.incidents[0])[:3]])

    def test_reparer(self):
        h = self.jouer("connexions")
        self.assertEqual((h["issue"], h["cause"], h["vue"] - DEBUT, h["retabli"] - DEBUT), ("réparé", "base", 600, 1800))
        self.assertEqual(self.jouer("cache")["issue"], "réparé")   # D'abord « on appelle », puis la preuve arrive.

    def test_ne_pas_reparer(self):
        self.assertEqual(self.jouer("connexions", accord=False)["issue"], "refusé")
        h = self.jouer("migration")
        self.assertEqual((h["issue"], h["cause"]), ("appel", "entrepot"))
        self.assertEqual(len(retour.lecons("migration", h)), 2)

    def test_runbook(self):
        v, monde = copy.deepcopy(INSTRUIT), Monde("file", 4 * parc.SEMAINE + parc.JOUR)
        self.assertEqual(executer("RB-03 file bloquée", v, monde, lambda *_: True, muet), "inutile")
        for _ in range(6):
            monde.avancer(v)
        self.assertEqual((executer("RB-03 file bloquée", v, monde, lambda *_: False, muet), monde.gestes), ("refusé", []))
        monde.panne = "connexions"                                 # Le bon geste, pour une autre panne : rien ne change.
        RUNBOOKS["essai"] = RUNBOOKS["RB-03 file bloquée"] | {"si_anormal": ["base", "connexions"], "doit_redevenir_normal": [["base", "connexions"]]}
        for _ in range(6):
            monde.avancer(v)
        self.assertEqual((executer("essai", v, monde, lambda *_: True, muet), len(monde.gestes)), ("échec", 1))

    def test_les_runbooks_correspondent(self):
        self.assertEqual(sorted(RUNBOOKS.keys() - {"essai"}), sorted(b["nom"] for b in evaluer.TOPOLOGIE["runbooks"]))
        self.assertEqual({(b["outil"], b["service"]) for b in evaluer.TOPOLOGIE["runbooks"]}, set(REMEDES.values()))

    def test_verifier_l_explication(self):
        services, preuves = ["api", "base", "file"], ["base : connexions anormal", "api dépend de base"]
        bon = {"cause": "base", "preuves": [1], "phrase": "La base manque de connexions."}
        self.assertEqual(expliquer.verifier(bon, preuves, services), [])
        for change, reproche in (({"preuves": [7]}, "preuve inexistante"), ({"cause": "file"}, "aucune preuve citée ne parle de la cause"), ({"cause": "disque"}, "cause inconnue"),
                                 ({"phrase": "La file bloque la base."}, "la phrase nomme un service absent des preuves citées"), ({"phrase": "mot " * 41}, "phrase trop longue")):
            with self.subTest(reproche):
                self.assertIn(reproche, expliquer.verifier(bon | change, preuves, services))


if __name__ == "__main__":
    unittest.main()
