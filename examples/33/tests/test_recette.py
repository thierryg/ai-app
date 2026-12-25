"""Tests communs aux six langages. SOLUTION=chemin/de/la/solution python3 -m unittest discover -s examples/33/tests"""
import copy
import json
import os
import pathlib
import shlex
import subprocess
import unittest

RACINE = pathlib.Path(__file__).resolve().parents[1]
SOLUTION = pathlib.Path(os.environ.get("SOLUTION", RACINE / "solution/python3")).resolve()
EXEMPLE = json.loads((RACINE / "donnees/dossier.json").read_text(encoding="utf-8"))


def setUpModule():
    global COMMANDE
    subprocess.run(["make", "-s", "construire"], cwd=SOLUTION, check=True)
    COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, check=True, capture_output=True, text=True).stdout)


def lancer(entree):
    r = subprocess.run(COMMANDE, cwd=SOLUTION, input=entree if isinstance(entree, bytes) else json.dumps(entree, ensure_ascii=False).encode(), capture_output=True, timeout=30)
    assert not r.stderr, r.stderr.decode()
    return [json.loads(l) for l in r.stdout.decode().splitlines()], r.returncode


def preuve(valeurs, calcul="max", **suite):
    return {"id": "P1", "commit": "abc", "jour": "2027-03-01", "calcul": calcul, "valeurs": valeurs} | suite


def dossier(p=None, sens="max", seuil=10, bloquante=True, **suite):
    """Un dossier d'une seule exigence."""
    return {"commit": "abc", "jour": "2027-03-02", "validite_jours": 7, "preuves": [p] if p else [],
            "exigences": [{"id": "E1", "bloquante": bloquante, "sens": sens, "seuil": seuil, "preuve": "P1" if p else None}], "menaces": [], "decisions": []} | suite


def menace(v=2, g=3, exigence=None, par=None):
    return {"id": "M1", "vraisemblance": v, "gravite": g, "exigence": exigence, "acceptee_par": par}


