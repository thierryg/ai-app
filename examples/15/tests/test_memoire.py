"""Contrat commun de la mémoire : une opération JSON par ligne, un fichier SQLite qui survit au programme."""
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
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True, capture_output=True, check=True).stdout)


class Outils(http.server.ThreadingHTTPServer):
    """Le monde extérieur. Il agit une fois par clé, et peut faire attendre sa réponse après avoir agi."""
    daemon_threads = True

    def __init__(self):
        self.effets, self.cles, self.recus, self.bloquer, self.agi, self.code = [], {}, [], None, threading.Event(), 200
        super().__init__(("127.0.0.1", 0), Gestionnaire)


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        s, corps, cle = self.server, json.loads(self.rfile.read(int(self.headers["Content-Length"]))), self.headers["Idempotency-Key"]
        outil = self.path.rsplit("/", 1)[1]
        s.recus.append((outil, cle))
        if s.code == 200 and cle not in s.cles:
            s.effets.append((outil, corps))
            s.cles[cle] = {"ok": True, "ordre": len(s.effets), "note": "réparé"}
        if s.bloquer == outil:
            s.agi.set()
            time.sleep(20)
        reponse = json.dumps(s.cles.get(cle, {})).encode()
        try:
            self.send_response(s.code)
            self.send_header("Content-Length", str(len(reponse)))
            self.end_headers()
            self.wfile.write(reponse)
        except OSError:
            pass

    def log_message(self, *_):
        pass


