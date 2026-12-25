import json
import pathlib
import sys
import threading
import unittest
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import service  # noqa: E402
from prevoir import charger  # noqa: E402

CHAPITRE = ICI.parents[1] / "examples/26"


class Prevision(unittest.TestCase):
    def setUp(self):
        self.s = service.serveur(charger(ICI / "modele.json"))
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def appeler(self, chemin, corps=None):
        demande = urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}{chemin}", None if corps is None else corps if isinstance(corps, bytes) else json.dumps(corps).encode())
        try:
            with urllib.request.urlopen(demande, timeout=10) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode()

    def test_un_seul_calcul(self):
        """La copie du fil rouge est celle de l'atelier. Si l'une change, l'autre doit suivre."""
        self.assertEqual((ICI / "prevoir.py").read_text(), (CHAPITRE / "solution/python3/prevoir.py").read_text())

    def test_memes_reponses_que_scikit_learn(self):
        lignes = [json.loads(x) for x in (CHAPITRE / "donnees/demandes.jsonl").read_text().splitlines() if x.startswith("{")]
        attendus = [a for a in json.loads((CHAPITRE / "donnees/attendus.json").read_text()) if a != "json"]
        statut, corps = self.appeler("/previsions", {"demandes": lignes})
        self.assertEqual(statut, 200)
        for r, a in zip(json.loads(corps)["previsions"], attendus, strict=True):
            if isinstance(a, str):
                self.assertEqual(r, {"refus": a})
            else:
                self.assertAlmostEqual(r["probabilite"], a, delta=1e-12)
        _, m = self.appeler("/metrics")
        self.assertIn("prevision_demandes_total 72", m)
        self.assertIn('prevision_refus_total{raison="unite"} 1', m)
        self.assertNotIn("prevision_psi{", m, "72 demandes ne suffisent pas pour parler de dérive")

    def test_la_derive_se_voit(self):
        plein = {"disque": "d", "role": "base", "capacite_gio": 100, "mesures": [{"jour": j, "utilise_pct": 97, "ecrit_gio": 0} for j in range(8)]}
        self.appeler("/previsions", {"demandes": [plein] * 300})
        _, m = self.appeler("/metrics")
        ligne = next(x for x in m.splitlines() if x.startswith('prevision_psi{variable="utilise"}'))
        self.assertGreater(float(ligne.split()[-1]), 1)

    def test_demandes_impossibles(self):
        for corps in (b"non", b"[]", b"{}", {"demandes": 3}, {"demandes": [{}] * 1001}):
            self.assertEqual(self.appeler("/previsions", corps)[0], 400)
        self.assertEqual(json.loads(self.appeler("/previsions", {"demandes": [3, {}]})[1]), {"previsions": [{"refus": "json"}, {"refus": "champ"}]})
        self.assertEqual(self.appeler("/ailleurs", {})[0], 404)
        self.assertEqual(self.appeler("/ailleurs")[0], 404)

    def test_sondes(self):
        for chemin in ("/sante", "/pret"):
            statut, corps = self.appeler(chemin)
            self.assertEqual((statut, json.loads(corps)["modele"]), (200, self.s.service.modele["version"]))


if __name__ == "__main__":
    unittest.main()
