"""SOLUTION=…/python3 python3 -m unittest discover -s examples/25/tests. Aucun cluster : un faux serveur d'API."""
import json
import os
import pathlib
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from faux_kube import Kube  # noqa: E402

SOLUTION = pathlib.Path(os.environ["SOLUTION"]).resolve()
COMMANDE = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True, check=True).stdout.split()


def deploiement(nom="api", copies=2, image="api:1", **autres):
    return {"apiVersion": "apps/v1", "kind": "Deployment", "metadata": {"name": nom},
            "spec": {"replicas": copies, "selector": {"matchLabels": {"app": nom}},
                     "template": {"metadata": {"labels": {"app": nom}}, "spec": {"containers": [{"name": nom, "image": image, "env": [{"name": "A", "value": "é"}]}]}}, **autres}}


def service(nom="api"):
    return {"apiVersion": "v1", "kind": "Service", "metadata": {"name": nom}, "spec": {"selector": {"app": nom}, "ports": [{"port": 80}]}}


def reglages(nom="reglages", **donnees):
    return {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": nom}, "data": donnees or {"langue": "fr"}}


class Base(unittest.TestCase):
    def setUp(self):
        self.kube = Kube()
        self.addCleanup(self.kube.fermer)
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dossier = pathlib.Path(t.name)
        self.env = {**os.environ, "KUBE_URL": self.kube.url, "ESPACE": "essai", "APPLICATION": "plateforme", "PERIODE_S": "0"}

    def ecrire(self, *objets):
        for f in self.dossier.glob("*.json"):
            f.unlink()
        for i, o in enumerate(objets):
            (self.dossier / f"{i:02}.json").write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")

    def tour(self, code=0, **env):
        self.kube.appels.clear()
        r = subprocess.run([*COMMANDE, str(self.dossier)], cwd=SOLUTION, env={**self.env, **env}, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        lignes = r.stdout.splitlines()
        self.assertEqual(len(lignes), 1, "une ligne par tour")
        self.assertNotIn("Sanitizer", r.stderr)
        return json.loads(lignes[0])

    def gestes(self, bilan):
        return [(a["geste"], a["objet"]) for a in bilan["actions"]]

    def ecritures(self):
        return [a for a in self.kube.appels if a[0] != "GET"]


class Creer(Base):
    def test_01_creer_dans_l_ordre(self):
        self.ecrire(deploiement(), service(), reglages())
        b = self.tour()
        self.assertEqual(self.gestes(b), [("creer", "ConfigMap/reglages"), ("creer", "Service/api"), ("creer", "Deployment/api")])
        self.assertEqual((b["etat"], b["sante"]), ("synchro", "en_cours"))
        o = self.kube.objets["deployments", "api"]
        self.assertEqual(o["metadata"]["labels"]["cursus/application"], "plateforme")
        self.assertEqual(o["spec"]["template"]["spec"]["containers"][0]["env"][0]["value"], "é")

    def test_02_le_second_tour_ne_fait_rien(self):
        self.ecrire(deploiement(), service(), reglages())
        self.tour()
        self.kube.deployer("api")
        b = self.tour()
        self.assertEqual((b["etat"], b["sante"], b["actions"]), ("synchro", "sain", []))
        self.assertEqual(self.ecritures(), [])

    def test_03_empreinte_du_fichier(self):
        import hashlib
        self.ecrire(reglages())
        self.tour()
        self.assertEqual(self.kube.objets["configmaps", "reglages"]["metadata"]["annotations"]["cursus/empreinte"],
                         hashlib.sha256((self.dossier / "00.json").read_bytes()).hexdigest())


class Ecarts(Base):
    def setUp(self):
        super().setUp()
        self.ecrire(deploiement(), service())
        self.tour()
        self.kube.deployer("api")

    def test_04_une_main_dans_le_cluster(self):
        self.kube.objets["deployments", "api"]["spec"]["replicas"] = 5
        self.assertEqual(self.gestes(self.tour()), [("reparer", "Deployment/api")])
        self.assertEqual(self.kube.objets["deployments", "api"]["spec"]["replicas"], 2)

    def test_05_signaler_sans_reparer(self):
        self.kube.objets["deployments", "api"]["spec"]["replicas"] = 5
        b = self.tour(1, REPARER="0")
        self.assertEqual((b["etat"], self.gestes(b)), ("ecart", [("signaler", "Deployment/api")]))
        self.assertEqual(self.ecritures(), [])

    def test_06_un_changement_voulu_passe_meme_sans_reparer(self):
        self.ecrire(deploiement(image="api:2"), service())
        self.assertEqual(self.gestes(self.tour(REPARER="0")), [("mettre_a_jour", "Deployment/api")])

    def test_07_un_champ_retire_du_dossier_disparait(self):
        self.ecrire(deploiement(minReadySeconds=5), service())
        self.tour()
        self.assertEqual(self.kube.objets["deployments", "api"]["spec"]["minReadySeconds"], 5)
        self.ecrire(deploiement(), service())
        self.tour()
        self.assertNotIn("minReadySeconds", self.kube.objets["deployments", "api"]["spec"])

    def test_08_les_champs_du_serveur_ne_sont_pas_un_ecart(self):
        self.kube.objets["deployments", "api"]["spec"]["strategy"] = {"type": "RollingUpdate"}
        self.kube.objets["services", "api"]["spec"]["sessionAffinity"] = "None"
        self.assertEqual(self.tour()["actions"], [])

    def test_09_une_liste_plus_longue_est_un_ecart(self):
        conteneurs = self.kube.objets["deployments", "api"]["spec"]["template"]["spec"]["containers"]
        conteneurs.append({"name": "mineur", "image": "mineur:1"})
        self.assertEqual(self.gestes(self.tour()), [("reparer", "Deployment/api")])
        self.assertEqual(len(self.kube.objets["deployments", "api"]["spec"]["template"]["spec"]["containers"]), 1)

    def test_10_un_objet_efface_revient(self):
        del self.kube.objets["services", "api"]
        self.assertEqual(self.gestes(self.tour()), [("creer", "Service/api")])


class Elaguer(Base):
    def setUp(self):
        super().setUp()
        self.ecrire(deploiement(), service(), reglages("ancien"), deploiement("vieux"))
        self.tour()
        self.kube.deployer("api")
        self.kube.deployer("vieux")
        self.ecrire(deploiement(), service())

    def test_11_retirer_ce_qui_n_est_plus_voulu(self):
        self.assertEqual(self.gestes(self.tour()), [("supprimer", "Deployment/vieux"), ("supprimer", "ConfigMap/ancien")])
        self.assertEqual(set(self.kube.objets), {("deployments", "api"), ("services", "api")})

    def test_12_sans_elagage_on_signale(self):
        b = self.tour(1, ELAGUER="0")
        self.assertEqual((b["etat"], self.gestes(b)), ("ecart", [("signaler", "Deployment/vieux"), ("signaler", "ConfigMap/ancien")]))
        self.assertEqual(self.ecritures(), [])

    def test_13_un_objet_protege_reste(self):
        self.kube.objets["configmaps", "ancien"]["metadata"]["annotations"]["cursus/garder"] = "true"
        b = self.tour()
        self.assertEqual((b["etat"], self.gestes(b)), ("synchro", [("supprimer", "Deployment/vieux"), ("garder", "ConfigMap/ancien")]))

    def test_14_les_objets_des_autres_ne_nous_regardent_pas(self):
        self.kube.poser("configmaps", "voisin", {"metadata": {"labels": {"cursus/application": "autre"}}})
        self.kube.poser("configmaps", "sans-etiquette", {})
        self.tour()
        self.assertIn(("configmaps", "voisin"), self.kube.objets)
        self.assertIn(("configmaps", "sans-etiquette"), self.kube.objets)

    def test_15_une_erreur_suspend_les_suppressions(self):
        self.ecrire(deploiement(image="api:2"), service())
        self.kube.pannes["PATCH", "api"] = 422
        b = self.tour(1)
        self.assertEqual((b["etat"], self.gestes(b)), ("erreur", [("echouer", "Deployment/api")]))
        self.assertIn(("deployments", "vieux"), self.kube.objets)

    def test_16_dossier_vide(self):
        self.ecrire()
        b = self.tour(2)
        self.assertEqual(b["etat"], "invalide")
        self.assertEqual((self.kube.appels, len(self.kube.objets)), ([], 4))


class Prudence(Base):
    def test_17_ne_pas_prendre_l_objet_d_un_autre(self):
        self.kube.poser("services", "api", {"spec": {"ports": [{"port": 443}]}})
        self.ecrire(service(), reglages())
        b = self.tour(1)
        self.assertEqual((b["etat"], self.gestes(b)), ("erreur", [("creer", "ConfigMap/reglages"), ("refuser", "Service/api")]))
        self.assertEqual(self.kube.objets["services", "api"]["spec"]["ports"], [{"port": 443}])

    def test_18_un_seul_fichier_faux_et_rien_ne_bouge(self):
        mauvais = {
            "json": "{", "liste": "[]", "nombre": "3", "sans nom": json.dumps({**reglages(), "metadata": {}}), "sorte inconnue": json.dumps({**reglages(), "kind": "Secret"}),
            "version": json.dumps({**deploiement(), "apiVersion": "v1"}), "autre espace": json.dumps({**reglages(), "metadata": {"name": "a", "namespace": "kube-system"}}),
            "chemin": json.dumps({**reglages(), "metadata": {"name": "../secrets/base"}}), "nom long": json.dumps({**reglages(), "metadata": {"name": "a" * 64}}),
            "retour à la ligne": json.dumps({**reglages(), "metadata": {"name": "a\n"}}), "étiquettes": json.dumps({**reglages(), "metadata": {"name": "a", "labels": 3}}),
            "metadata": json.dumps({**reglages(), "metadata": "a"}),
        }
        for nom, texte in mauvais.items():
            with self.subTest(nom):
                self.ecrire(service())
                (self.dossier / "99.json").write_text(texte, encoding="utf-8")
                b = self.tour(2)
                self.assertEqual((b["etat"], b["actions"]), ("invalide", []))
                self.assertIn("99.json", b["raison"])
                self.assertEqual(self.kube.appels, [])

    def test_19_deux_fois_le_meme(self):
        self.ecrire(service(), service())
        self.assertEqual(self.tour(2)["etat"], "invalide")

    def test_20_cluster_injoignable(self):
        self.ecrire(service())
        b = self.tour(3, KUBE_URL="http://127.0.0.1:9")
        self.assertEqual((b["etat"], b["sante"], b["actions"]), ("injoignable", "inconnu", []))

    def test_21_un_objet_qui_part(self):
        self.ecrire(reglages(), deploiement())
        self.tour()
        self.kube.objets["configmaps", "reglages"]["metadata"]["deletionTimestamp"] = "2026-12-25T00:00:00Z"
        self.kube.deployer("api")
        b = self.tour()
        self.assertEqual((b["sante"], b["actions"], self.ecritures()), ("en_cours", [], []))


    def test_26_l_espace_n_existe_pas(self):
        self.ecrire(deploiement())
        self.kube.pannes["PATCH", "api"] = 404
        b = self.tour(1)
        self.assertEqual((b["etat"], self.gestes(b)), ("erreur", [("echouer", "Deployment/api")]))


class Sante(Base):
    def setUp(self):
        super().setUp()
        self.ecrire(deploiement())
        self.tour()

    def etat(self, **status):
        self.kube.deployer("api")
        self.kube.objets["deployments", "api"]["status"].update(status)
        return self.tour()["sante"]

    def test_22_les_quatre_pieges(self):
        self.assertEqual(self.etat(), "sain")
        self.assertEqual(self.etat(observedGeneration=0), "en_cours", "l'état d'une version plus ancienne")
        self.assertEqual(self.etat(updatedReplicas=1), "en_cours", "la moitié est encore ancienne")
        self.assertEqual(self.etat(replicas=3), "en_cours", "une copie ancienne vit encore")
        self.assertEqual(self.etat(availableReplicas=1), "en_cours")

    def test_23_bloque(self):
        bloque = {"type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded"}
        self.assertEqual(self.etat(updatedReplicas=1, conditions=[{"type": "Available", "status": "True"}, bloque]), "degrade")
        self.assertEqual(self.etat(availableReplicas=0, conditions=[{"type": "Available", "status": "False"}]), "en_cours", "pas encore prêt n'est pas bloqué")


class Boucle(Base):
    def test_24_tourner_se_taire_et_s_arreter(self):
        self.ecrire(reglages())
        with subprocess.Popen([*COMMANDE, str(self.dossier)], cwd=SOLUTION, env={**self.env, "PERIODE_S": "0.1"}, stdout=subprocess.PIPE, text=True) as p:
            garde = threading.Timer(30, p.kill)                  # Un programme muet ne doit pas bloquer les tests.
            garde.start()
            try:
                self.assertEqual(self.gestes(json.loads(p.stdout.readline())), [("creer", "ConfigMap/reglages")])
                self.assertEqual(json.loads(p.stdout.readline())["actions"], [])
                time.sleep(1)                                    # Dix tours sans rien à dire.
                with self.kube.verrou:
                    self.kube.objets["configmaps", "reglages"]["data"]["langue"] = "en"
                self.assertEqual(self.gestes(json.loads(p.stdout.readline())), [("reparer", "ConfigMap/reglages")])
                self.assertEqual(json.loads(p.stdout.readline())["actions"], [])
                p.send_signal(signal.SIGTERM)
                debut = time.monotonic()
                self.assertEqual(p.wait(10), 0)
                self.assertLess(time.monotonic() - debut, 2)
            finally:
                garde.cancel()
                p.kill()

    def test_25_une_panne_n_arrete_pas_la_boucle(self):
        self.ecrire(reglages())
        self.kube.pannes["GET", "reglages"] = 500
        with subprocess.Popen([*COMMANDE, str(self.dossier)], cwd=SOLUTION, env={**self.env, "PERIODE_S": "0.1"}, stdout=subprocess.PIPE, text=True) as p:
            garde = threading.Timer(30, p.kill)                  # Un programme muet ne doit pas bloquer les tests.
            garde.start()
            try:
                self.assertEqual(json.loads(p.stdout.readline())["etat"], "erreur")
                self.kube.pannes.clear()
                self.assertEqual(self.gestes(json.loads(p.stdout.readline())), [("creer", "ConfigMap/reglages")])
            finally:
                garde.cancel()
                p.kill()


if __name__ == "__main__":
    unittest.main()
