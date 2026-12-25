"""La boucle entière, avec les vrais services des chapitres 26 et 29, sur des ports libres."""
import importlib.util
import json
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import service  # noqa: E402


def voisin(dossier):
    """Charge ../dossier/service.py sous un autre nom : les trois fichiers s'appellent pareil."""
    sys.path.insert(1, str(ICI.parent / dossier))
    spec = importlib.util.spec_from_file_location(f"service_{dossier}", ICI.parent / dossier / "service.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


remediation, prevision = voisin("remediation"), voisin("prevision")
JETONS = {"agent": "a-essai", "astreinte": "b-essai"}


class Fil(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d, self.t = pathlib.Path(d.name), 10_000_000
        lire = lambda dossier, nom: json.loads((ICI.parent / dossier / nom).read_text(encoding="utf-8"))
        r = remediation.Remediation(lire("remediation", "politique.json"), lire("remediation", "commandes.json"), self.d / "r.journal", a_blanc=True)
        self.remediation = self.servir(remediation.creer(r, JETONS))
        self.prevision = self.servir(prevision.serveur(prevision.charger(str(ICI.parent / "prevision/modele.json"))))
        self.topologie = lire("veille", "topologie.json")
        self.sources = {"sante": {"prevision": self.prevision + "/sante", "web-1": "http://127.0.0.1:9/sante"}, "disques": {"d000": "base"},
                        "previsions": self.prevision + "/previsions", "remediation": self.remediation + "/propositions"}
        self.veille = self.nouvelle()

    def nouvelle(self):
        return service.Veille(self.topologie, self.sources, self.d / "veille.journal", JETONS["agent"], horloge=lambda: self.t)

    def servir(self, s):
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        return f"http://127.0.0.1:{s.server_address[1]}"

    def tours(self, n, veille=None, **options):
        for _ in range(n):
            self.t += 300
            (veille or self.veille).tour(**options)

    def attente(self):
        return [(a["outil"], a["cible"]) for a in service.appeler(self.remediation + "/etat")["attente"]]

    def test_de_la_panne_au_geste_propose(self):
        self.tours(2)
        self.assertEqual(self.attente(), [])                       # Deux silences : peut-être le réseau.
        self.tours(1)
        self.assertEqual(self.attente(), [("redemarrer", "web-1")])     # Une personne n'a plus qu'à dire oui.
        self.tours(3)
        self.assertEqual(len(self.attente()), 1)                   # Proposé une fois, pas à chaque tour.
        r = service.appeler(self.remediation + "/accords/1", {"oui": True, "par": "inès"}, JETONS["astreinte"])
        self.assertEqual((r["etat"], r["a_blanc"]), ("reussie", True))

    def test_un_redemarrage_n_oublie_rien(self):
        self.tours(4)
        autre = self.nouvelle()
        self.tours(1, autre)
        self.assertEqual(len(self.attente()), 1)
        self.assertEqual(len(autre.v.series["prevision", "latence"]["cases"]), len(self.veille.v.series["prevision", "latence"]["cases"]))
        with (self.d / "veille.journal").open("a") as j:
            j.write('{"mesure": "late')                            # Une écriture coupée net.
        self.assertEqual(len(self.nouvelle().v.incidents), 1)

    def test_la_remediation_est_injoignable(self):
        juste, self.sources["remediation"] = self.sources["remediation"], "http://127.0.0.1:9/propositions"
        self.tours(4)
        self.assertEqual(self.veille.faites, set())
        self.sources["remediation"] = juste
        self.tours(1)
        self.assertEqual(len(self.attente()), 1)

    def test_une_prevision_devient_une_proposition(self):
        """Le modèle du 26 prévoit, la veille propose, le superviseur du 29 refuse : la base est hors de son périmètre."""
        jours = [{"jour": j, "utilise_pct": 80 + 2.4 * j, "ecrit_gio": 12.0} for j in range(8)]
        demande = {"disque": "d000", "role": "base", "capacite_gio": 500, "mesures": jours}
        self.assertTrue(service.appeler(self.sources["previsions"], {"demandes": [demande]})["previsions"][0]["alerte"])
        self.sources["sante"].pop("web-1")
        self.tours(1, demandes=[demande])
        self.assertEqual(self.veille.v.incidents[0]["services"].keys(), {"base"})
        lignes = [json.loads(l) for l in (self.d / "veille.journal").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(l["proposition"][1:], l["reponse"]["etat"]) for l in lignes if "proposition" in l], [(["purger", "base"], "refusee")])
        self.assertEqual(self.attente(), [])

    def test_portes(self):
        url = self.servir(service.creer(self.veille, "v-essai"))
        for corps, jeton, attendu in (({"alerte": "x", "service": "console"}, "faux", 401), ({"alerte": "x", "service": "inconnu"}, "v-essai", 400), ({"mesure": "x"}, "v-essai", 400), ([1], "v-essai", 400)):
            with self.subTest(corps), self.assertRaises(urllib.error.HTTPError) as e:
                service.appeler(url + "/evenements", corps, jeton)
            self.assertEqual(e.exception.code, attendu)
            e.exception.close()
        service.appeler(url + "/evenements", {"changement": "console 5.12", "service": "console", "t": 5}, "v-essai")
        service.appeler(url + "/evenements", {"alerte": "erreurs", "service": "console"}, "v-essai")
        i = service.appeler(url + "/incidents")["incidents"][0]
        self.assertIn("changement 0 s avant : console 5.12", i["causes"][0]["pour"])

    def test_le_calcul_est_celui_du_chapitre(self):
        original = ICI.parents[1] / "examples/30/solution/python3/veilleur.py"
        self.assertEqual((ICI / "veilleur.py").read_text(encoding="utf-8"), original.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
