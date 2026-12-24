"""Les mêmes tests pour tous les langages : un vrai serveur Temporal, l'agence simulée, et des arrêts brutaux."""
import json
import os
import pathlib
import shlex
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "agence"))
import agence  # noqa: E402

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", ICI.parent / "solution/python3"))
PETIT, GRAND = "Réunion à Lyon, 2 nuits.", "Congrès à Rome, 4 nuits."


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Voyage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adresse = f"127.0.0.1:{port_libre()}"
        cls.dossier = tempfile.TemporaryDirectory()
        cls.serveur = subprocess.Popen(["temporal", "server", "start-dev", "--headless", "--log-level", "never",
                                        "--port", cls.adresse.split(":")[1]], cwd=cls.dossier.name,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cls.agence = agence.servir()
        threading.Thread(target=cls.agence.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.agence.server_port}"
        for _ in range(100):
            if not subprocess.run(["temporal", "operator", "cluster", "health", "--address", cls.adresse], capture_output=True).returncode:
                break
            time.sleep(0.2)
        cls.ouvrier = None
        cls.embaucher()

    @classmethod
    def tearDownClass(cls):
        cls.tuer()
        cls.serveur.terminate()
        cls.serveur.wait()
        cls.agence.shutdown()
        cls.agence.server_close()
        cls.dossier.cleanup()

    @classmethod
    def embaucher(cls):
        commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True, check=True).stdout
        cls.ouvrier = subprocess.Popen(shlex.split(commande), cwd=SOLUTION, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                       env={**os.environ, "TEMPORAL_ADDRESS": cls.adresse, "AGENCE": cls.url, "MODELE_URL": cls.url + "/v1"},
                                       start_new_session=True)
        ligne = cls.ouvrier.stdout.readline()
        assert "prêt" in ligne, f"l'ouvrier devait écrire « prêt », il a écrit : {ligne!r}"

    @classmethod
    def tuer(cls):
        """kill -9 : aucun signal de politesse, aucun ménage."""
        if cls.ouvrier:
            os.killpg(cls.ouvrier.pid, signal.SIGKILL)
            cls.ouvrier.wait()
            cls.ouvrier.stdout.close()
            cls.ouvrier = None

    def setUp(self):
        if self.ouvrier is None:
            self.embaucher()
        self.id = self._testMethodName.replace("_", "-")
        self.agence.agence.remettre({})

    def temporal(self, *arguments, echec=False):
        retour = subprocess.run(["temporal", "workflow", *arguments, "--address", self.adresse, "--output", "json"],
                                capture_output=True, text=True, timeout=90)
        if not echec:
            self.assertEqual(retour.returncode, 0, retour.stderr + retour.stdout)
        return retour

    def lancer(self, texte, **plus):
        lance = self.temporal("start", "--type", "Voyage", "--task-queue", "voyages", "--workflow-id", self.id,
                      "--input", json.dumps({"texte": texte, **plus}))
        return json.loads(lance.stdout)["runId"]

    def resultat(self):
        rendu = json.loads(self.temporal("result", "--workflow-id", self.id).stdout)["result"]
        self.assertEqual(rendu["id"], self.id)
        return rendu

    def decider(self, **decision):
        self.temporal("signal", "--workflow-id", self.id, "--name", "decider", "--input", json.dumps(decision), echec=True)

    def attendre(self, condition, quoi, delai=30):
        fin = time.time() + delai
        while time.time() < fin:
            if condition():
                return
            time.sleep(0.05)
        self.fail(f"toujours pas : {quoi}")

    def etape(self):
        retour = self.temporal("query", "--workflow-id", self.id, "--name", "ou_en_est", echec=True)
        return retour.stdout if not retour.returncode else ""

    def etat(self):
        with urllib.request.urlopen(self.url + "/etat") as r:
            return json.load(r)

    def reserve(self):
        e = self.etat()
        self.assertEqual(e["sans_cle"], 0)
        return tuple(len(e[a]) for a in ("trains", "hotels", "paiements"))

    # Le chemin heureux
    def test_petit_voyage(self):
        self.lancer(PETIT)
        self.assertEqual(self.resultat(), {"id": self.id, "etat": "réservé", "motif": "", "total": 276})
        self.assertEqual(self.reserve(), (1, 1, 1))
        self.assertEqual(self.etat()["paiements"][0]["montant"], 276)
        self.assertEqual(self.etat()["appels"].count("modele"), 3)
        self.assertEqual(len(self.etat()["messages"]), 1, "la version 2 prévient le voyageur")

    def test_demande_incomprise(self):
        self.lancer("Je veux partir loin.")
        self.assertEqual(self.resultat()["etat"], "à préciser")
        self.assertEqual(self.reserve(), (0, 0, 0))

    # L'accord d'une personne
    def test_accord(self):
        self.lancer(GRAND)
        self.attendre(lambda: "attend l'accord" in self.etape(), "la demande d'accord")
        self.assertEqual(self.reserve(), (0, 0, 0))
        self.decider(accord=True, par="ana")
        self.assertEqual(self.resultat()["etat"], "réservé")
        self.assertEqual(self.reserve(), (1, 1, 1))

    def test_refus(self):
        self.lancer(GRAND)
        self.attendre(lambda: "attend l'accord" in self.etape(), "la demande d'accord")
        self.decider(accord=False, par="ana")
        self.decider(accord=True, par="bob")           # Trop tard : ignorée, ou refusée si tout est fini.
        rendu = self.resultat()
        self.assertEqual((rendu["etat"], rendu["motif"]), ("refusé", "refus de ana"))
        self.assertEqual(self.reserve(), (0, 0, 0))

    def test_silence(self):
        self.lancer(GRAND, delai_accord_s=1)
        self.assertEqual(self.resultat()["etat"], "expiré")
        self.assertEqual(self.reserve(), (0, 0, 0))

    # Les pannes
    def test_panne_passagere(self):
        self.agence.agence.remettre({"pannes": {"hotels": 2, "modele": 1}})
        self.lancer(PETIT)
        self.assertEqual(self.resultat()["etat"], "réservé")
        self.assertEqual(self.etat()["appels"].count("hotels"), 3)

    def test_panne_durable(self):
        self.agence.agence.remettre({"pannes": {"hotels": 50}})
        self.lancer(PETIT)
        rendu = self.resultat()
        self.assertEqual(rendu["etat"], "annulé")
        self.assertIn("hotels", rendu["motif"])
        self.assertEqual(self.reserve(), (0, 0, 0))
        self.assertEqual(self.etat()["appels"].count("hotels"), 4)

    def test_carte_refusee(self):
        self.agence.agence.remettre({"refus": {"paiements": 402}})
        self.lancer(PETIT)
        self.assertEqual(self.resultat()["etat"], "annulé")
        actes = [a for a in self.etat()["appels"] if a not in ("modele", "catalogue", "messages")]
        self.assertEqual(actes, ["trains", "hotels", "paiements", "annuler paiements", "annuler hotels", "annuler trains"])

    def test_reponse_perdue(self):
        """Le paiement a eu lieu, la réponse s'est perdue. Le second essai porte la même clé."""
        self.agence.agence.remettre({"muets": {"paiements": 1}})
        self.lancer(PETIT)
        self.assertEqual(self.resultat()["etat"], "réservé")
        self.assertEqual(self.etat()["appels"].count("paiements"), 2)
        self.assertEqual(self.reserve(), (1, 1, 1))

    # On tue l'ouvrier
    def test_tue_pendant_une_action(self):
        self.agence.agence.remettre({"lenteurs": {"hotels": 2}})
        self.lancer(PETIT)
        self.attendre(lambda: "hotels" in self.etat()["appels"], "l'appel à l'hôtel")
        self.tuer()
        self.embaucher()
        self.assertEqual(self.resultat()["etat"], "réservé")
        self.assertEqual(self.reserve(), (1, 1, 1))
        self.assertEqual(self.etat()["appels"].count("modele"), 3, "les appels au modèle déjà payés sont refaits")
        self.assertEqual(self.etat()["appels"].count("trains"), 1)

    def test_tue_pendant_l_attente(self):
        """La décision arrive alors qu'aucun ouvrier n'est vivant."""
        self.lancer(GRAND)
        self.attendre(lambda: "attend l'accord" in self.etape(), "la demande d'accord")
        self.tuer()
        self.decider(accord=True, par="ana")
        self.embaucher()
        self.assertEqual(self.resultat()["etat"], "réservé")
        self.assertEqual(self.etat()["appels"].count("modele"), 3)

    # Deux fois la même demande, et les histoires passées
    def test_demande_en_double(self):
        """L'identifiant est une clé : la seconde demande retrouve la première exécution."""
        self.assertEqual(self.lancer(GRAND), self.lancer(GRAND))
        self.attendre(lambda: "attend l'accord" in self.etape(), "la demande d'accord")
        self.decider(accord=True, par="ana")
        self.assertEqual(self.resultat()["etat"], "réservé")
        self.assertEqual(self.reserve(), (1, 1, 1))

    def test_les_voyages_commences_en_version_1(self):
        """Des histoires enregistrées avant l'ajout de l'étape « prévenir ». Le code actuel doit savoir les relire."""
        commande = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True).stdout)
        histoires = sorted((SOLUTION / "histoires").glob("*.json"))
        self.assertTrue(histoires)
        for histoire in histoires:
            retour = subprocess.run([*commande, "rejouer", str(histoire)], cwd=SOLUTION, capture_output=True, text=True, timeout=60)
            self.assertEqual(retour.returncode, 0, f"{histoire.name} : {retour.stderr[-600:]}")


if __name__ == "__main__":
    unittest.main()
