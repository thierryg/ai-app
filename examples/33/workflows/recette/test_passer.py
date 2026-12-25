"""La recette, éprouvée sans Docker : une fausse plateforme, dont on connaît les défauts. Une recette qui ne devient jamais rouge ne mesure rien."""
import contextlib
import io
import json
import pathlib
import tempfile
import unittest

import passer
from plateforme import Plateforme

ICI = pathlib.Path(__file__).resolve().parent


class Fausse:
    PANNES = {"une": None, "deux": None}

    def __init__(self, codes=((201, 300),), journal="", perdues=0):
        self.codes, self.journal, self.perdues, self.gestes, self.lignes = list(codes), journal, perdues, [], 5
        self.env = {"MOT_DE_PASSE": "mdp-secret"}

    def demander(self, *_):
        return self.codes[0] if len(self.codes) == 1 else self.codes.pop(0)

    def compose(self, *arguments, entree=None):
        if arguments[0] == "logs":
            return self.journal
        if entree is not None:
            self.lignes = 5 - self.perdues
        return "copie"

    def psql(self, requete):
        if requete.startswith("drop"):
            self.lignes = 0
        return str(self.lignes)

    def casser(self, nom):
        self.gestes.append(("casser", nom))

    def reparer(self, nom):
        self.gestes.append(("réparer", nom))

    def attendre_le_retour(self):
        return 700


def muet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as s:
        return f(*a), s.getvalue()


class Recette(unittest.TestCase):
    def test_un_echec_compte_comme_la_pire_lenteur(self):
        self.assertEqual(passer.charge(Fausse(), 2, 3), ("p95", [300] * 6))
        self.assertEqual(passer.charge(Fausse([(503, 5)]), 2, 3), ("p95", [60000] * 6))

    def test_un_secret_dans_un_journal(self):
        self.assertEqual(muet(passer.journaux, Fausse(journal="ok\nok"))[0], ("somme", [0]))
        self.assertEqual(muet(passer.journaux, Fausse(journal="connexion mdp-secret\nok\nQuestion 1, " + passer.MARQUE))[0], ("somme", [2]))

    def test_restauration(self):
        self.assertEqual(passer.restauration(Fausse()), ("somme", [0]))
        self.assertEqual(passer.restauration(Fausse(perdues=2)), ("somme", [2]))

    def test_une_connexion_coupee_n_est_pas_une_reponse(self):
        p = Fausse([(503, 40), (0, 3)])
        self.assertEqual(muet(passer.pannes, p)[0], (("max", [40, 60000]), ("max", [700, 700])))
        self.assertEqual(p.gestes, [("casser", "une"), ("réparer", "une"), ("casser", "deux"), ("réparer", "deux")])

    def test_chaque_panne_attend_que_les_conteneurs_soient_prets(self):
        for casser, reparer in Plateforme.PANNES.values():                  # L'incident du chapitre : sans « --wait », on mesure un démarrage.
            for geste in (casser, reparer):
                if geste[0] == "up":
                    self.assertIn("--wait", geste)

    def test_jugement(self):
        projet = json.loads((ICI / "projet.json").read_text(encoding="utf-8"))
        bonnes = {"demarrage": ("max", [9000]), "contrat": ("max", [0]), "charge": ("p95", [300] * 120), "journaux": ("somme", [0]),
                  "restauration": ("somme", [0]), "panne": ("max", [40, 8000]), "retour": ("max", [700])}
        with tempfile.TemporaryDirectory() as d:
            for change, code, mot in (({}, 0, "recevable"), ({"panne": ("max", [60000])}, 1, "à compléter"), ({"journaux": ("somme", [1])}, 1, "refusé")):
                rendu, sortie = muet(passer.juger, projet, "abc", bonnes | change, f"{d}/recette.json")
                self.assertEqual((rendu, json.loads(sortie.splitlines()[-1])["verdict"]), (code, mot))
            self.assertEqual(json.loads(pathlib.Path(d, "recette.json").read_text(encoding="utf-8"))["commit"], "abc")


if __name__ == "__main__":
    unittest.main()
