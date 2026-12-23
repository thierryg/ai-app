"""Tests du diagnostic : trois défauts injectés doivent être signalés avec leur remède."""
import os
import pathlib
import socket
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import diagnostic as d  # noqa: E402


class Diagnostic(unittest.TestCase):
    def test_versions_comparees_par_nombre(self):
        self.assertEqual(d.comparer("git version 2.9.1", (2, 30)), ("2.9.1", False))
        self.assertEqual(d.comparer("Docker version 25.0.3, build x", (24, 0)), ("25.0.3", True))
        self.assertEqual(d.comparer("rien", (1, 0)), (None, False))

    def faux_outil(self, contenu):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        chemin = pathlib.Path(dossier.name, "outil")
        chemin.write_text("#!/bin/sh\n" + contenu)
        chemin.chmod(0o755)
        return str(chemin)

    def test_defaut_1_outil_absent_ou_ancien(self):
        self.assertEqual(d.outil("X", ["commande-inexistante"], (1, 0), "installer").etat, d.ECHEC)
        ancien = d.outil("X", [self.faux_outil("echo version 1.2.3")], (2, 0), "mettre à jour")
        self.assertEqual((ancien.etat, ancien.detail, ancien.remede),
                         (d.ECHEC, "version 1.2.3, minimum 2.0", "mettre à jour"))

    def test_defaut_2_port_occupe(self):
        with socket.socket() as prise:
            prise.bind(("127.0.0.1", 0))
            prise.listen()
            port = prise.getsockname()[1]
            self.assertEqual(d.port_libre(port).etat, d.ECHEC)
        self.assertEqual(d.port_libre(port).etat, d.OK)

    def test_defaut_3_modele_injoignable(self):
        self.assertEqual(d.modele({}).etat, d.ECHEC)
        self.assertEqual(d.modele({"LLM_BASE_URL": "http://127.0.0.1:9/v1"}).etat, d.ECHEC)
        self.assertEqual(d.modele(os.environ).detail, "1 disponible(s), dont faux-llm-1")

    def test_secret_jamais_affiche(self):
        resultat = d.secrets({"LLM_API_KEY": "abc-secret"})
        self.assertEqual(resultat.etat, d.OK)
        self.assertNotIn("abc-secret", str(resultat))


if __name__ == "__main__":
    unittest.main()
