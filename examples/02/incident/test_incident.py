"""La correction doit protéger « /profil » sans toucher au fournisseur lent."""
import importlib.util
import pathlib
import statistics
import unittest

spec = importlib.util.spec_from_file_location("incident02", pathlib.Path(__file__).with_name("service.py"))
incident = importlib.util.module_from_spec(spec)
spec.loader.exec_module(incident)


class Incident(unittest.TestCase):
    def mediane(self, corrige):
        return statistics.median(v[0] for v in incident.charger(incident.service(corrige), 2)["/profil"])

    def test_panne_puis_correction(self):
        self.assertGreater(self.mediane(False), 0.2)
        self.assertLess(self.mediane(True), 0.05)


if __name__ == "__main__":
    unittest.main()
