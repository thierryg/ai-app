import importlib
import json
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
mesurer = importlib.import_module(os.environ.get("MODULE", "corrige")).mesurer


class Montre:
    """Une horloge que le test avance lui-même : aucune attente, aucun hasard."""

    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


def morceau(texte=None, role=None, usage=None):
    delta = {k: v for k, v in (("role", role), ("content", texte)) if v is not None}
    return "data: " + json.dumps({"choices": [] if usage else [{"index": 0, "delta": delta}], **({"usage": usage} if usage else {})})


USAGE = {"prompt_tokens": 900, "completion_tokens": 21, "prompt_tokens_details": {"cached_tokens": 800}}


def flux(montre, *etapes):
    for attente, ligne in etapes:
        montre.t += attente
        yield ligne


NORMAL = ((0.2, morceau("", "assistant")), (0.6, morceau("Le cache")), (1.0, morceau(" est réparé.")), (1.0, morceau(usage=USAGE)), (0, ""), (0, "data: [DONE]"))


class Flux(unittest.TestCase):
    def lancer(self, *etapes):
        montre, bilan = Montre(), {}
        return "".join(mesurer(flux(montre, *etapes), montre, bilan)), bilan

    def test_1_le_role_n_est_pas_un_mot(self):
        texte, b = self.lancer(*NORMAL)
        self.assertEqual(texte, "Le cache est réparé.")
        self.assertAlmostEqual(b["premier_mot"], 0.8)
        self.assertAlmostEqual(b["duree"], 2.8)

    def test_2_les_jetons_et_le_debit(self):
        _, b = self.lancer(*NORMAL)
        self.assertEqual((b["entree"], b["cache"], b["sortie"]), (900, 800, 21))
        self.assertEqual(b["jetons_par_seconde"], 10.0, "vingt jetons après le premier, en deux secondes")

    def test_3_rien_n_est_retenu(self):
        montre, bilan = Montre(), {}
        sortie = mesurer(flux(montre, *NORMAL), montre, bilan)
        self.assertEqual(next(t for t in sortie if t), "Le cache")
        self.assertAlmostEqual(montre.t, 100.8, msg="le lecteur attend la fin du flux avant de rendre le premier mot")

    def test_4_le_client_part(self):
        montre, bilan = Montre(), {}
        sortie = mesurer(flux(montre, *NORMAL), montre, bilan)
        next(t for t in sortie if t)
        sortie.close()
        self.assertAlmostEqual(bilan["duree"], 0.8)
        self.assertIsNone(bilan["sortie"], "les jetons sont inconnus : ne pas écrire zéro")

    def test_5_un_serveur_sans_cache(self):
        _, b = self.lancer((0.1, morceau("Oui")), (0, morceau(usage={"prompt_tokens": 5, "completion_tokens": 1})))
        self.assertIsNone(b["cache"])
        self.assertIsNone(b["jetons_par_seconde"], "un seul jeton n'a pas de débit")


if __name__ == "__main__":
    unittest.main()
