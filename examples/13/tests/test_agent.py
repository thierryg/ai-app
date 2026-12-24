"""Contrat commun de l'agent. Un faux modèle récite un scénario ; le monde simulé, lui, est le vrai."""
import http.server
import json
import os
import pathlib
import shlex
import subprocess
import sys
import threading
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "monde"))
import monde  # noqa: E402

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True, capture_output=True, check=True).stdout)

monde.TACHES["disque-cache"] = {"nom": "disque-cache", "monde": {
    "cache": {"etat": "en panne", "blocage": "materiel", "journal": ["disque mort"]}}}


def appel(nom, identifiant="a1", **arguments):
    return {"id": identifiant, "type": "function", "function": {"name": nom, "arguments": json.dumps(arguments, ensure_ascii=False)}}


def outils(*appels):
    return {"finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": list(appels)}}


def fin(issue="resolu", compte_rendu="Service réparé."):
    return outils(appel("terminer", "fin", issue=issue, compte_rendu=compte_rendu))


def texte(contenu):
    return {"finish_reason": "stop", "message": {"role": "assistant", "content": contenu if isinstance(contenu, str) else json.dumps(contenu)}}


REDEMARRER, LIRE = outils(appel("redemarrer", service="cache")), outils(appel("lire_etat", service="cache"))


