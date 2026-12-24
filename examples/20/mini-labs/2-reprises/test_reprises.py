import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
module = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Reprises(unittest.TestCase):
    def setUp(self):
        self.heure, self.pauses, self.essais = 0.0, [], []

    def dormir(self, duree):
        self.pauses.append(duree)
        self.heure += duree

    def lancer(self, issues, duree=0.0, hasard=lambda: 1.0, **reglages):
        def activite(numero):
            self.essais.append(numero)
            self.heure += duree
            issue = issues[min(numero, len(issues)) - 1]
            if isinstance(issue, Exception):
                raise issue
            return issue
        return module.executer(activite, module.Politique(**reglages), self.dormir, lambda: self.heure, hasard)

    def test_deux_pannes_puis_un_succes(self):
        self.assertEqual(self.lancer([ConnectionError(), ConnectionError(), "ok"]), "ok")
        self.assertEqual((self.essais, self.pauses), ([1, 2, 3], [1, 2]))

    def test_une_erreur_definitive_n_est_pas_reessayee(self):
        with self.assertRaises(module.Definitive):
            self.lancer([module.Definitive("402")])
        self.assertEqual((self.essais, self.pauses), ([1], []))

    def test_nombre_d_essais(self):
        with self.assertRaises(module.Epuise) as pris:
            self.lancer([TimeoutError("banque")], essais=4)
        self.assertEqual((len(self.essais), self.pauses), (4, [1, 2, 4]))
        self.assertIsInstance(pris.exception.__cause__, TimeoutError)

    def test_plafond(self):
        with self.assertRaises(module.Epuise):
            self.lancer([OSError()], essais=6, plafond=5)
        self.assertEqual(self.pauses, [1, 2, 4, 5, 5])

    def test_delai_total(self):
        with self.assertRaises(module.Epuise):
            self.lancer([OSError()], duree=1, delai_total=10)
        # Essais à 0, 2 et 5 s, d'une seconde chacun. Le quatrième commencerait à 10 s : permis. Le cinquième, à 19 s : non.
        self.assertEqual((len(self.essais), self.pauses, self.heure), (4, [1, 2, 4], 11))

    def test_hasard(self):
        with self.assertRaises(module.Epuise):
            self.lancer([OSError()], essais=3, hasard=lambda: 0.5)
        self.assertEqual(self.pauses, [0.5, 1.0])


if __name__ == "__main__":
    unittest.main()
