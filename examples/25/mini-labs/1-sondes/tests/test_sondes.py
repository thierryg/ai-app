"""SOLUTION=dossier contenant modele.yaml. Sans cluster : on contrôle ce que vos nombres veulent dire."""
import os
import pathlib
import unittest

import yaml

UNITES = {"Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "k": 10**3, "M": 10**6, "G": 10**9}


def octets(texte):
    texte = str(texte)
    for u, f in UNITES.items():
        if texte.endswith(u):
            return float(texte[: -len(u)]) * f
    return float(texte)


class Sondes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pod = yaml.safe_load((pathlib.Path(os.environ["SOLUTION"]) / "modele.yaml").read_text())["spec"]["template"]["spec"]
        cls.c = cls.pod["containers"][0]

    def chemin(self, sonde):
        return self.c.get(sonde, {}).get("httpGet", {}).get("path")

    def test_1_le_temps_de_charger(self):
        s = self.c.get("startupProbe", {})
        self.assertGreaterEqual(s.get("periodSeconds", 10) * s.get("failureThreshold", 3) if s else 0, 110, "il sera tué avant d'avoir chargé son modèle")

    def test_2_vivant_n_est_pas_pret(self):
        self.assertEqual(self.chemin("livenessProbe"), "/vivant", "un modèle qui se recharge n'est pas un programme coincé")
        self.assertEqual(self.chemin("readinessProbe"), "/pret", "sans elle, le trafic arrive pendant le chargement")

    def test_3_la_memoire(self):
        limite = octets(self.c["resources"].get("limits", {}).get("memory", 0))
        self.assertGreaterEqual(limite, 1.5 * 2**30, "OOMKilled à la première pointe")
        self.assertLessEqual(limite, 4 * 2**30, "une limite qui ne limite rien")
        self.assertGreaterEqual(octets(self.c["resources"].get("requests", {}).get("memory", 0)), 1.2 * 2**30, "l'ordonnanceur le croit plus petit qu'il n'est")
        self.assertIn("cpu", self.c["resources"]["requests"])

    def test_4_finir_ses_phrases(self):
        attente = self.c.get("lifecycle", {}).get("preStop", {}).get("sleep", {}).get("seconds", 0)
        self.assertGreaterEqual(self.pod.get("terminationGracePeriodSeconds", 30), 40 + attente, "une réponse de 40 s sera coupée")


if __name__ == "__main__":
    unittest.main()
