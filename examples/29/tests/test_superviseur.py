"""Le contrat du superviseur, commun aux six langages. SOLUTION=dossier python3 -m unittest"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", pathlib.Path(__file__).resolve().parents[1] / "solution/python3")).resolve()
POLITIQUE = {
    "boucle": 3, "promotion": {"reussites": 2},
    "outils": {"lire": {"classe": "lecture"}, "etat": {"classe": "lecture"}, "regler": {"classe": "reversible", "inverse": "remettre"},
               "relancer": {"classe": "reversible", "inverse": "relancer"}, "effacer": {"classe": "irreversible"}},
    "agents": {f"n{n}": {"niveau": n, "plafond": 5, "perimetre": ["web-*", "base"], "budget": {"actions": 8, "jetons": 1000, "secondes": 60}} for n in range(1, 6)}
    | {"nu": {"niveau": 4, "plafond": 4, "perimetre": [], "budget": {"actions": 8, "jetons": 1000, "secondes": 60}},
       "curieux": {"niveau": 5, "plafond": 5, "perimetre": ["web-1"], "voir": ["ba*"], "budget": {"actions": 8, "jetons": 1000, "secondes": 60}}}}


class Superviseur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(["make", "-s", "construire"], cwd=SOLUTION, check=True)
        cls.commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, check=True, capture_output=True, text=True).stdout.split()

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.journal, self.politique = pathlib.Path(d.name, "journal.jsonl"), pathlib.Path(d.name, "politique.json")
        self.politique.write_text(json.dumps(POLITIQUE), encoding="utf-8")

    def lancer(self, *ordres, code=0):
        """Chaque lancement est un nouveau programme : il ne sait que ce que dit le journal."""
        entree = "".join((o if isinstance(o, str) else json.dumps(o, ensure_ascii=False)) + "\n" for o in ordres)
        r = subprocess.run(self.commande, cwd=SOLUTION, input=entree.encode(), capture_output=True, timeout=60,
                           env=os.environ | {"POLITIQUE": str(self.politique), "JOURNAL": str(self.journal)})
        self.assertEqual(r.returncode != 0, code != 0, r.stderr.decode())
        return [json.loads(l) for l in r.stdout.decode().splitlines()]

    @staticmethod
    def agir(outil, cible="web-1", mission="m", t=1, **plus):
        return {"agir": mission, "outil": outil, "cible": cible, "t": t} | plus

    @staticmethod
    def ouvrir(agent="n4", mission="m", t=0):
        return {"ouvrir": mission, "agent": agent, "t": t}

    @staticmethod
    def fait(n, ok=True, t=1, **plus):
        return {"resultat": n, "ok": ok, "t": t} | plus

    def verdicts(self, *ordres):
        return [r.get("verdict", r.get("erreur")) for r in self.lancer(*ordres)]

    # ---- Niveaux et périmètre ----
    def test_niveaux(self):
        attendu = {1: ["demander", "refuser", "refuser"], 2: ["faire", "demander", "refuser"], 3: ["faire", "demander", "demander"],
                   4: ["faire", "faire", "demander"], 5: ["faire", "faire", "faire"]}
        for n, v in attendu.items():
            with self.subTest(niveau=n):
                r = self.lancer(self.ouvrir(f"n{n}", f"m{n}"), *[self.agir(o, mission=f"m{n}") for o in ("lire", "regler", "effacer")])
                self.assertEqual(r[0], {"niveau": n})
                self.assertEqual([x["verdict"] for x in r[1:]], v)
                self.assertEqual([x["raison"] for x in r[1:] if x["verdict"] != "faire"],
                                 [f"niveau {n}, action {c}" for c, x in zip(("lecture", "reversible", "irreversible"), v) if x != "faire"])

    def test_perimetre(self):
        r = self.lancer(self.ouvrir("n5"), *[self.agir("lire", c) for c in ("web-", "base", "base-2", "we", "intraweb-1")])
        self.assertEqual([x["verdict"] for x in r[1:]], ["faire", "faire", "refuser", "refuser", "refuser"])
        self.assertEqual({x["raison"] for x in r[3:]}, {"hors du périmètre"})
        self.assertEqual(self.verdicts(self.ouvrir("nu", "x"), self.agir("lire", mission="x"))[1], "refuser")          # Aucun périmètre : aucun droit.

    def test_voir_sans_toucher(self):
        r = self.verdicts(self.ouvrir("curieux"), self.agir("lire", "base"), self.agir("lire"), self.agir("regler", "base"), self.agir("effacer", "base"), self.agir("lire", "file"))
        self.assertEqual(r[1:], ["faire", "faire", "refuser", "refuser", "refuser"])

    def test_outil_inconnu(self):
        _, r, suite = self.lancer(self.ouvrir("n5"), self.agir("formater"), self.fait(1))
        self.assertEqual(suite, {"erreur": "action refusee"})
        self.assertEqual((r["numero"], r["verdict"], r["raison"]), (1, "refuser", "outil inconnu"))

    # ---- Arrêts automatiques ----
    def test_boucle_de_lecture(self):
        r = self.lancer(self.ouvrir(), self.agir("lire", arguments="a"), self.fait(1), self.agir("lire", arguments="b"), self.agir("lire", arguments="a"), self.agir("lire", arguments="a"), self.agir("etat"))
        self.assertEqual([x.get("verdict") for x in r[1:]], ["faire", None, "faire", "faire", "arreter", None])
        self.assertEqual((r[5]["raison"], r[6]["erreur"]), ("boucle", "mission arretee"))

    def test_relire_apres_un_changement(self):
        """Lire, lire, agir, lire : ce n'est pas une boucle. Agir trois fois de la même façon en est une."""
        tour = lambda n: [self.agir("lire"), self.fait(n), self.agir("relancer"), self.fait(n + 1)]
        r = self.lancer(self.ouvrir(), *tour(1), *tour(3), self.agir("lire"), self.agir("lire"), self.agir("relancer"))
        self.assertEqual([x["verdict"] for x in r if "verdict" in x], ["faire"] * 6 + ["arreter"])
        self.assertEqual(r[-1]["raison"], "boucle")

    def test_changement_rate(self):
        """Une action ratée n'a rien changé : les lectures comptent toujours."""
        r = self.verdicts(self.ouvrir(), self.agir("lire"), self.agir("lire"), self.agir("regler"), self.fait(3, ok=False), self.agir("lire"))
        self.assertEqual(r[-1], "arreter")

    def test_refus_en_boucle(self):
        self.assertEqual(self.verdicts(self.ouvrir(), *[self.agir("lire", "voisin")] * 3)[1:], ["refuser", "refuser", "arreter"])

    def test_budgets(self):
        actions = [self.agir("lire", arguments=str(i)) for i in range(9)]
        r = self.lancer(self.ouvrir(), *actions)
        self.assertEqual((r[8]["verdict"], r[9]["verdict"], r[9]["raison"]), ("faire", "arreter", "budget : actions"))
        r = self.lancer(self.ouvrir(mission="j"), self.agir("lire", mission="j", jetons=600), self.agir("etat", mission="j", jetons=400), self.agir("lire", "base", mission="j", jetons=1))
        self.assertEqual([x["raison"] for x in r[1:]], ["", "", "budget : jetons"])
        r = self.lancer(self.ouvrir(mission="s", t=100), self.agir("lire", mission="s", t=160), self.agir("etat", mission="s", t=161))
        self.assertEqual([x["raison"] for x in r[1:]], ["", "budget : temps"])

    # ---- Accord et résultat ----
    def test_accord(self):
        r = self.lancer(self.ouvrir("n3"), self.agir("regler"), self.fait(1), {"accord": 1, "oui": True, "par": "ines", "t": 2}, {"accord": 1, "oui": True, "par": "ines", "t": 2}, self.fait(1),
                        self.agir("effacer"), {"accord": 2, "oui": False, "par": "ines", "t": 3}, self.fait(2), {"accord": 9, "oui": True, "par": "ines", "t": 3})
        self.assertEqual(r[2:], [{"erreur": "action attente"}, {"verdict": "faire"}, {"erreur": "action permise"}, {"note": True},
                                 {"numero": 2, "verdict": "demander", "raison": "niveau 3, action irreversible"}, {"verdict": "refuser"}, {"erreur": "action refusee"}, {"erreur": "action inconnue"}])

    # ---- Annuler ----
    def test_annuler(self):
        ordres = [self.ouvrir("n5"), self.agir("regler", "web-1"), self.fait(1, avant="2 Go"), self.agir("lire"), self.fait(2), self.agir("effacer", "base"), self.fait(3),
                  self.agir("relancer", "base"), self.fait(4), self.agir("regler", "web-2"), self.fait(5, ok=False)]
        self.lancer(*ordres)
        r, = self.lancer({"annuler": "m"})
        self.assertEqual(r, {"gestes": [{"numero": 4, "outil": "relancer", "cible": "base", "avant": ""}, {"numero": 1, "outil": "remettre", "cible": "web-1", "avant": "2 Go"}],
                             "irreversibles": [{"numero": 3, "outil": "effacer", "cible": "base"}]})
        self.assertEqual(self.lancer({"annulee": 4, "ok": True, "t": 5}, {"annulee": 1, "ok": False, "t": 5}, {"annulee": 4, "ok": True, "t": 5}, {"annulee": 3, "ok": True, "t": 5}, {"annulee": 1, "ok": True, "t": 6}),
                         [{"reste": 1}, {"reste": 1}, {"erreur": "action annulee"}, {"erreur": "action irréversible"}, {"reste": 0}])
        self.assertEqual(self.lancer({"annuler": "m"})[0]["gestes"], [])

    def test_annuler_une_seule_mission(self):
        self.lancer(self.ouvrir(), self.ouvrir("n5", "autre"), self.agir("regler"), self.agir("regler", mission="autre"), self.fait(1), self.fait(2))
        self.assertEqual([g["numero"] for g in self.lancer({"annuler": "autre"})[0]["gestes"]], [2])

    # ---- Fin, incident, promotion ----
    def reussir(self, agent, nom):
        return [self.ouvrir(agent, nom), {"fermer": nom, "reussie": True, "t": 1}]

    def test_fermer(self):
        r = self.lancer(self.ouvrir("n3"), self.agir("regler"), {"fermer": "m", "reussie": True, "t": 1}, {"accord": 1, "oui": True, "par": "ines", "t": 1}, {"fermer": "m", "reussie": True, "t": 1},
                        self.fait(1), {"fermer": "m", "reussie": False, "t": 1}, {"fermer": "m", "reussie": True, "t": 1}, self.agir("lire"))
        self.assertEqual([r[2], r[4], *r[6:]], [{"erreur": "une action est encore en cours"}] * 2 + [{"etat": "ratee"}, {"erreur": "mission ratee"}, {"erreur": "mission ratee"}])

    def test_promotion(self):
        monter = lambda a: {"promouvoir": a, "par": "ines", "t": 9}
        r = self.lancer(*self.reussir("n3", "a"), monter("n3"), *self.reussir("n3", "b"), monter("n3"), monter("n3"), *self.reussir("n4", "c"))
        self.assertEqual((r[2], r[5], r[6]), ({"erreur": "1 réussites de suite, il en faut 2"}, {"niveau": 4}, {"erreur": "0 réussites de suite, il en faut 2"}))
        self.assertEqual(self.lancer(*self.reussir("nu", "d"), *self.reussir("nu", "e"), monter("nu"))[-1], {"erreur": "plafond atteint : 4"})
        r = self.lancer(self.ouvrir("n4", "f"), {"fermer": "f", "reussie": False, "t": 1}, *self.reussir("n4", "g"), monter("n4"))
        self.assertEqual(r[-1], {"erreur": "1 réussites de suite, il en faut 2"})                                        # Un échec remet à zéro.

    def test_incident(self):
        """La mission a réussi. Le dégât se découvre après. L'agent descend quand même."""
        self.lancer(*self.reussir("n4", "a"), *self.reussir("n4", "b"))
        self.assertEqual(self.lancer({"incident": "b", "quoi": "service voisin arrêté", "t": 9}), [{"agent": "n4", "niveau": 3}])
        r = self.lancer({"etat": True}, self.ouvrir("n4", "c"), self.agir("regler", mission="c"), {"promouvoir": "n4", "par": "ines", "t": 9})
        self.assertEqual(r[0]["agents"]["n4"], {"niveau": 3, "suite": 0, "incidents": 1})
        self.assertEqual((r[2]["verdict"], r[3]["erreur"]), ("demander", "0 réussites de suite, il en faut 2"))
        self.assertEqual(self.lancer(*self.reussir("n1", "z"), {"incident": "z", "quoi": "x", "t": 9})[-1]["niveau"], 1)         # Jamais sous 1.
        self.lancer({"incident": "a", "quoi": "encore", "t": 10})
        self.assertEqual(self.lancer({"etat": True})[0]["agents"]["n4"], {"niveau": 2, "suite": 0, "incidents": 2})

    # ---- Arrêt d'urgence ----
    def test_arret(self):
        r = self.lancer(self.ouvrir("n3"), self.agir("lire"), self.agir("regler"), self.ouvrir("n5", "x"), self.agir("effacer", mission="x"), *self.reussir("n4", "finie"), {"arreter": "karim", "motif": "doute", "t": 5},
                        self.agir("lire"), {"accord": 2, "oui": True, "par": "ines", "t": 6}, self.ouvrir(mission="y"), self.fait(3))
        self.assertEqual(r[7], {"arretees": ["m", "x"], "en_cours": [1, 3]})
        self.assertEqual(r[8:], [{"erreur": "mission arretee"}, {"erreur": "mission arretee"}, {"erreur": "arrêt d'urgence, par karim"}, {"note": True}])

    def test_arret_survit_au_redemarrage(self):
        self.lancer(self.ouvrir(), {"arreter": "karim", "motif": "doute", "t": 5})
        r = self.lancer(self.ouvrir(mission="b"), {"reprendre": "karim", "t": 6}, {"reprendre": "ines", "t": 7}, {"reprendre": "ines", "t": 7}, self.ouvrir(mission="b"), {"etat": True})
        self.assertEqual([x.get("erreur") for x in r], ["arrêt d'urgence, par karim", "une autre personne doit décider de la reprise", None, "aucun arrêt en cours", None, None])
        self.assertEqual((r[5]["arret"], r[5]["missions"]), (None, {"m": "arretee", "b": "ouverte"}))

    # ---- Journal et ordres ----
    def test_journal(self):
        self.lancer(self.ouvrir(), self.agir("lire", arguments="« é »"), "pas du json", self.agir("lire", mission="absente"), {"annuler": "m"}, {"etat": True})
        faits = [json.loads(l) for l in self.journal.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([f["fait"] for f in faits], ["mission", "action"])                                              # Lire l'état ou se tromper n'écrit rien.
        self.assertEqual({k: faits[1][k] for k in ("t", "mission", "outil", "cible", "arguments", "verdict")}, {"t": 1, "mission": "m", "outil": "lire", "cible": "web-1", "arguments": "« é »", "verdict": "faire"})

    def test_journal_abime(self):
        self.lancer(self.ouvrir())
        self.journal.write_bytes(self.journal.read_bytes() + b'{"fait": "arr\n')
        self.lancer({"etat": True}, code=2)

    def test_memoire_entre_deux_lancements(self):
        for i in range(2):
            self.lancer(*([self.ouvrir()] if i == 0 else []), self.agir("lire"))
        self.assertEqual(self.lancer(self.agir("lire"))[0], {"numero": 3, "verdict": "arreter", "raison": "boucle"})

    def test_ordres_refuses(self):
        self.lancer(self.ouvrir())
        avant = self.journal.read_bytes()
        r = self.lancer("{", "[1]", "{}", {"ouvrir": "m", "agent": "n4", "t": 1}, {"ouvrir": "z", "agent": "inconnu", "t": 1}, {"ouvrir": "z", "agent": "n4"}, {"ouvrir": "", "agent": "n4", "t": 1},
                        self.agir("lire", t=-1), self.agir("lire", jetons=-5), self.agir("lire", arguments=3), {"agir": "m", "outil": "lire", "t": 1}, {"resultat": 1, "ok": 1, "t": 1}, {"resultat": True, "ok": True, "t": 1}, {"resultat": 0, "ok": True, "t": 1},
                        {"annuler": "z"}, {"promouvoir": "z", "par": "ines", "t": 1})
        self.assertEqual([x["erreur"] for x in r], ["ordre illisible", "ordre inconnu", "ordre inconnu", "mission déjà ouverte", "agent inconnu", "champ invalide : t", "champ invalide : ouvrir",
                                                   "champ invalide : t", "champ invalide : jetons", "champ invalide : arguments", "champ invalide : cible", "champ invalide : ok", "champ invalide : resultat", "action inconnue", "mission inconnue", "agent inconnu"])
        self.assertEqual(self.journal.read_bytes(), avant)


if __name__ == "__main__":
    unittest.main()
