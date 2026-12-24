import importlib
import os
import pathlib
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
module = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Machine(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.chemin = f"{dossier.name}/d.sqlite"

    def test_le_chemin_normal(self):
        d = module.Dossiers(self.chemin)
        self.assertEqual(d.etat("v-1"), "brouillon")
        self.assertEqual([d.avancer("v-1", e, "ana") for e in ("soumettre", "corriger", "soumettre", "accepter")],
                         ["à valider", "brouillon", "à valider", "réservé"])
        self.assertEqual([tuple(f) for f in d.histoire("v-1")][-1], ("accepter", "réservé", "ana"))
        self.assertEqual(d.etat("v-2"), "brouillon")

    def test_une_transition_interdite_ne_laisse_rien(self):
        d = module.Dossiers(self.chemin)
        with self.assertRaises(module.Interdit):
            d.avancer("v-1", "accepter", "ana")
        self.assertEqual(list(d.histoire("v-1")), [])
        self.assertEqual(d.avancer("v-1", "soumettre", "ana"), "à valider")

    def test_survit_au_redemarrage(self):
        module.Dossiers(self.chemin).avancer("v-1", "soumettre", "ana")
        self.assertEqual(module.Dossiers(self.chemin).etat("v-1"), "à valider")

    def test_l_ecran_etait_perime(self):
        d = module.Dossiers(self.chemin)
        d.avancer("v-1", "soumettre", "ana")
        d.avancer("v-1", "corriger", "ana")
        d.avancer("v-1", "soumettre", "ana")
        d.avancer("v-1", "corriger", "ana")
        with self.assertRaises(module.Interdit):
            d.avancer("v-1", "accepter", "bob", depuis="à valider")
        self.assertEqual(d.etat("v-1"), "brouillon")

    def test_vingt_guichets_une_seule_decision(self):
        module.Dossiers(self.chemin).avancer("v-1", "soumettre", "ana")
        depart, issues = threading.Barrier(20), []

        def guichet(n):
            d = module.Dossiers(self.chemin)
            depart.wait()
            try:
                issues.append(d.avancer("v-1", "accepter" if n % 2 else "refuser", f"guichet {n}"))
            except module.Interdit:
                pass

        fils = [threading.Thread(target=guichet, args=(n,)) for n in range(20)]
        [f.start() for f in fils]
        [f.join() for f in fils]
        self.assertEqual(len(issues), 1)
        self.assertEqual(module.Dossiers(self.chemin).etat("v-1"), issues[0])


if __name__ == "__main__":
    unittest.main()
