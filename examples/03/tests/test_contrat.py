"""Contrat commun du juge de déploiement. SOLUTION désigne le dossier de l'implémentation."""
import copy
import json
import os
import shlex
import subprocess
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
SAIN = {"regles": {"requetes_min": 100, "erreurs_max_pour_mille": 10, "lenteur_max_pour_cent": 150},
        "en_place": {"requetes": 900, "echecs": 2, "p95_ms": 200},
        "candidate": {"requetes": 100, "echecs": 0, "p95_ms": 210}}


class Contrat(unittest.TestCase):
    def lancer(self, texte):
        return subprocess.run(COMMANDE, cwd=SOLUTION, input=texte, capture_output=True, text=True, timeout=10)

    def attendre(self, decision, raison, **changements):
        donnees = copy.deepcopy(SAIN)
        for chemin, valeur in changements.items():
            partie, champ = chemin.split("__")
            donnees[partie][champ] = valeur
        r = self.lancer(json.dumps(donnees))
        self.assertEqual(json.loads(r.stdout), {"decision": decision, "raison": raison}, r.stderr)
        self.assertEqual(r.returncode, {"promouvoir": 0, "revenir": 1, "attendre": 3}[decision])

    def test_candidate_saine(self):
        self.attendre("promouvoir", "sain")

    def test_limite_d_erreurs_incluse(self):
        self.attendre("promouvoir", "sain", candidate__echecs=1)           # 1 sur 100 : exactement 1 %.
        self.attendre("revenir", "erreurs", candidate__echecs=2)

    def test_un_echec_sur_vingt_ne_condamne_pas(self):
        self.attendre("attendre", "echantillon", candidate__requetes=20, candidate__echecs=1)

    def test_retour_immediat_si_limite_perdue(self):
        self.attendre("revenir", "erreurs", candidate__requetes=20, candidate__echecs=2)
        self.attendre("revenir", "erreurs", candidate__requetes=5, candidate__echecs=5)

    def test_aucune_requete(self):
        self.attendre("attendre", "echantillon", candidate__requetes=0)

    def test_reference_insuffisante(self):
        self.attendre("attendre", "reference", en_place__requetes=99)

    def test_lenteur_relative(self):
        self.attendre("promouvoir", "sain", candidate__p95_ms=300)         # Exactement 150 %.
        self.attendre("revenir", "lenteur", candidate__p95_ms=301)

    def test_les_erreurs_passent_avant_la_lenteur(self):
        self.attendre("revenir", "erreurs", candidate__echecs=50, candidate__p95_ms=9000)

    def test_la_lenteur_ne_se_juge_pas_sur_peu(self):
        self.attendre("attendre", "echantillon", candidate__requetes=10, candidate__p95_ms=9000)

    def test_zero_erreur_admise(self):
        self.attendre("revenir", "erreurs", regles__erreurs_max_pour_mille=0, candidate__echecs=1)

    def test_grands_nombres(self):
        self.attendre("promouvoir", "sain", candidate__requetes=3_000_000_000, candidate__echecs=30_000_000)

    def test_entrees_invalides(self):
        def sans(partie, champ):
            d = copy.deepcopy(SAIN)
            del d[partie][champ]
            return json.dumps(d)

        def avec(partie, champ, valeur):
            d = copy.deepcopy(SAIN)
            d[partie][champ] = valeur
            return json.dumps(d)

        for texte in ("", "{", "[]", "null", "{}", sans("candidate", "echecs"), sans("regles", "requetes_min"),
                      avec("candidate", "echecs", -1), avec("candidate", "echecs", 101), avec("candidate", "p95_ms", "210"),
                      avec("candidate", "requetes", 100.5), avec("candidate", "p95_ms", None),
                      avec("regles", "lenteur_max_pour_cent", 99), avec("regles", "requetes_min", 0)):
            with self.subTest(texte=texte[:60]):
                r = self.lancer(texte)
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertIn("mesures invalides", r.stderr)


if __name__ == "__main__":
    unittest.main()
