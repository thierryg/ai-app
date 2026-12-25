"""Le contrat du veilleur, commun aux six langages. SOLUTION=dossier python3 -m unittest"""
import json
import os
import pathlib
import subprocess
import tempfile
import unittest

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", pathlib.Path(__file__).resolve().parents[1] / "solution/python3")).resolve()
SEMAINE, HEURE = 7 * 86400, 3600
TOPOLOGIE = {
    "services": {"web": ["api"], "site": ["api"], "api": ["base", "cache"], "base": ["disque"], "file": ["disque"], "cache": [], "disque": [], "seul": [], "loin": ["seul"]},
    "reglages": {"seuil": 6, "suite": 3, "minimum": 4, "memoire": 4, "plancher": 0.05, "fenetre": 600, "retard": 120, "marge": 20, "causes": 5},
    "maintenances": [{"nom": "sauvegarde", "services": ["disque", "file"], "debut": 6 * 86400 + 7200, "duree": 3600}],
    "runbooks": [{"nom": "RB-1", "service": "base", "alerte": "connexions", "outil": "redemarrer"}, {"nom": "RB-2", "service": "base", "alerte": "latence", "outil": "regler"}]}


def alerte(service, t, nom="latence"):
    return {"alerte": nom, "service": service, "t": t}


def mesure(v, t, service="web", nom="latence"):
    return {"mesure": nom, "service": service, "t": t, "v": v}


BILAN = {"bilan": True}


