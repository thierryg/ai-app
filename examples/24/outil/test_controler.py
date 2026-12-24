"""Le contrôleur : un dossier sain passe, et chaque oubli se voit."""
import copy
import datetime
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import controler  # noqa: E402

DEPOT = ICI.parents[2]
JOUR = datetime.date(2026, 12, 25)
DOSSIER = ICI.parent / "solution/dossier"


class Controler(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = pathlib.Path(t.name)
        self.registre, self.risques = copy.deepcopy(controler.lire(DOSSIER))

    def ecarts(self):
        for nom, contenu in (("registre.json", self.registre), ("risques.json", self.risques)):
            (self.d / nom).write_text(json.dumps(contenu), encoding="utf-8")
        return [f for _, f in controler.controler(self.d, JOUR, DEPOT)[0]]

    def test_le_dossier_du_fil_rouge(self):
        self.assertEqual(self.ecarts(), [])

    def test_chaque_oubli_se_voit(self):
        cas = [
            (0, {"justification": "n/a"}, "justification"), (0, {"responsable": "Tout le monde"}, "responsable"), (0, {"role": "client"}, "rôle inconnu"),
            (0, {"classe": "faible"}, "classe inconnue"), (0, {"classe": "interdit"}, "on arrête"), (0, {"classe": "exception", "profilage": True}, "profilage"),
            (0, {"classe": "exception", "profilage": None}, "profilage"), (0, {"classe": "haut risque", "controle_humain": ""}, "contrôle humain"),
            (0, {"donnees_personnelles": None, "duree_conservation_jours": None}, "durée"), (0, {"prochaine_revue": "bientôt"}, "aucune date"),
            (0, {"prochaine_revue": "2026-12-24"}, "revue dépassée"),
            (1, {"systeme": "Inconnu"}, "aucun système"), (1, {"gravite": 5}, "gravité"), (1, {"controle": " "}, "aucun contrôle"), (1, {"preuve": "à définir"}, "intention"),
            (1, {"preuve": "absent.py"}, "introuvable"), (1, {"preuve": "../../../etc/passwd"}, "introuvable"), (1, {"reste": ""}, "ce qui reste"),
            (1, {"accepte_par": "l'équipe"}, "personne n'a accepté"), (1, {"gravite": 4, "etat": "en cours", "echeance": None}, "sans échéance"),
            (1, {"etat": "en cours", "echeance": "2026-01-01"}, "échéance dépassée"),
        ]
        for ou, change, attendu in cas:
            with self.subTest(change):
                self.registre, self.risques = copy.deepcopy(controler.lire(DOSSIER))
                (self.registre, self.risques)[ou][0].update(change)
                self.assertTrue(any(attendu in e for e in self.ecarts()), self.ecarts())

    def test_un_systeme_sans_risque_et_un_double(self):
        self.risques = [r for r in self.risques if r["systeme"] != "Notation avant livraison"]
        self.registre.append(self.registre[0])
        self.assertEqual({"aucun risque écrit : c'est rarement vrai", "ce nom apparaît deux fois"}, set(self.ecarts()))

    def test_codes_de_sortie(self):
        def lancer(dossier):
            return subprocess.run([sys.executable, str(ICI / "controler.py"), str(dossier), "--date", "2026-12-25", "--racine", str(DEPOT)], capture_output=True).returncode
        self.assertEqual([lancer(d) for d in (DOSSIER, ICI.parent / "incident", self.d)], [0, 1, 2])


if __name__ == "__main__":
    unittest.main()