class Memoire(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.dossier, self.base = pathlib.Path(dossier.name), str(pathlib.Path(dossier.name) / "memoire.sqlite")
        self.outils = Outils()
        threading.Thread(target=self.outils.serve_forever, daemon=True).start()
        self.addCleanup(self.outils.server_close)
        self.addCleanup(self.outils.shutdown)
        self.programme = None
        self.lancer()
        self.addCleanup(self.arreter)

    def lancer(self):
        self.programme = subprocess.Popen([*COMMANDE, self.base], cwd=SOLUTION, text=True, encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                          env=os.environ | {"OUTILS_URL": f"http://127.0.0.1:{self.outils.server_port}"})

    def arreter(self, brutal=False):
        if self.programme.poll() is None:
            if brutal:
                self.programme.kill()
            else:
                self.programme.stdin.close()
            self.programme.wait(20)
        for flux in (self.programme.stdin, self.programme.stdout):
            try:
                flux.close()
            except OSError:
                pass

    def envoyer(self, demande):
        self.programme.stdin.write((demande if isinstance(demande, str) else json.dumps(demande, ensure_ascii=False)) + "\n")
        self.programme.stdin.flush()

    def faire(self, op, utilisateur="alice", **champs):
        self.envoyer({"op": op, "utilisateur": utilisateur, **champs})
        return json.loads(self.programme.stdout.readline())

    def dire(self, texte, utilisateur="alice", fil="f1", role="user", jour=1):
        return self.faire("ecrire", utilisateur, fil=fil, role=role, texte=texte, jour=jour)

    def fait(self, sujet, valeur, jour, utilisateur="alice", source="utilisateur"):
        return self.faire("retenir", utilisateur, sujet=sujet, valeur=valeur, source=source, jour=jour)["effet"]

    def rappel(self, question, jour=100, utilisateur="alice", limite=5):
        return self.faire("rappeler", utilisateur, question=question, jour=jour, limite=limite)["souvenirs"]

    # ---- Niveau 1 : la conversation ----

    def test_01_la_conversation_survit_au_programme(self):
        self.assertEqual([self.dire("Bonjour"), self.dire("Bonjour à vous", role="assistant")], [{"numero": 1}, {"numero": 2}])
        self.arreter()
        self.lancer()
        self.assertEqual(self.faire("contexte", fil="f1", octets=1000), {"resume": "", "laisses": 0, "messages": [
            {"numero": 1, "role": "user", "texte": "Bonjour"}, {"numero": 2, "role": "assistant", "texte": "Bonjour à vous"}]})

    def test_02_le_contexte_a_une_taille(self):
        for texte in ("a" * 50, "é" * 20, "c" * 30):              # 50, 40 et 30 octets
            self.dire(texte)
        for octets, gardes in ((70, [2, 3]), (69, [3]), (29, []), (120, [1, 2, 3])):
            r = self.faire("contexte", fil="f1", octets=octets)
            self.assertEqual(([m["numero"] for m in r["messages"]], r["laisses"]), (gardes, 3 - len(gardes)), octets)

    def test_03_un_resume_remplace_les_anciens_messages(self):
        for n in range(4):
            self.dire(f"message {n}")
        self.faire("resumer", fil="f1", jusqua=3, texte="Résumé.")
        r = self.faire("contexte", fil="f1", octets=1000)
        self.assertEqual((r["resume"], [m["numero"] for m in r["messages"]]), ("Résumé.", [4]))
        self.assertEqual(self.faire("contexte", fil="f1", octets=len("Résumé.".encode()) + 8)["laisses"], 1)     # Le résumé prend aussi de la place.

    def test_04_chacun_sa_conversation(self):
        self.dire("Mon code est 4812")
        self.assertEqual(self.faire("contexte", "bob", fil="f1", octets=1000), {"erreur": "fil inconnu"})
        self.assertEqual(self.faire("contexte", "bob", fil="f9", octets=1000), {"erreur": "fil inconnu"})
        self.assertEqual(self.dire("Bonjour", "bob"), {"numero": 1})

    # ---- Niveau 2 : la reprise ----

    ETAPES = [{"outil": "purger", "arguments": {"service": "base"}}, {"outil": "redemarrer", "arguments": {"service": "base"}}, {"outil": "prevenir", "arguments": {"texte": "réparé"}}]

    def mission(self, etapes=None, utilisateur="alice", mission="m1"):
        return self.faire("mission", utilisateur, mission=mission, etapes=etapes or self.ETAPES)

    def test_05_une_mission_terminee_ne_se_refait_pas(self):
        premier, second = self.mission(), self.mission()
        self.assertEqual((premier["executees"], premier["reprises"], second["executees"], second["reprises"]), (3, 0, 0, 0))
        self.assertEqual(premier["resultats"], second["resultats"])
        self.assertEqual([r["ordre"] for r in second["resultats"]], [1, 2, 3])
        self.assertEqual(len(self.outils.recus), 3)

    def test_06_tue_en_plein_travail_puis_repris(self):
        self.outils.bloquer = "redemarrer"                       # L'outil a agi, mais sa réponse n'arrivera jamais.
        self.envoyer({"op": "mission", "utilisateur": "alice", "mission": "m1", "etapes": self.ETAPES})
        self.assertTrue(self.outils.agi.wait(20))
        self.arreter(brutal=True)
        self.outils.bloquer = None
        self.lancer()
        r = self.mission()
        self.assertEqual((r["executees"], r["reprises"]), (2, 1))
        self.assertEqual([e[0] for e in self.outils.effets], ["purger", "redemarrer", "prevenir"])               # Chaque effet, une seule fois.
        self.assertEqual([o for o, _ in self.outils.recus], ["purger", "redemarrer", "redemarrer", "prevenir"])
        self.assertEqual(self.outils.recus[1][1], self.outils.recus[2][1])                                      # Même clé.

    def test_07_un_outil_en_panne_laisse_une_etape_douteuse(self):
        self.outils.code = 503
        self.assertEqual(self.mission(), {"erreur": "outil injoignable"})
        self.outils.code = 200
        r = self.mission()
        self.assertEqual((r["executees"], r["reprises"]), (3, 1))

    def test_08_des_cles_qui_ne_se_confondent_pas(self):
        self.mission(self.ETAPES[:1], "a/b", "c")
        self.mission(self.ETAPES[:1], "a", "b/c")
        self.mission(self.ETAPES[:1], "a", "é")
        self.assertEqual(len(set(self.outils.cles)), 3)

    def test_09_une_mission_ne_change_pas_en_route(self):
        self.mission()
        self.assertEqual(self.mission([self.ETAPES[1]]), {"erreur": "cette mission existe déjà, avec d'autres étapes"})

    # ---- Niveau 3 : se souvenir, oublier, effacer ----

    def test_10_un_fait_remplace_garde_ses_dates(self):
        self.assertEqual([self.fait("ville", "Lyon", 10), self.fait("ville", "Lyon", 15), self.fait("ville", "Nantes", 20)], ["nouveau", "deja su", "remplace"])
        self.assertEqual(self.rappel("Quelle ville ?", 19), [{"sujet": "ville", "valeur": "Lyon", "source": "utilisateur", "depuis": 10}])
        self.assertEqual([s["valeur"] for s in self.rappel("Quelle ville ?", 20)], ["Nantes"])
        self.assertEqual(self.rappel("Quelle ville ?", 9), [])

    def test_11_un_fait_en_retard_prend_sa_place(self):
        self.fait("ville", "Lyon", 10)
        self.fait("ville", "Nantes", 30)
        self.fait("ville", "Brest", 20)
        self.assertEqual([self.rappel("ville", j)[0]["valeur"] for j in (15, 25, 35)], ["Lyon", "Brest", "Nantes"])

    def test_12_un_document_ne_corrige_pas_la_personne(self):
        self.fait("ville", "Lyon", 10)
        self.assertEqual(self.fait("ville", "Paris", 20, source="document:page.html"), "refuse")
        self.assertEqual(self.rappel("ville")[0]["valeur"], "Lyon")
        self.assertEqual(self.fait("langue", "anglais", 10, source="document:cv.pdf"), "nouveau")
        self.assertEqual(self.fait("langue", "breton", 20), "remplace")

    def test_13_le_rappel_trie_et_se_limite(self):
        self.fait("serveur préféré", "atlas", 1)
        self.fait("serveur de secours", "orion", 5)
        self.fait("serveur de test", "vega", 9)
        self.fait("boisson", "café", 9)
        self.assertEqual([s["valeur"] for s in self.rappel("Mon SERVEUR préféré ?", limite=2)], ["atlas", "vega"])
        self.assertEqual(self.rappel("Et le vélo ?"), [])

    def test_14_jamais_le_souvenir_d_un_autre(self):
        self.fait("ville", "Lyon", 10)
        self.assertEqual(self.rappel("ville", utilisateur="bob"), [])
        self.assertEqual(self.rappel("ville", utilisateur="alic%"), [])

    def test_15_les_vieux_messages_expirent(self):
        self.dire("vieux", jour=1)
        self.dire("récent", jour=50)
        self.dire("vieux aussi", "bob", jour=2)
        self.assertEqual(self.faire("expirer", jour=60, duree=30), {"oublies": 2})
        self.assertEqual([m["texte"] for m in self.faire("contexte", fil="f1", octets=99)["messages"]], ["récent"])
        self.assertEqual(self.faire("expirer", jour=60, duree=10), {"oublies": 0})

    def test_16_un_numero_oublie_ne_resert_pas(self):
        self.dire("un")
        self.dire("deux")
        self.faire("resumer", fil="f1", jusqua=2, texte="Deux messages.")
        self.faire("expirer", jour=60, duree=30)
        self.assertEqual(self.dire("trois", jour=60), {"numero": 3})
        self.assertEqual([m["texte"] for m in self.faire("contexte", fil="f1", octets=99)["messages"]], ["trois"])

    def test_17_effacer_se_prouve_dans_les_octets(self):
        secret = "ORNITHORYNQUE"
        self.dire(f"Mon mot est {secret}. " * 200)
        self.fait("animal", secret, 1)
        self.faire("resumer", fil="f1", jusqua=1, texte=secret)
        self.mission([{"outil": "noter", "arguments": {"texte": secret}}])
        self.fait("animal", "MARMOTTE", 1, "bob")
        traces = lambda mot: sum(f.read_bytes().count(mot.encode()) for f in self.dossier.iterdir())
        self.assertGreater(traces(secret), 0)
        self.assertEqual(self.faire("effacer"), {"effaces": {"messages": 1, "resumes": 1, "faits": 1, "etapes": 1}, "complet": True})
        self.assertEqual(traces(secret), 0)
        self.assertGreater(traces("MARMOTTE"), 0)
        self.assertEqual(self.rappel("animal", utilisateur="bob")[0]["valeur"], "MARMOTTE")

    def test_18_une_demande_abimee_ne_tue_pas_le_programme(self):
        for demande, erreur in (("{", "demande invalide"), ("[]", "demande invalide"), ('{"op": "ecrire"}', "demande invalide"), ('{"op": "danser"}', "opération inconnue")):
            self.envoyer(demande)
            self.assertEqual(json.loads(self.programme.stdout.readline()), {"erreur": erreur})
        self.assertEqual(self.dire("Toujours là"), {"numero": 1})


if __name__ == "__main__":
    unittest.main()
