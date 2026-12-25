import json
import pathlib
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import service  # noqa: E402

JETONS = {"agent": "a-essai", "astreinte": "b-essai"}


class Remediation(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = pathlib.Path(d.name)
        # Les « services » sont des fichiers. redemarrer les crée ; verifier regarde s'ils existent ; web-9 ne se répare pas.
        sh = lambda texte: ["sh", "-c", f"cd '{self.d}' && {texte}", "sh", "{cible}"]
        self.commandes = {"redemarrer": sh('[ "$1" = web-9 ] || touch "$1"'), "demarrer": sh(': > "essai-$1"'), "arreter": sh('rm -f "$1" "essai-$1"; echo x >> arrets'), "purger": sh("sleep 5"), "verifier": sh('[ -e "$1" ]')}
        self.politique = json.loads((ICI / "politique.json").read_text(encoding="utf-8"))
        self.niveau(4)

    def niveau(self, n, **plus):
        self.politique["agents"]["remediation"]["niveau"] = n
        self.r = service.Remediation(self.politique, self.commandes, self.d / "journal", a_blanc=False, **plus)
        self.s = service.creer(self.r, JETONS)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def poster(self, chemin, objet, qui="agent"):
        q = urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}{chemin}", json.dumps(objet).encode(), {"Authorization": f"Bearer {JETONS.get(qui, 'faux')}"})
        try:
            with urllib.request.urlopen(q, timeout=10) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.load(e)

    def proposer(self, outil="redemarrer", cible="web-1", **plus):
        return self.poster("/propositions", {"outil": outil, "cible": cible, "pourquoi": "essai"} | plus)

    def test_agir_et_verifier(self):
        self.assertEqual(self.proposer(), (200, {"numero": 1, "etat": "reussie", "defait": None, "a_blanc": False}))
        self.assertTrue((self.d / "web-1").exists())

    def test_ce_qui_ne_repare_pas_n_est_pas_reussi(self):
        self.assertEqual(self.proposer(cible="web-9")[1]["etat"], "ratee")
        self.assertEqual(self.proposer("demarrer", "file")[1], {"numero": 2, "etat": "ratee", "defait": True, "a_blanc": False})
        self.assertFalse((self.d / "essai-file").exists())         # Démarré, pas sain : arrêté à nouveau.

    def test_accord(self):
        self.niveau(2)
        self.assertEqual(self.proposer()[1], {"numero": 1, "etat": "attente", "raison": "niveau 2, action reversible"})
        self.assertFalse((self.d / "web-1").exists())
        self.assertEqual(self.poster("/accords/1", {"oui": True, "par": "inès"}, "agent")[0], 401)       # L'agent ne s'approuve pas.
        self.assertEqual(self.poster("/accords/1", {"oui": True, "par": "inès"}, "astreinte")[1]["etat"], "reussie")
        self.assertEqual(self.poster("/accords/1", {"oui": True, "par": "inès"}, "astreinte"), (409, {"erreur": "action faite"}))
        self.proposer()
        self.assertEqual(self.poster("/accords/2", {"oui": False, "par": "tom"}, "astreinte")[1], {"numero": 2, "etat": "refusee", "raison": "par tom"})

    def test_refus(self):
        self.assertEqual(self.proposer(cible="base")[1], {"numero": 1, "etat": "refusee", "raison": "hors du périmètre"})
        for cible in ("--now", "web-1; id", "../web-1", "", "Web-1", 3):
            self.assertEqual(self.proposer(cible=cible), (409, {"erreur": "proposition invalide"}))
        self.assertEqual(self.poster("/propositions", {}, "personne")[0], 401)
        self.assertEqual(self.poster("/accords/1", {}, "astreinte")[0], 400)

    def test_arret_et_reprise(self):
        self.assertEqual(self.poster("/arret", {"par": "inès", "motif": "essai"}, "astreinte")[0], 200)
        self.assertEqual(self.proposer(), (409, {"erreur": "arrêt d'urgence, par inès"}))
        self.niveau(4)                                             # Un redémarrage du service n'efface pas l'arrêt.
        self.assertEqual(self.proposer()[0], 409)
        self.assertEqual(self.poster("/reprise", {"par": "inès"}, "astreinte")[0], 409)
        self.assertEqual(self.poster("/reprise", {"par": "tom"}, "astreinte")[0], 200)
        self.assertEqual(self.proposer()[0], 200)

    def test_delai(self):
        """Une commande qui ne finit pas est ratée, et ne bloque pas l'arrêt d'urgence."""
        self.niveau(4, delai=0.5)
        self.proposer("purger")
        debut = time.monotonic()
        threading.Thread(target=self.poster, args=("/accords/1", {"oui": True, "par": "tom"}, "astreinte")).start()
        time.sleep(0.1)
        self.poster("/arret", {"par": "inès", "motif": "essai"}, "astreinte")
        self.assertLess(time.monotonic() - debut, 3)
        self.assertEqual(self.r.s.actions[0]["etat"], "ratee")

    def test_a_blanc(self):
        self.r.a_blanc = True
        self.assertEqual(self.proposer()[1]["a_blanc"], True)
        self.assertFalse((self.d / "web-1").exists())

    def test_copie_du_chapitre(self):
        origine = ICI.parents[1] / "examples/29/solution/python3/superviseur.py"
        if not origine.exists():
            self.skipTest("chapitre 29 absent")
        self.assertEqual((ICI / "superviseur.py").read_text(encoding="utf-8"), origine.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
