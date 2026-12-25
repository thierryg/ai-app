"""Tests communs du service de prévision. Une demande par ligne en entrée, une réponse par ligne en sortie."""
import copy
import json
import math
import os
import pathlib
import shlex
import struct
import subprocess
import tempfile
import threading
import unittest

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", pathlib.Path(__file__).parents[1] / "solution/python3"))
DONNEES = pathlib.Path(__file__).parents[1] / "donnees"
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True, check=True).stdout)
NOMS = ["utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection", "role_base", "role_journaux", "role_sauvegardes", "role_fichiers"]


def modele(variable="projection", seuil=90.0, **suite):
    """Un seul arbre, une seule question : la probabilité se vérifie à la main."""
    m = {"format": 1, "version": "essai", "variables": NOMS, "depart": -1.0, "pas": 0.5, "seuil": 0.5,
         "arbres": [{"variable": [NOMS.index(variable), -2, -2], "seuil": [seuil, -2.0, -2.0], "gauche": [1, -1, -1], "droite": [2, -1, -1], "valeur": [0.0, -2.0, 6.0]}],
         "reference": {"utilise": {"bornes": [25.0, 50.0, 75.0], "parts": [0.25, 0.25, 0.25, 0.25]}}}
    return {**m, **suite}


BAS, HAUT = 1 / (1 + math.exp(2.0)), 1 / (1 + math.exp(-2.0))


def demande(utilise=(10, 11, 12, 13, 14, 15, 16, 17), ecrit=1.0, role="base", capacite=100, debut=1, **suite):
    return {"disque": "d1", "role": role, "capacite_gio": capacite,
            "mesures": [{"jour": debut + i, "utilise_pct": u, "ecrit_gio": ecrit} for i, u in enumerate(utilise)], **suite}


def plat(u, **suite):
    return demande((u,) * 8, **suite)