class Veilleur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(["make", "-s", "construire"], cwd=SOLUTION, check=True)
        cls.commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, check=True, capture_output=True, text=True).stdout.split()

    def lancer(self, *evenements, **reglages):
        t = TOPOLOGIE | {"reglages": TOPOLOGIE["reglages"] | reglages}
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d, "topologie.json")
            chemin.write_text(json.dumps(t), encoding="utf-8")
            entree = "".join((e if isinstance(e, str) else json.dumps(e, ensure_ascii=False)) + "\n" for e in evenements)
            r = subprocess.run(self.commande, cwd=SOLUTION, input=entree.encode(), capture_output=True, timeout=60, env=os.environ | {"TOPOLOGIE": str(chemin)})
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        return [json.loads(l) for l in r.stdout.decode().splitlines()]

    def incidents(self, *evenements, **reglages):
        return self.lancer(*evenements, BILAN, **reglages)[-1]["incidents"]

    def cause(self, incident, service):
        return next(c for c in incident["causes"] if c["service"] == service)

    # ---- Détecter ----
    @staticmethod
    def habitude(semaines=4, valeurs=(98, 100, 102), a=0):
        """Trois points par semaine, à la même heure."""
        return [mesure(v, s * SEMAINE + a + i * 300) for s in range(semaines) for i, v in enumerate(valeurs)]

    def test_anomalie(self):
        t = 4 * SEMAINE
        r = self.lancer(*self.habitude(), *[mesure(200, t + i * 300) for i in range(5)])
        self.assertEqual(r, [{"alerte": "latence", "service": "web", "t": t + 600, "v": 200, "attendu": 100, "ecart": 20}])     # Au troisième point, et une seule fois.

    def test_chute(self):
        r = self.lancer(*self.habitude(), *[mesure(12.5, 4 * SEMAINE + i * 300) for i in range(3)])
        self.assertEqual([(x["v"], x["ecart"]) for x in r], [(12.5, -17.5)])

    def test_un_pic_isole(self):
        self.assertEqual(self.lancer(*self.habitude(), *[mesure(v, 4 * SEMAINE + i * 300) for i, v in enumerate((200, 200, 100, 200, 200, 100))]), [])

    def test_l_habitude_du_dimanche(self):
        """200 le lundi à 0 h est étrange. 200 le dimanche à 0 h est normal, s'il l'a toujours été."""
        dimanche = 6 * 86400
        passe = sorted(self.habitude() + self.habitude(valeurs=(198, 200, 202), a=dimanche), key=lambda m: m["t"])
        self.assertEqual(self.lancer(*passe, *[mesure(200, 4 * SEMAINE + dimanche + i * 300) for i in range(4)]), [])
        self.assertEqual(len(self.lancer(*passe, *[mesure(100, 4 * SEMAINE + dimanche + i * 300) for i in range(4)])), 1)       # Et 100 devient suspect.

    def test_trop_peu_de_passe(self):
        fou = [mesure(900, SEMAINE + i * 300) for i in range(4)]
        self.assertEqual(self.lancer(*self.habitude(1), *fou), [])                       # Trois points : on se tait.
        self.assertEqual(len(self.lancer(*self.habitude(1, (98, 100, 102, 100)), *fou)), 1)

    def test_le_present_n_est_pas_le_passe(self):
        """Des valeurs folles depuis une heure ne deviennent pas l'habitude."""
        r = self.lancer(*self.habitude(), *[mesure(200, 4 * SEMAINE + i * 60) for i in range(50)], mesure(100, 4 * SEMAINE + 3100), *[mesure(200, 4 * SEMAINE + 3200 + i * 60) for i in range(3)])
        self.assertEqual([x["t"] - 4 * SEMAINE for x in r], [120, 3320])

    def test_une_semaine_folle(self):
        """La médiane ignore une mauvaise semaine sur quatre. Une moyenne l'aurait apprise."""
        passe = self.habitude(3) + [mesure(500, 3 * SEMAINE + i * 300) for i in range(3)] + [mesure(100, 3 * SEMAINE + 900)]
        r = [x for x in self.lancer(*passe, *[mesure(200, 4 * SEMAINE + i * 300) for i in range(3)]) if x["t"] >= 4 * SEMAINE]
        self.assertEqual([x["attendu"] for x in r], [100])

    def test_memoire(self):
        """Une nouvelle habitude remplace l'ancienne : au-delà de quatre semaines, on oublie."""
        passe = self.habitude(5) + [mesure(v, s * SEMAINE + i * 300) for s in range(5, 9) for i, v in enumerate((198, 200, 202))]
        r = self.incidents(*passe, *[mesure(200, 9 * SEMAINE + i * 300) for i in range(3)])
        self.assertLess(max(i["fin"] for i in r), 9 * SEMAINE)
        self.assertEqual(len(self.lancer(*self.habitude(4, (100,)), *[mesure(200, 4 * SEMAINE + i * 300) for i in range(3)])), 1)     # Quatre semaines, d'un point chacune : juste assez.

    def test_echelle(self):
        """90, 100, 104, 110 : la médiane vaut 102, l'écart habituel 5, et l'échelle 1,4826 x 5."""
        r = self.lancer(*self.habitude(1, (90, 100, 104, 110)), *[mesure(160, SEMAINE + i * 300) for i in range(3)])
        self.assertEqual([(x["attendu"], x["ecart"]) for x in r], [(102, 7.8)])

    def test_une_anomalie_ouvre_un_incident(self):
        i = self.incidents(*self.habitude(), *[mesure(200, 4 * SEMAINE + i * 300) for i in range(5)])
        self.assertEqual([(x["services"], x["alertes"], x["debut"], x["causes"][0]["pour"][1]) for x in i], [(["web"], 3, 4 * SEMAINE + 600, "en alerte : latence")])

    def test_series_separees(self):
        t = 4 * SEMAINE
        autres = [mesure(200, t + i * 300, service="site") for i in range(3)] + [mesure(200, t + i * 300, nom="erreurs") for i in range(3)]
        self.assertEqual(self.lancer(*self.habitude(), *sorted(autres, key=lambda m: m["t"])), [])

    def test_plancher(self):
        """Une série parfaitement plate : un écart de 1 % n'est pas une catastrophe."""
        self.assertEqual(self.lancer(*self.habitude(valeurs=(100, 100, 100)), *[mesure(129, 4 * SEMAINE + i * 300) for i in range(3)]), [])
        self.assertEqual(self.lancer(*self.habitude(valeurs=(0, 0, 0)), *[mesure(1, 4 * SEMAINE + i * 300) for i in range(3)])[0]["ecart"], 1000)

    # ---- Regrouper ----
    def test_une_seule_alerte(self):
        """La panne du disque fait crier cinq services, cent fois. Un incident."""
        r = self.incidents(*[alerte(s, t) for t in range(0, 1200, 60) for s in ("disque", "base", "api", "web", "site")])
        self.assertEqual([(i["alertes"], i["services"], i["debut"], i["fin"], i["ouvert"]) for i in r], [(100, ["api", "base", "disque", "site", "web"], 0, 1140, True)])

    def test_deux_incidents(self):
        r = self.incidents(alerte("web", 0), alerte("loin", 10), alerte("api", 20), alerte("seul", 30))
        self.assertEqual([(i["incident"], i["services"]) for i in r], [(1, ["api", "web"]), (2, ["loin", "seul"])])

    def test_voisins(self):
        """web et site s'appuient tous deux sur api. file et base, sur disque. web et file, sur rien de direct."""
        self.assertEqual(len(self.incidents(alerte("web", 0), alerte("site", 10))), 1)
        self.assertEqual(len(self.incidents(alerte("web", 0), alerte("file", 10))), 2)

    def test_le_pont(self):
        """Deux incidents, puis l'alerte qui les relie."""
        r = self.incidents(alerte("web", 5), alerte("file", 10), alerte("web", 15, "erreurs"), alerte("disque", 20), alerte("loin", 30))
        self.assertEqual([(i["services"], i["alertes"], i["debut"]) for i in r], [(["disque", "file", "web"], 4, 5), (["loin"], 1, 30)])
        self.assertIn("en alerte : erreurs, latence", self.cause(r[0], "web")["pour"])

    def test_fenetre(self):
        self.assertEqual(len(self.incidents(alerte("web", 0), alerte("web", 600))), 1)
        self.assertEqual([i["ouvert"] for i in self.incidents(alerte("web", 0), alerte("loin", 600))], [True, True])
        r = self.incidents(alerte("web", 0), alerte("web", 601))
        self.assertEqual([i["ouvert"] for i in r], [False, True])

    def test_maintenance(self):
        t = 6 * 86400 + 7200
        r = self.lancer(alerte("disque", t - 1), alerte("disque", t), alerte("file", t + 3599), alerte("disque", t + SEMAINE), alerte("file", t + SEMAINE + 3600), BILAN)[-1]
        self.assertEqual((r["silence"], [i["debut"] for i in r["incidents"]]), (3, [t - 1, t + SEMAINE + 3600]))
        self.assertEqual(self.lancer(alerte("web", t), BILAN)[-1]["silence"], 0)         # Le voisin, lui, a le droit de crier.

    # ---- Causes ----
    def test_cause_avec_preuves(self):
        i = self.incidents({"changement": "limite de connexions à 50", "service": "base", "t": 100}, alerte("base", 400, "connexions"), alerte("api", 460), alerte("web", 520), alerte("site", 700), causes=6)[0]
        self.assertEqual(i["causes"][0], {"service": "base", "points": 170, "pour": ["explique 4 services sur 4", "en alerte : connexions", "changement 300 s avant : limite de connexions à 50"], "contre": []})
        self.assertEqual(self.cause(i, "disque"), {"service": "disque", "points": 100, "pour": ["explique 4 services sur 4"], "contre": ["aucune alerte sur ce service"]})
        self.assertEqual(self.cause(i, "api"), {"service": "api", "points": 105, "pour": ["explique 3 services sur 4", "en alerte : latence"], "contre": []})
        self.assertEqual([c["service"] for c in i["causes"]], ["base", "api", "disque", "cache", "web", "site"])
        self.assertEqual(self.cause(i, "site")["contre"], ["en alerte 300 s après le début"])
        self.assertEqual(i["action"], {"outil": "redemarrer", "cible": "base", "runbook": "RB-1"})

    def test_un_changement_apres_n_est_pas_la_cause(self):
        i = self.incidents(alerte("web", 100), {"changement": "retour arrière", "service": "web", "t": 160}, alerte("web", 200))[0]
        self.assertEqual((i["causes"][0]["points"], i["causes"][0]["contre"]), (130, ["changement 60 s après : retour arrière"]))

    def test_changements_hors_du_temps(self):
        i = self.incidents({"changement": "vieux", "service": "web", "t": 1}, alerte("web", 3602), {"changement": "trop tard", "service": "web", "t": 3700})[0]
        self.assertEqual((self.cause(i, "web")["points"], self.cause(i, "web")["contre"]), (130, []))
        i = self.incidents({"changement": "pile", "service": "web", "t": 50}, alerte("web", 50))[0]
        self.assertEqual(self.cause(i, "web")["pour"][-1], "changement 0 s avant : pile")
        i = self.incidents({"changement": "un", "service": "web", "t": 1}, {"changement": "deux", "service": "web", "t": 1}, alerte("web", 3601))[0]
        self.assertIn("changement 3600 s avant : deux", self.cause(i, "web")["pour"])

    def test_retard(self):
        i = self.incidents(alerte("web", 0), alerte("api", 120), alerte("base", 121))[0]
        self.assertEqual((self.cause(i, "api")["contre"], self.cause(i, "base")["contre"]), ([], ["en alerte 121 s après le début"]))
        self.assertEqual((self.cause(i, "api")["points"], self.cause(i, "base")["points"]), (96, 110))

    def test_la_premiere_alerte_compte(self):
        """web crie à 10 s, puis encore, puis autrement : il n'est pas en retard."""
        i = self.incidents(alerte("base", 0), alerte("web", 10), alerte("web", 300), alerte("web", 310, "erreurs"))[0]
        self.assertEqual(self.cause(i, "web")["contre"], [])

    def test_egalite(self):
        """À points égaux, l'ordre alphabétique : le même tableau à chaque lecture."""
        self.assertEqual([c["service"] for c in self.incidents(alerte("web", 0), alerte("site", 0))[0]["causes"]], ["api", "base", "cache", "disque", "site"])

    def test_ne_pas_proposer(self):
        self.assertEqual(self.incidents(alerte("loin", 0), alerte("seul", 0))[0]["action"], {"raison": "aucun runbook pour seul"})
        self.assertEqual(self.incidents(alerte("disque", 0), alerte("base", 0))[0]["action"], {"raison": "aucun runbook pour disque"})
        self.assertEqual(self.incidents(alerte("base", 0, "connexions"), marge=31)[0]["action"], {"raison": "causes trop proches : base, disque"})
        self.assertEqual(self.incidents(alerte("base", 0, "connexions"), marge=30)[0]["action"]["runbook"], "RB-1")
        self.assertEqual(self.incidents(alerte("base", 0, "autre"))[0]["action"], {"raison": "aucun runbook pour base"})
        self.assertEqual(self.incidents(alerte("base", 0))[0]["action"]["runbook"], "RB-2")
        self.assertEqual(self.incidents(alerte("cache", 0), marge=500)[0]["action"], {"raison": "aucun runbook pour cache"})    # Un seul candidat : rien à départager.

    def test_nombre_de_causes(self):
        self.assertEqual(len(self.incidents(alerte("web", 0), causes=2)[0]["causes"]), 2)

    # ---- Ce qui arrive n'est pas toujours propre ----
    def test_entrees_fausses(self):
        r = self.lancer("pas du json", "[1]", {"t": 1}, alerte("inconnu", 1), alerte("web", -1), alerte("web", 1.5), {"alerte": "", "service": "web", "t": 1}, mesure("12", 1), mesure(True, 1),
                        alerte("web", True), {"alerte": 3, "service": "web", "t": 1}, "", alerte("web", 50), alerte("web", 49), BILAN)
        self.assertEqual([x.get("erreur") for x in r], ["ligne 1 : illisible", "ligne 2 : genre inconnu", "ligne 3 : genre inconnu", "ligne 4 : service inconnu", "ligne 5 : champ invalide : t", "ligne 6 : champ invalide : t",
                                                       "ligne 7 : champ invalide : alerte", "ligne 8 : champ invalide : v", "ligne 9 : champ invalide : v", "ligne 10 : champ invalide : t", "ligne 11 : champ invalide : alerte",
                                                       "ligne 14 : temps en arrière", None])
        self.assertEqual(r[-1]["incidents"][0]["alertes"], 1)

    def test_vide(self):
        self.assertEqual(self.lancer(BILAN), [{"incidents": [], "silence": 0}])
        self.assertEqual(self.lancer(), [])


if __name__ == "__main__":
    unittest.main()
