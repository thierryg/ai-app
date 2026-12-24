"""Les mêmes quinze comportements pour les six versions. Le workflow est vu de l'extérieur : une adresse, et ce que le bureau a reçu.

ENTREE=http://…  BUREAU=http://…  python3 examples/19/tests/test_documents.py       une plateforme déjà démarrée
SOLUTION=examples/19/solution/langgraph                                             ou un programme, lancé par les tests

Facultatif : ENTETES='{"x-api-key": "…"}', ENVELOPPE=dify ou langflow, si la plateforme emballe l'entrée et la sortie.
"""
import concurrent.futures
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "bureau"))
FACTURE = "FACTURE 2026-114\nFournisseur : Papeterie Morel\nMontant : 84,50 €\nÉchéance : 2027-01-31"
GROSSE = "FACTURE 2026-115\nFournisseur : Serveurs du Rhône\nMontant : 4 200,00 €\nÉchéance : 2027-02-15"


def http(url, objet=None, **entetes):
    corps = None if objet is None else json.dumps(objet).encode()
    demande = urllib.request.Request(url, corps, {"Content-Type": "application/json", **entetes})
    try:
        with urllib.request.urlopen(demande, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as erreur:
        raise AssertionError(f"{url} : {erreur.code} {erreur.read()[:400]!r}") from None


def ouvrir(brut):
    """Retire l'emballage propre à chaque plateforme."""
    genre = os.environ.get("ENVELOPPE")
    if genre == "dify":
        return json.loads(brut["data"]["outputs"]["resultat"])
    if genre == "langflow":
        return json.loads(brut["outputs"][0]["outputs"][0]["results"]["message"]["text"])
    return brut


class Documents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bureau, cls.entree, cls.programme = os.environ.get("BUREAU"), os.environ.get("ENTREE"), None
        cls.entetes = json.loads(os.environ.get("ENTETES", "{}"))
        if cls.entree:
            return
        import bureau
        serveur, _ = bureau.servir()
        cls.bureau = f"http://127.0.0.1:{serveur.server_port}"
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        solution = os.environ["SOLUTION"]
        commande = subprocess.run(["make", "-s", "-C", solution, "commande"], capture_output=True, text=True, check=True).stdout.split()
        cls.programme = subprocess.Popen([*commande, str(port)], cwd=solution, env={**os.environ, "BUREAU": cls.bureau, "LLM_BASE_URL": cls.bureau + "/v1", "ATTENTE": "0.05"})
        cls.entree = f"http://127.0.0.1:{port}/documents"
        for _ in range(300):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        if cls.programme:
            cls.programme.kill()
            cls.programme.wait()

    def preparer(self, **reglage):
        http(self.bureau + "/remise", reglage)

    def setUp(self):
        self.preparer()

    def envoyer(self, **document):
        enveloppe = {"dify": lambda d: {"inputs": {"document": json.dumps(d, ensure_ascii=False)}, "response_mode": "blocking", "user": "tests"},
                     "langflow": lambda d: {"input_value": json.dumps(d, ensure_ascii=False), "input_type": "chat", "output_type": "chat"}}
        corps = enveloppe.get(os.environ.get("ENVELOPPE"), lambda d: d)(document)
        return ouvrir(http(self.entree, corps, **self.entetes))

    def etat(self):
        return http(self.bureau + "/etat")

    def test_facture_simple(self):
        r = self.envoyer(id="d-1", texte=FACTURE)
        self.assertEqual((r["id"], r["etat"]), ("d-1", "classé"))
        [d] = self.etat()["dossiers"]
        self.assertEqual((d["id"], d["fournisseur"], d["montant"], d["echeance"]), ("d-1", "Papeterie Morel", 84.5, "2027-01-31"))

    def test_gros_montant_attend_une_personne(self):
        self.assertEqual(self.envoyer(id="d-2", texte=GROSSE)["etat"], "à valider")
        e = self.etat()
        self.assertEqual((e["dossiers"], e["validations"]["d-2"]["montant"]), ([], 4200))

    def test_accord(self):
        self.envoyer(id="d-3", texte=GROSSE)
        self.assertEqual(self.envoyer(id="d-3", decision={"accord": True, "par": "ana"})["etat"], "classé")
        [d] = self.etat()["dossiers"]
        self.assertEqual((d["id"], d["montant"], d["valide_par"]), ("d-3", 4200, "ana"))

    def test_refus(self):
        self.envoyer(id="d-4", texte=GROSSE)
        self.assertEqual(self.envoyer(id="d-4", decision={"accord": False, "par": "ana"})["etat"], "refusé")
        self.assertEqual(self.etat()["dossiers"], [])

    def test_decision_sans_demande(self):
        self.assertEqual(self.envoyer(id="d-404", decision={"accord": True, "par": "ana"})["etat"], "refusé")
        self.assertEqual(self.etat()["dossiers"], [])

    def test_autre_document(self):
        self.assertEqual(self.envoyer(id="d-5", texte="Bonjour, voici nos vœux pour 2027.")["etat"], "à trier")
        e = self.etat()
        self.assertEqual((e["dossiers"], e["corbeille"][0]["id"]), ([], "d-5"))

    def test_entrees_invalides(self):
        """Refusées avant le modèle : une entrée absurde ne doit rien coûter."""
        for document in ({"id": "d-6", "texte": ""}, {"id": "../etc", "texte": FACTURE}, {"id": "d-6", "texte": "a" * 5001}, {"texte": FACTURE}):
            self.assertEqual(self.envoyer(**document)["etat"], "refusé", document)
        self.assertEqual(self.etat()["appels"], [])

    def test_montant_invente(self):
        self.preparer(reponse='{"type": "facture", "fournisseur": "Papeterie Morel", "montant": 12.0, "echeance": null}')
        self.assertEqual(self.envoyer(id="d-7", texte=FACTURE)["etat"], "à trier")
        self.assertEqual(self.etat()["dossiers"], [])

    def test_modele_illisible(self):
        self.preparer(reponse="Voici la facture demandée !")
        self.assertEqual(self.envoyer(id="d-8", texte=FACTURE)["etat"], "à trier")
        self.assertIn("d-8", [c["id"] for c in self.etat()["corbeille"]])

    def test_recu_deux_fois(self):
        self.assertEqual([self.envoyer(id="d-9", texte=FACTURE)["etat"] for _ in range(2)], ["classé", "classé"])
        self.assertEqual(len(self.etat()["dossiers"]), 1)

    def test_panne_passagere(self):
        self.preparer(pannes={"dossiers": 2})
        self.assertEqual(self.envoyer(id="d-10", texte=FACTURE)["etat"], "classé")
        self.assertEqual(len(self.etat()["dossiers"]), 1)

    def test_panne_durable(self):
        self.preparer(pannes={"dossiers": 50})
        self.assertEqual(self.envoyer(id="d-11", texte=FACTURE)["etat"], "en erreur")
        e = self.etat()
        self.assertEqual((e["appels"].count("dossiers"), e["corbeille"][0]["id"]), (3, "d-11"))

    def test_modele_en_panne(self):
        self.preparer(pannes={"modele": 50})
        self.assertEqual(self.envoyer(id="d-12", texte=FACTURE)["etat"], "en erreur")
        self.assertEqual(self.etat()["corbeille"][0]["id"], "d-12")

    def test_corbeille_en_panne(self):
        """Dernier recours perdu : l'expéditeur doit recevoir une erreur, et non un état rassurant."""
        self.preparer(reponse="Voici la facture demandée !", pannes={"corbeille": 50})
        with self.assertRaises((AssertionError, KeyError, ValueError)):
            print("réponse reçue :", self.envoyer(id="d-13", texte=FACTURE))

    def test_dix_a_la_fois(self):
        with concurrent.futures.ThreadPoolExecutor(10) as p:
            etats = list(p.map(lambda n: self.envoyer(id=f"l-{n}", texte=FACTURE)["etat"], range(10)))
        self.assertEqual((etats, len(self.etat()["dossiers"])), (["classé"] * 10, 10))


if __name__ == "__main__":
    unittest.main()