class Prevoir(unittest.TestCase):
    def lancer(self, lignes, m=None, code=0):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d) / "modele.json"
            chemin.write_text(m if isinstance(m, str) else json.dumps(m or modele()), encoding="utf-8")
            texte = "".join((x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)) + "\n" for x in lignes)
            r = subprocess.run(COMMANDE, input=texte.encode(), capture_output=True, cwd=SOLUTION, env={**os.environ, "MODELE": str(chemin)}, timeout=60)
        self.assertEqual(r.returncode, code, r.stderr.decode()[-2000:])
        return [json.loads(x) for x in r.stdout.decode().splitlines()]

    def une(self, d, m=None):
        reponse, bilan = self.lancer([d], m)
        return reponse

    def refuse(self, d, code):
        self.assertEqual(self.une(d), {"refus": code, "ligne": 1})

    # ---- Le calcul ----

    def test_comme_scikit_learn(self):
        """Le vrai modèle, et les réponses calculées par scikit-learn. Le même nombre, dans tous les langages."""
        lignes = (DONNEES / "demandes.jsonl").read_text(encoding="utf-8").splitlines()
        attendus = json.loads((DONNEES / "attendus.json").read_text())
        reponses = self.lancer(lignes, (DONNEES / "modele.json").read_text())
        self.assertEqual(len(reponses), len(lignes) + 1)
        for numero, (r, a) in enumerate(zip(reponses, attendus), 1):
            if isinstance(a, str):
                self.assertEqual(r, {"refus": a, "ligne": numero})
            else:
                self.assertAlmostEqual(r["probabilite"], a, delta=1e-12, msg=f"ligne {numero}")

    def test_forme_de_la_reponse(self):
        r = self.une(plat(50))
        self.assertAlmostEqual(r.pop("probabilite"), BAS, delta=1e-12)
        self.assertEqual(r, {"disque": "d1", "alerte": False, "regle": False, "version": "essai"})
        r = self.une(plat(89))
        self.assertAlmostEqual(r["probabilite"], HAUT, delta=1e-12)
        self.assertEqual((r["alerte"], r["regle"]), (True, True))

    def test_chaque_variable(self):
        """Un seuil juste au-dessous, un autre juste au-dessus de la valeur calculée à la main."""
        d = demande((10, 11, 12, 30, 31, 32, 30, 34), ecrit=3.0, capacite=200, role="journaux")
        for nom, valeur in {"utilise": 34, "pente_1": 4, "pente_7": 24 / 7, "hausse_max": 18, "ecrit_pct": 1.5, "projection": 44.5, "role_journaux": 1, "role_base": 0}.items():
            with self.subTest(nom):
                self.assertAlmostEqual(self.une(d, modele(nom, valeur - 0.01))["probabilite"], HAUT, delta=1e-12)
                self.assertAlmostEqual(self.une(d, modele(nom, valeur + 0.01))["probabilite"], BAS, delta=1e-12)

    def test_le_premier_jour_n_ecrit_pas(self):
        """Sept écarts entre huit jours : ce qui a été écrit le premier jour est déjà dans la première mesure."""
        d = plat(50, ecrit=0)
        d["mesures"][0]["ecrit_gio"] = 700
        self.assertFalse(self.une(d)["regle"])

    def test_egal_au_seuil_va_a_gauche(self):
        self.assertAlmostEqual(self.une(plat(50), modele("utilise", 50.0))["probabilite"], BAS, delta=1e-12)

    def test_nombres_de_32_bits(self):
        """scikit-learn arrondit la variable à 32 bits, pas le seuil. 33,3 devient 33,29999923… et passe à gauche."""
        petit = struct.unpack("f", struct.pack("f", 33.3))[0]
        self.assertLess(petit, 33.3)
        milieu = (petit + 33.3) / 2
        self.assertAlmostEqual(self.une(plat(33.3), modele("utilise", milieu))["probabilite"], BAS, delta=1e-12)

    def test_la_regle_ne_depend_pas_du_modele(self):
        r = self.une(plat(83, ecrit=1.0), modele("projection", 1000.0))      # 83 + 7 = 90 tout juste.
        self.assertEqual((r["regle"], r["alerte"]), (True, False))

    def test_alerte_au_seuil_du_modele(self):
        self.assertTrue(self.une(plat(50), modele(seuil=0.5, depart=0.0, arbres=[]))["alerte"])

    def test_plusieurs_arbres_s_ajoutent(self):
        m = modele()
        m["arbres"] = m["arbres"] * 3
        self.assertAlmostEqual(self.une(plat(50), m)["probabilite"], 1 / (1 + math.exp(4)), delta=1e-12)

    def test_grands_nombres(self):
        for depart, attendu in ((-800.0, 0.0), (800.0, 1.0)):
            self.assertAlmostEqual(self.une(plat(50), modele(depart=depart))["probabilite"], attendu, delta=1e-12)

    # ---- Le contrat ----

    def test_json(self):
        for ligne in ("bonjour", "[1, 2]", "12", "null", '{"disque": "d1"', json.dumps(plat(50)).replace("50", "NaN", 1), json.dumps(plat(50)) + " x"):
            with self.subTest(ligne[:20]):
                self.refuse(ligne, "json")

    def test_champ(self):
        for cle in ("disque", "role", "capacite_gio", "mesures"):
            d = plat(50)
            del d[cle]
            self.refuse(d, "champ")
        for changement in ({"disque": ""}, {"disque": 3}, {"role": None}, {"capacite_gio": "100"}, {"capacite_gio": True}, {"mesures": {}}, {"mesures": [1] * 8}):
            with self.subTest(changement):
                self.refuse({**plat(50), **changement}, "champ")
        for cle, valeur in (("jour", 3.5), ("jour", "3"), ("utilise_pct", None), ("utilise_pct", False), ("ecrit_gio", "1")):
            with self.subTest(cle=cle, valeur=valeur):
                d = plat(50)
                d["mesures"][2][cle] = valeur
                self.refuse(d, "champ")

    def test_role(self):
        self.refuse(plat(50, role="cache"), "role")
        self.refuse(plat(50, role="Base"), "role")

    def test_historique(self):
        self.refuse(demande((50,) * 7), "historique")
        self.refuse(demande(()), "historique")

    def test_trou(self):
        for jours in ((1, 2, 3, 5, 6, 7, 8, 9), (1, 2, 3, 3, 4, 5, 6, 7), (8, 7, 6, 5, 4, 3, 2, 1)):
            d = plat(50)
            for m, j in zip(d["mesures"], jours):
                m["jour"] = j
            self.refuse(d, "trou")

    def test_valeur(self):
        self.refuse(plat(50, capacite=0), "valeur")
        self.refuse(plat(50, capacite=-5), "valeur")
        self.refuse(plat(50, ecrit=-1), "valeur")
        self.refuse(demande((50,) * 7 + (100.1,)), "valeur")
        self.refuse(demande((-0.1,) + (50,) * 7), "valeur")
        self.assertIn("probabilite", self.une(plat(100, ecrit=0)))

    def test_unite(self):
        self.refuse(demande([0.5 + i / 20 for i in range(8)]), "unite")
        self.refuse(plat(1), "unite")
        self.assertIn("probabilite", self.une(demande((0.5,) * 7 + (1.5,))))    # Un disque presque vide, qui se remplit.

    def test_l_ordre_des_controles(self):
        """Le premier défaut trouvé est annoncé, toujours dans le même ordre."""
        self.refuse(plat(50, role="cache", capacite="x"), "champ")
        self.refuse(demande((500,) * 3, role="cache"), "role")
        self.refuse(demande((500,) * 3), "historique")
        d = demande((500,) * 8)
        d["mesures"][3]["jour"] = 77
        self.refuse(d, "trou")
        self.refuse(plat(0.5, capacite=0), "valeur")

    def test_seuls_les_huit_derniers_jours_comptent(self):
        d = demande((500, 1, 1) + (50,) * 8)
        d["mesures"][0]["jour"] = -40
        self.assertIn("probabilite", self.une(d))

    def test_ce_qui_est_permis(self):
        d = plat(50, commentaire={"a": [1]}, disque="stockage-été/数据")
        for m in d["mesures"]:
            m["jour"] = float(m["jour"])
        self.assertEqual(self.une(d)["disque"], "stockage-été/数据")

    # ---- Le bilan ----

    def test_bilan(self):
        lignes = [plat(10), plat(30), plat(60), plat(89), "non", plat(50, role="x"), "", "   ", "non"]
        *reponses, bilan = self.lancer(lignes)
        self.assertEqual(len(reponses), 7)
        self.assertEqual(reponses[-1], {"refus": "json", "ligne": 7})
        b = bilan["bilan"]
        self.assertEqual({k: b[k] for k in ("lues", "acceptees", "alertes", "refus", "version")},
                         {"lues": 7, "acceptees": 4, "alertes": 1, "refus": {"json": 2, "role": 1}, "version": "essai"})
        self.assertAlmostEqual(b["psi"]["utilise"], 0, delta=1e-12)

    def test_psi(self):
        """À la main : 25 % attendus partout, on reçoit 50 %, 50 %, rien, rien."""
        b = self.lancer([plat(10)] * 100 + [plat(25)] * 50 + [plat(50)] * 150)[-1]["bilan"]       # 25 et 50 sont des bornes : à gauche.
        attendu = 2 * (0.25 * math.log(2)) + 2 * (1e-4 - 0.25) * math.log(1e-4 / 0.25)
        self.assertAlmostEqual(b["psi"]["utilise"], attendu, delta=1e-9)
        self.assertEqual(b["etat"], "derive")

    def test_psi_d_une_case_jamais_vue(self):
        """Rien n'était attendu sous 25. Le plancher évite une division par zéro, et donne un écart fini."""
        m = modele(reference={"utilise": {"bornes": [25.0], "parts": [0.0, 1.0]}})
        b = self.lancer([plat(10)] * 100 + [plat(50)] * 100, m)[-1]["bilan"]
        self.assertAlmostEqual(b["psi"]["utilise"], (0.5 - 1e-4) * math.log(0.5 / 1e-4) + (0.5 - 1) * math.log(0.5), delta=1e-9)

    def test_etats(self):
        egal = [plat(u) for u in (10, 30, 60, 80)]
        self.assertEqual(self.lancer([])[-1]["bilan"], {"lues": 0, "acceptees": 0, "alertes": 0, "refus": {}, "psi": {}, "etat": "vide", "version": "essai"})
        for lignes, etat in ((egal * 49 + [plat(10)] * 3, "trop_peu"), (egal * 50, "stable"), (egal * 95 + ["x"] * 20, "stable"),
                             (egal * 95 + ["x"] * 21, "contrat"), (["x"], "contrat"), ([plat(10)] * 199, "trop_peu"), ([plat(10)] * 200, "derive")):
            with self.subTest(etat=etat, lignes=len(lignes)):
                self.assertEqual(self.lancer(lignes)[-1]["bilan"]["etat"], etat)
        self.assertEqual(self.lancer(["x"])[-1]["bilan"]["psi"], {})

    # ---- Le programme ----

    def test_repond_sans_attendre_la_fin(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d) / "modele.json"
            chemin.write_text(json.dumps(modele()))
            p = subprocess.Popen(COMMANDE, stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=SOLUTION, env={**os.environ, "MODELE": str(chemin)})
            garde = threading.Timer(30, p.kill)
            garde.start()
            try:
                for _ in range(2):
                    p.stdin.write(json.dumps(plat(50)).encode() + b"\n")
                    p.stdin.flush()
                    self.assertIn(b"probabilite", p.stdout.readline())
                p.stdin.close()
                self.assertIn(b"bilan", p.stdout.readline())
                self.assertEqual(p.wait(), 0)
            finally:
                garde.cancel()
                p.kill()
                p.wait()
                p.stdout.close()

    def test_longue_demande(self):
        self.assertIn("probabilite", self.une(demande([20 + (i % 50) for i in range(20000)])))

    def test_modele_refuse(self):
        def abime(changement):
            m = modele()
            changement(m, m["arbres"][0])
            return copy.deepcopy(m)
        mauvais = {"illisible": "{", "autres variables": modele(variables=NOMS[::-1]), "autre format": modele(format=2),
                   "hors du tableau": abime(lambda m, a: a.update(droite=[9, -1, -1])), "sans fin": abime(lambda m, a: a.update(gauche=[0, -1, -1])),
                   "variable inconnue": abime(lambda m, a: a.update(variable=[10, -2, -2])), "arbre incomplet": abime(lambda m, a: a.update(valeur=[1.0]))}
        for nom, m in mauvais.items():
            with self.subTest(nom):
                self.assertEqual(self.lancer([plat(50)], m, code=2), [])


if __name__ == "__main__":
    unittest.main()
