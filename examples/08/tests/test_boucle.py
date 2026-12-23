"""Contrat commun de la boucle d'outils. Un faux modèle récite un scénario, un message par tour."""
import http.server
import json
import os
import pathlib
import shlex
import subprocess
import tempfile
import threading
import time
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
CONTRATS = pathlib.Path(__file__).resolve().parent.parent / "donnees/outils.json"
SONDE = """#!/bin/sh
case "$1" in
  web) echo active ;;
  base) echo failed; exit 3 ;;
  lent) sleep 0.7; echo active ;;
  bloque) sleep 30 ;;
  curieux) echo "[$LLM_API_KEY]" ;;
esac
"""


def appel(nom, arguments, identifiant="a1"):
    texte = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return {"id": identifiant, "type": "function", "function": {"name": nom, "arguments": texte}}


def demande(*appels):
    return {"finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": list(appels)}}


def reponse(texte="Terminé."):
    return {"finish_reason": "stop", "message": {"role": "assistant", "content": texte}}


class Modele(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, scenario):
        self.scenario, self.requetes = scenario, []
        super().__init__(("127.0.0.1", 0), Gestionnaire)


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.requetes.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        etape = self.server.scenario[min(len(self.server.requetes), len(self.server.scenario)) - 1]
        code = etape if isinstance(etape, int) else 200
        corps = json.dumps({} if code != 200 else {"choices": [{"index": 0, **etape}]}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Boucle(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.racine = pathlib.Path(temporaire.name)
        self.journaux = self.racine / "journaux"
        self.journaux.mkdir()
        (self.journaux / "web.log").write_text("".join(f"ligne {n} é\n" for n in range(1, 301)))
        (self.journaux / "base.log").write_text("démarrage\nFATAL disque plein\n")
        (self.racine / "secret.log").write_text("MOTDEPASSE\n")
        (self.journaux / "lien.log").symlink_to(self.racine / "secret.log")
        (self.journaux / "notes.txt").write_text("rien")
        sonde = self.racine / "sonde"
        sonde.write_text(SONDE)
        sonde.chmod(0o755)

    def lancer(self, *scenario, arguments=(str(CONTRATS),), **reglages):
        modele = Modele(scenario)
        threading.Thread(target=modele.serve_forever, args=(0.02,), daemon=True).start()
        environnement = {**os.environ, "LLM_BASE_URL": f"http://127.0.0.1:{modele.server_port}/v1",
                         "LLM_MODEL": "essai", "LLM_API_KEY": "cle-secrete", "JOURNAUX": str(self.journaux),
                         "SERVICES": "web,base,lent,bloque,curieux", "SONDE": str(self.racine / "sonde"), **reglages}
        debut = time.monotonic()
        try:
            self.sortie = subprocess.run(COMMANDE + list(arguments), cwd=SOLUTION, input="Pourquoi le site est-il lent ?\n",
                                         text=True, capture_output=True, env=environnement, timeout=20)
        finally:
            modele.shutdown()
            modele.server_close()
        self.duree, self.requetes = time.monotonic() - debut, modele.requetes
        return self.sortie.returncode

    def un(self, nom, arguments, **reglages):
        """Un seul appel d'outil : renvoie le résultat transmis au modèle."""
        self.assertEqual(self.lancer(demande(appel(nom, arguments)), reponse(), **reglages), 0, self.sortie.stderr)
        message = self.requetes[1]["messages"][-1]
        self.assertEqual((message["role"], message["tool_call_id"]), ("tool", "a1"))
        return json.loads(message["content"])

    # ---- La boucle ----

    def test_sans_outil(self):
        self.assertEqual(self.lancer(reponse("Bonjour é.")), 0)
        self.assertEqual(self.sortie.stdout, "Bonjour é.\n")
        self.assertIn("tours=1 appels=0", self.sortie.stderr)

    def test_premiere_requete(self):
        self.lancer(reponse())
        requete = self.requetes[0]
        self.assertEqual(requete["tools"], json.loads(CONTRATS.read_text()))
        self.assertEqual([m["role"] for m in requete["messages"]], ["system", "user"])
        self.assertEqual(requete["messages"][1]["content"], "Pourquoi le site est-il lent ?")

    def test_aller_retour(self):
        a = appel("etat_service", {"service": "web"})
        self.assertEqual(self.lancer(demande(a), reponse()), 0)
        avant, apres = (r["messages"] for r in self.requetes)
        self.assertEqual(len(apres), len(avant) + 2)
        self.assertEqual((apres[-2]["role"], apres[-2]["tool_calls"]), ("assistant", [a]))
        self.assertIn("outil=etat_service statut=ok", self.sortie.stderr)
        self.assertIn("tours=2 appels=1", self.sortie.stderr)

    def test_parallele_et_ordre(self):
        self.lancer(demande(appel("etat_service", {"service": "lent"}, "x"), appel("etat_service", {"service": "web"}, "y"),
                            appel("etat_service", {"service": "lent", "z": 1}, "z"),
                            appel("etat_service", {"service": "lent"}, "w")), reponse())
        self.assertEqual([m["tool_call_id"] for m in self.requetes[1]["messages"][-4:]], ["x", "y", "z", "w"])
        self.assertLess(self.duree, 1.35 + (1 if "java" in COMMANDE[0] else 0))

    def test_limite_de_tours(self):
        scenario = [demande(appel("lire_journal", {"fichier": "web.log", "lignes": n})) for n in range(1, 20)]
        self.assertEqual(self.lancer(*scenario, TOURS_MAX="4"), 3)
        self.assertEqual((len(self.requetes), self.sortie.stdout), (4, ""))

    def test_repetition(self):
        self.assertEqual(self.lancer(demande(appel("etat_service", {"service": "web"}))), 4)
        self.assertEqual(self.sortie.stderr.count("statut=ok"), 2)
        self.assertEqual(self.sortie.stdout, "")

    def test_reponse_coupee(self):
        """Des arguments coupés peuvent rester du JSON valable : rien ne doit s'exécuter."""
        self.assertEqual(self.lancer({**demande(appel("etat_service", {"service": "web"})), "finish_reason": "length"}), 1)
        self.assertNotIn("outil=", self.sortie.stderr)

    def test_modele_en_panne(self):
        self.assertEqual(self.lancer(500), 1)
        self.assertNotIn("cle-secrete", self.sortie.stderr)

    def test_usage(self):
        self.assertEqual(self.lancer(reponse(), arguments=()), 2)
        self.assertEqual(self.lancer(reponse(), arguments=("absent.json",)), 2)
        self.assertEqual(self.lancer(reponse(), JOURNAUX=""), 2)
        self.assertEqual(self.requetes, [])

    # ---- La validation ----

    def refus(self, nom, arguments, statut="refuse"):
        resultat = self.un(nom, arguments)
        self.assertEqual(set(resultat), {"erreur", "conseil"}, resultat)
        self.assertIn(f"statut={statut}", self.sortie.stderr)
        self.assertNotIn(str(self.racine), json.dumps(resultat))    # Les chemins internes ne sortent pas.
        return resultat

    def test_outil_inconnu(self):
        self.assertIn("lire_journal", self.refus("effacer_disque", {})["conseil"])
        self.assertNotIn("effacer_disque", self.sortie.stderr)      # Un nom inventé ne s'écrit pas dans nos journaux.

    def test_json_illisible(self):
        self.refus("etat_service", '{"service": ')

    def test_arguments_inattendus(self):
        for arguments in ({}, {"service": "web", "force": True}, ["web"], "null"):
            with self.subTest(arguments):
                self.refus("etat_service", arguments)

    def test_chemins_hostiles(self):
        for fichier in ("../secret.log", "/etc/passwd", "a/../web.log", "web.log\n", "web.log\x00.log", ".log", "", 7, None):
            with self.subTest(fichier):
                self.refus("lire_journal", {"fichier": fichier, "lignes": 5})

    def test_lien_symbolique(self):
        self.refus("lire_journal", {"fichier": "lien.log", "lignes": 5}, "erreur")
        self.assertNotIn("MOTDEPASSE", json.dumps(self.requetes))

    def test_nombre_de_lignes(self):
        for lignes in (0, 201, -1, 2.5, True, "5", None, 10 ** 12):
            with self.subTest(lignes):
                self.refus("lire_journal", {"fichier": "web.log", "lignes": lignes})

    def test_pas_de_shell(self):
        for service in ("web; id", "$(id)", "--help", "web\n", 3, ["web"]):
            with self.subTest(service):
                conseil = self.refus("etat_service", {"service": service})["conseil"]
                if isinstance(service, str):
                    self.assertIn("web, base", conseil)             # Le modèle apprend les valeurs permises.

    # ---- Les outils ----

    def test_lister(self):
        self.assertEqual(self.un("lister_journaux", {}), {"resultat": ["base.log", "web.log"]})

    def test_lire(self):
        self.assertEqual(self.un("lire_journal", {"fichier": "web.log", "lignes": 2}),
                         {"resultat": "ligne 299 é\nligne 300 é", "tronque": False})
        self.assertEqual(self.un("lire_journal", {"fichier": "base.log", "lignes": 200})["resultat"],
                         "démarrage\nFATAL disque plein")

    def test_journal_absent(self):
        self.assertIn("lister_journaux", self.refus("lire_journal", {"fichier": "absent.log", "lignes": 5}, "erreur")["conseil"])

    def test_resultat_tronque(self):
        for maximum in range(20, 24):                               # Une coupure tombe forcément au milieu d'un « é ».
            with self.subTest(maximum):
                r = self.un("lire_journal", {"fichier": "web.log", "lignes": 200}, TAILLE_MAX=str(maximum))
                self.assertTrue(r["tronque"])
                self.assertTrue("ligne 299 é\nligne 300 é".endswith(r["resultat"]), r)
                self.assertGreaterEqual(len(r["resultat"].encode()), maximum - 3)

    def test_code_de_la_sonde(self):
        self.assertEqual(self.un("etat_service", {"service": "base"}), {"resultat": "failed", "code": 3})

    def test_sonde_bloquee(self):
        resultat = self.un("etat_service", {"service": "bloque"}, DELAI_OUTIL_MS="300")
        self.assertEqual(set(resultat), {"erreur", "conseil"})
        self.assertIn("statut=delai", self.sortie.stderr)
        self.assertLess(self.duree, 4)

    def test_la_cle_ne_sort_pas(self):
        self.assertEqual(self.un("etat_service", {"service": "curieux"}), {"resultat": "[]", "code": 0})


if __name__ == "__main__":
    unittest.main()