class Recette(unittest.TestCase):
    def premiere(self, d):
        return lancer(d)[0][0]

    def erreur(self, d, message):
        self.assertEqual(lancer(d), ([{"erreur": message}], 2))

    def change(self, chemin, valeur):
        d = copy.deepcopy(EXEMPLE)
        o = d
        for c in chemin[:-1]:
            o = o[c]
        if valeur is ...:
            del o[chemin[-1]]
        else:
            o[chemin[-1]] = valeur
        return d

    # ---- L'exemple entier ----
    def test_exemple(self):
        lignes, code = lancer(EXEMPLE)
        self.assertEqual(code, 1)
        self.assertEqual([l.get("etat") for l in lignes[:-1]], ["tenue", "tenue", "tenue", "périmée", "sans preuve", "couverte", "acceptée", "ouverte", "étayée", "sans alternative"])
        self.assertEqual(lignes[-1], {"verdict": "à compléter", "tenues": 3, "exigences": 5, "ouvertes": 1, "reste": ["E4", "E5", "M3", "D2"]})
        self.assertEqual(lignes[0], {"exigence": "E1", "etat": "tenue", "mesure": 3420, "raison": "attendu : 4000 au plus"})

    def test_ordre_des_champs(self):
        r = subprocess.run(COMMANDE, cwd=SOLUTION, input=json.dumps(EXEMPLE).encode(), capture_output=True)
        self.assertEqual([list(json.loads(l)) for l in r.stdout.splitlines()][5], ["menace", "risque", "etat"])

    # ---- Les seuils ----
    def test_seuil_exact(self):
        self.assertEqual(self.premiere(dossier(preuve([10])))["etat"], "tenue")
        self.assertEqual(self.premiere(dossier(preuve([11])))["etat"], "manquée")
        self.assertEqual(self.premiere(dossier(preuve([10]), "min"))["etat"], "tenue")
        self.assertEqual(self.premiere(dossier(preuve([9]), "min")), {"exigence": "E1", "etat": "manquée", "mesure": 9, "raison": "attendu : 10 au moins"})

    def test_calculs(self):
        v = [7, 0, 3, 9, 3]
        for calcul, attendu in (("max", 9), ("min", 0), ("somme", 22), ("part", 800), ("p50", 3)):
            self.assertEqual(self.premiere(dossier(preuve(v, calcul)))["mesure"], attendu, calcul)

    def test_part_arrondie_vers_le_bas(self):
        self.assertEqual(self.premiere(dossier(preuve([1, 1, 0], "part")))["mesure"], 666)

    def test_mediane_paire(self):
        self.assertEqual(self.premiere(dossier(preuve([1, 2, 3, 4], "p50")))["mesure"], 2)

    def test_p95(self):
        for n, attendu in ((20, 19), (21, 20), (40, 38), (100, 95)):
            self.assertEqual(self.premiere(dossier(preuve(list(range(n, 0, -1)), "p95")))["mesure"], attendu, n)

    def test_p95_trop_court(self):
        self.assertEqual(self.premiere(dossier(preuve([1] * 19, "p95"))), {"exigence": "E1", "etat": "sans preuve", "mesure": None, "raison": "20 mesures au moins, 19 reçues"})

    def test_grands_nombres(self):
        self.assertEqual(self.premiere(dossier(preuve([10**12, 10**12 - 1], "somme"), seuil=10**15))["mesure"], 2 * 10**12 - 1)

    # ---- L'âge de la preuve ----
    def test_autre_version(self):
        self.assertEqual(self.premiere(dossier(preuve([1], commit="def"))), {"exigence": "E1", "etat": "périmée", "mesure": None, "raison": "mesurée sur def"})

    def test_age(self):
        for jour, etat in (("2027-03-02", "tenue"), ("2027-02-23", "tenue"), ("2027-02-22", "périmée")):
            self.assertEqual(self.premiere(dossier(preuve([1], jour=jour)))["etat"], etat, jour)
        self.assertEqual(self.premiere(dossier(preuve([1], jour="2027-02-22")))["raison"], "mesurée il y a 8 jours")

    def test_annee_bissextile(self):
        self.assertEqual(self.premiere(dossier(preuve([1], jour="2028-02-28"), jour="2028-03-10"))["raison"], "mesurée il y a 11 jours")
        self.assertEqual(self.premiere(dossier(preuve([1], jour="2026-12-31"), jour="2027-12-31"))["raison"], "mesurée il y a 365 jours")

    def test_futur(self):
        self.assertEqual(self.premiere(dossier(preuve([1], jour="2027-03-03")))["raison"], "datée du futur")

    def test_version_avant_date(self):
        self.assertEqual(self.premiere(dossier(preuve([1] * 3, "p95", commit="def", jour="2020-01-01")))["raison"], "mesurée sur def")

    # ---- Les menaces ----
    def etat_menace(self, d):
        return lancer(d)[0][1]["etat"]

    def test_menace_couverte(self):
        bon, mauvais = preuve([1]), preuve([99])
        self.assertEqual(self.etat_menace(dossier(bon, menaces=[menace(5, 5, "E1")])), "couverte")
        self.assertEqual(self.etat_menace(dossier(mauvais, menaces=[menace(1, 1, "E1")])), "ouverte")

    def test_menace_acceptee(self):
        self.assertEqual(self.etat_menace(dossier(menaces=[menace(2, 5, None, "Léa")])), "acceptée")
        self.assertEqual(self.etat_menace(dossier(menaces=[menace(3, 5, None, "Léa")])), "ouverte")      # Trop grave pour une seule signature.
        self.assertEqual(self.etat_menace(dossier(menaces=[menace(1, 1, None, "")])), "ouverte")

    # ---- Les décisions ----
    def test_decisions(self):
        for p, ecartes, exigences, etat in ((preuve([1]), ["autre"], ["E1"], "étayée"), (preuve([99]), ["autre"], ["E1"], "à revoir"), (preuve([1]), ["autre"], [], "à revoir"), (preuve([1]), [], ["E1"], "sans alternative")):
            self.assertEqual(self.etat_menace(dossier(p, decisions=[{"id": "D1", "ecartes": ecartes, "exigences": exigences}])), etat)

    def test_decision_a_moitie_prouvee(self):
        d = dossier(preuve([1]), decisions=[{"id": "D1", "ecartes": ["autre"], "exigences": ["E1", "E2"]}])
        d["exigences"].append({"id": "E2", "bloquante": False, "sens": "min", "seuil": 5, "preuve": "P1"})
        self.assertEqual(lancer(d)[0][2]["etat"], "à revoir")

    # ---- Le verdict ----
    def verdict(self, d):
        lignes, code = lancer(d)
        return lignes[-1]["verdict"], code

    def test_recevable(self):
        self.assertEqual(self.verdict(dossier(preuve([1]), menaces=[menace(5, 5, "E1")])), ("recevable", 0))

    def test_refus(self):
        self.assertEqual(self.verdict(dossier(preuve([99]))), ("refusé", 1))
        self.assertEqual(self.verdict(dossier(preuve([99]), bloquante=False)), ("à compléter", 1))
        self.assertEqual(self.verdict(dossier(preuve([1]), menaces=[menace(3, 5)])), ("refusé", 1))
        self.assertEqual(self.verdict(dossier(preuve([1]), menaces=[menace(2, 5)])), ("à compléter", 1))

    def test_sans_preuve_n_est_pas_un_refus(self):
        self.assertEqual(self.verdict(dossier()), ("à compléter", 1))
        self.assertEqual(self.verdict(dossier(preuve([1], commit="x"))), ("à compléter", 1))

    def test_refus_malgre_la_suite(self):
        d = dossier(preuve([99]))
        d["exigences"].append({"id": "E2", "bloquante": True, "sens": "max", "seuil": 100, "preuve": "P1"})
        self.assertEqual(self.verdict(d)[0], "refusé")

    def test_exigences_manquees_dans_le_reste(self):
        self.assertEqual(lancer(dossier(preuve([99]), menaces=[menace()]))[0][-1], {"verdict": "refusé", "tenues": 0, "exigences": 1, "ouvertes": 1, "reste": ["E1", "M1"]})

    # ---- Un dossier mal rempli ----
    def test_illisible(self):
        for entree in (b"", b"{", b"[]", b"3", b"null", b"[" * 100000):
            self.erreur(entree, "illisible")

    def test_champs_invalides(self):
        for chemin, valeur, nom in ((["commit"], "", "commit"), (["jour"], "2027-02-30", "jour"), (["jour"], "2027-W03-5", "jour"), (["jour"], "15/01/2027", "jour"), (["jour"], "2027-01-15 ", "jour"),
                                    (["validite_jours"], -1, "validite_jours"), (["validite_jours"], True, "validite_jours"), (["validite_jours"], 1.5, "validite_jours"), (["validite_jours"], ..., "validite_jours"),
                                    (["preuves"], {}, "preuves"), (["decisions"], ..., "decisions"), (["preuves", 1], 3, "preuves[1]"), (["preuves", 0, "calcul"], "moyenne", "preuves[0].calcul"),
                                    (["preuves", 0, "valeurs"], [], "preuves[0].valeurs"), (["preuves", 0, "valeurs"], [1, "2"], "preuves[0].valeurs"), (["preuves", 0, "valeurs"], [-1], "preuves[0].valeurs"),
                                    (["exigences", 2, "sens"], "plus", "exigences[2].sens"), (["exigences", 0, "seuil"], "4000", "exigences[0].seuil"), (["exigences", 0, "seuil"], None, "exigences[0].seuil"),
                                    (["exigences", 0, "bloquante"], 1, "exigences[0].bloquante"), (["exigences", 0, "preuve"], ..., "exigences[0].preuve"), (["exigences", 0, "preuve"], 3, "exigences[0].preuve"),
                                    (["menaces", 0, "gravite"], 6, "menaces[0].gravite"), (["menaces", 0, "vraisemblance"], 0, "menaces[0].vraisemblance"), (["menaces", 0, "acceptee_par"], 1, "menaces[0].acceptee_par"),
                                    (["decisions", 0, "ecartes"], [""], "decisions[0].ecartes"), (["decisions", 0, "exigences"], None, "decisions[0].exigences")):
            with self.subTest(chemin=chemin, valeur=valeur):
                self.erreur(self.change(chemin, valeur), f"champ invalide : {nom}")

    def test_doubles_et_inconnus(self):
        self.erreur(self.change(["preuves", 1, "id"], "P-charge"), "double : P-charge")
        self.erreur(self.change(["menaces", 2, "id"], "M1"), "double : M1")
        self.erreur(self.change(["exigences", 0, "preuve"], "P9"), "inconnu : P9")
        self.erreur(self.change(["menaces", 0, "exigence"], "P-charge"), "inconnu : P-charge")
        self.erreur(self.change(["decisions", 0, "exigences"], ["E1", "E9"]), "inconnu : E9")

    def test_meme_nom_dans_deux_listes(self):
        self.assertEqual(lancer(dossier(preuve([1], id="P1"), menaces=[menace(exigence="E1") | {"id": "E1"}]))[1], 0)

    def test_aucune_exigence(self):
        self.erreur(dossier(exigences=[]), "aucune exigence")

    def test_premier_defaut_seulement(self):
        d = self.change(["exigences", 0, "seuil"], None)
        d["menaces"] = 3
        self.erreur(d, "champ invalide : exigences[0].seuil")

    def test_octets_etranges(self):
        self.erreur(json.dumps(dossier(preuve([1]))).encode().replace(b'"id": "E1"', b'"id": "E\xff"'), "illisible")
        self.assertEqual(lancer(dossier(preuve([1], commit="é\n\"")) | {"commit": "é\n\""})[1], 0)


if __name__ == "__main__":
    unittest.main()