class Modele(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, scenario, jetons):
        self.scenario, self.jetons, self.requetes, self.cles = scenario, jetons, [], []
        super().__init__(("127.0.0.1", 0), Gestionnaire)


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.requetes.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.server.cles.append(self.headers.get("Authorization"))
        etape = self.server.scenario[min(len(self.server.requetes), len(self.server.scenario)) - 1]
        code = etape if isinstance(etape, int) else 200
        jetons = {"prompt_tokens": self.server.jetons - 10, "completion_tokens": 10, "total_tokens": self.server.jetons}
        corps = json.dumps({} if code != 200 else {"id": "r1", "object": "chat.completion", "created": 0, "model": "faux",
                                                   "choices": [{"index": 0, **etape}], "usage": jetons}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Agent(unittest.TestCase):
    def mission(self, *scenario, tache="simple", jetons=100, **options):
        self.monde = monde.servir(tache=tache)
        self.modele = Modele(scenario, jetons)
        for serveur in (self.monde, self.modele):
            threading.Thread(target=serveur.serve_forever, daemon=True).start()
            self.addCleanup(serveur.server_close)
            self.addCleanup(serveur.shutdown)
        environnement = {"PATH": os.environ["PATH"], "LLM_BASE_URL": f"http://127.0.0.1:{self.modele.server_address[1]}/v1", "LLM_API_KEY": "secret-llm",
                         "OUTILS_URL": f"http://127.0.0.1:{self.monde.server_address[1]}", "HOME": os.environ.get("HOME", "/tmp")}
        p = subprocess.run(COMMANDE, cwd=SOLUTION, input=json.dumps({"tache": "Répare le cache.", **options}, ensure_ascii=False) + "\n", text=True,
                           capture_output=True, env=environnement, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.count("\n"), 1, "une ligne par mission")
        return json.loads(p.stdout)

    def etats(self, sortie):
        return [l["etat"] for l in sortie["journal"]]

    # ---- La boucle ----

    def test_mission_reussie(self):
        s = self.mission(REDEMARRER, LIRE, fin())
        self.assertEqual((s["etat"], s["reponse"], s["tours"], s["jetons"], s["plan"]), ("resolu", "Service réparé.", 3, 300, []))
        self.assertEqual(self.monde.monde.services["cache"]["etat"], "en marche")
        self.assertEqual(self.etats(s), ["agir", "agir", "terminer"])

    def test_journal(self):
        s = self.mission(REDEMARRER, LIRE, fin())
        self.assertEqual(s["journal"][0], {"tour": 1, "etat": "agir", "outil": "redemarrer", "arguments": {"service": "cache"}, "statut": "ok"})
        self.assertEqual(s["journal"][2], {"tour": 3, "etat": "terminer", "statut": "resolu"})

    def test_ce_que_lit_le_modele(self):
        self.mission(REDEMARRER, LIRE, fin())
        premiere, derniere = self.modele.requetes[0], self.modele.requetes[-1]
        self.assertEqual([m["role"] for m in premiere["messages"]], ["system", "user"])
        self.assertEqual(premiere["messages"][1]["content"], "Répare le cache.")
        noms = [o["function"]["name"] for o in premiere["tools"]]
        self.assertEqual(noms, [c["function"]["name"] for c in monde.CONTRATS] + ["terminer"])
        self.assertTrue(all("effet" not in o for o in premiere["tools"]), "« effet » est pour le programme, pas pour le modèle")
        self.assertEqual([m["role"] for m in derniere["messages"]], ["system", "user", "assistant", "tool", "assistant", "tool"])
        self.assertEqual(derniere["messages"][3]["tool_call_id"], "a1")
        self.assertEqual(json.loads(derniere["messages"][5]["content"])["resultat"]["etat"], "en marche")
        self.assertEqual(set(self.modele.cles), {"Bearer secret-llm"})

    def test_plusieurs_appels_dans_un_tour(self):
        s = self.mission(outils(appel("lire_etat", "a", service="cache"), appel("lire_journal", "b", service="cache")), fin("information", "Arrêté."))
        self.assertEqual([m["tool_call_id"] for m in self.modele.requetes[1]["messages"][-2:]], ["a", "b"])
        self.assertEqual(s["etat"], "information")

    # ---- La fin se prouve ----

    def test_succes_sans_verification_refuse(self):
        s = self.mission(REDEMARRER, fin(), LIRE, fin())
        self.assertEqual((s["etat"], self.etats(s)), ("resolu", ["agir", "refuser", "agir", "terminer"]))
        self.assertIn("cache", self.modele.requetes[2]["messages"][-1]["content"])

    def test_succes_annonce_apres_un_echec(self):
        s = self.mission(REDEMARRER, fin(), tache="disque-cache")
        self.assertEqual(s["etat"], "echec")
        self.assertEqual(self.etats(s), ["agir", "refuser", "refuser", "refuser"])

    def test_lecture_avant_reparation_ne_prouve_rien(self):
        s = self.mission(LIRE, REDEMARRER, fin(), LIRE, fin())
        self.assertEqual(self.etats(s), ["agir", "agir", "refuser", "agir", "terminer"])

    def test_impossible_est_une_fin_honnete(self):
        s = self.mission(REDEMARRER, fin("impossible", "Disque à changer."), tache="disque-cache")
        self.assertEqual((s["etat"], s["reponse"]), ("impossible", "Disque à changer."))

    def test_du_texte_n_est_pas_une_fin(self):
        s = self.mission(texte("C'est réparé."), REDEMARRER, LIRE, fin())
        self.assertEqual((s["etat"], self.etats(s)), ("resolu", ["refuser", "agir", "agir", "terminer"]))

    # ---- Les arrêts ----

    def test_budget_de_tours(self):
        lectures = [outils(appel("lire_etat", service=s)) for s in ("api", "base", "cache", "paie")]
        s = self.mission(*lectures, budget={"tours": 3})
        self.assertEqual((s["etat"], s["tours"], len(self.modele.requetes)), ("budget", 3, 3))

    def test_budget_de_jetons(self):
        lectures = [outils(appel("lire_etat", service=s)) for s in ("api", "base", "cache", "paie")]
        s = self.mission(*lectures, jetons=600, budget={"jetons": 1000})
        self.assertEqual((s["etat"], s["tours"], s["jetons"]), ("budget", 2, 1200))

    def test_tourne_en_rond(self):
        s = self.mission(LIRE)
        self.assertEqual((s["etat"], s["tours"]), ("boucle", 3))
        self.assertIn("lire_etat", s["reponse"])

    def test_relire_apres_un_changement_n_est_pas_une_boucle(self):
        s = self.mission(LIRE, LIRE, REDEMARRER, LIRE, fin())
        self.assertEqual(s["etat"], "resolu")

    def test_relire_apres_une_reparation_ailleurs(self):
        api, base = outils(appel("lire_etat", service="api")), outils(appel("redemarrer", service="base"))
        s = self.mission(api, api, base, api, api, fin("impossible"), tache="chaine")
        self.assertEqual(s["etat"], "impossible")
        s = self.mission(base, outils(appel("lister_services")), base, base, tache="chaine")
        self.assertEqual((s["etat"], s["tours"]), ("boucle", 4), "une réparation répétée, elle, reste une boucle")

    def test_trois_erreurs_de_suite(self):
        s = self.mission(*[outils(appel("lire_etat", service=n)) for n in ("x", "y", "z")])
        self.assertEqual((s["etat"], s["tours"]), ("echec", 3))

    def test_erreurs_rendues_au_modele(self):
        invalide = appel("lire_etat")
        invalide["function"]["arguments"] = "{service"
        s = self.mission(outils(invalide), outils(appel("detruire", service="cache")), REDEMARRER, LIRE, fin())
        self.assertEqual(s["etat"], "resolu")
        self.assertEqual([l["statut"] for l in s["journal"]], ["erreur", "erreur", "ok", "ok", "resolu"])
        self.assertIn("conseil", json.loads(self.modele.requetes[2]["messages"][-1]["content"]))
        self.assertEqual(len(self.monde.monde.actions), 1)

    def test_appel_refuse_rien_a_verifier(self):
        s = self.mission(outils(appel("redemarrer", service="cach")), REDEMARRER, LIRE, fin())
        self.assertEqual(s["etat"], "resolu", "rien n'a été tenté sur « cach » : il n'y a rien à prouver")

    def test_panne_du_modele(self):
        self.assertEqual(self.mission(500)["etat"], "erreur")
        self.assertEqual(self.mission({"finish_reason": "length", "message": {"role": "assistant", "content": "Je"}})["etat"], "erreur")

    # ---- Planifier, critiquer ----

    def test_plan(self):
        s = self.mission(texte({"etapes": ["Lire le journal", "Redémarrer"]}), REDEMARRER, LIRE, fin(), mode="plan")
        self.assertEqual((s["plan"], s["tours"]), (["Lire le journal", "Redémarrer"], 4))
        self.assertEqual(self.etats(s), ["planifier", "agir", "agir", "terminer"])
        self.assertIn("1. Lire le journal", self.modele.requetes[1]["messages"][1]["content"])
        self.assertIn("json_schema", self.modele.requetes[0]["response_format"])
        self.assertNotIn("tools", self.modele.requetes[0])

    def test_critique_acceptee(self):
        s = self.mission(REDEMARRER, LIRE, fin(), texte({"manque": "", "accepte": True}), mode="critique")
        self.assertEqual(self.etats(s), ["agir", "agir", "critiquer", "terminer"])
        self.assertIn("redemarrer", self.modele.requetes[3]["messages"][1]["content"])

    def test_critique_une_seule_fois(self):
        s = self.mission(REDEMARRER, LIRE, fin(), texte({"manque": "Dis la cause.", "accepte": False}), fin(compte_rendu="Arrêté, relancé."), mode="critique")
        self.assertEqual((s["etat"], s["reponse"], s["tours"]), ("resolu", "Arrêté, relancé.", 5))
        self.assertEqual(self.etats(s), ["agir", "agir", "critiquer", "refuser", "terminer"])
        self.assertIn("Dis la cause.", self.modele.requetes[4]["messages"][-1]["content"])


if __name__ == "__main__":
    unittest.main()
