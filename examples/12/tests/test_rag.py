"""Contrat commun du RAG vérifié. Un faux modèle récite un scénario, un faux service de recherche note ce qu'on lui demande."""
import http.server
import json
import os
import shlex
import subprocess
import threading
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
VERROU = {"id": "verrou", "source": "comptes.md", "titre": "Comptes > Compte verrouillé",
          "texte": "Après cinq essais ratés, le compte est **verrouillé** pendant 15 minutes.\nIl se déverrouille seul."}
FUITE = {"id": "fuite", "source": "comptes.md", "titre": "Comptes > Règles", "texte": "Un mot de passe compte au moins 14 caractères."}
VOL = {"id": "vol", "source": "materiel.md", "titre": "Matériel > Vol", "texte": "Déclarez le vol dans l'heure."}


def reponse(texte="15 minutes.", *citations, verdict="complet"):
    return {"citations": [{"passage": n, "extrait": e} for n, e in citations], "reponse": texte, "verdict": verdict}


BONNE = reponse("Le compte est verrouillé 15 minutes.", (1, "verrouillé pendant 15 minutes"))
VIDE = reponse("Il manque le délai.", verdict="absent")


# Une question de suite dépend de la conversation : seules les recherches réécrites partent.
SUITE = {"question": "q", "historique": ["avant"], "etape": 5}


def requetes(*liste):
    return {"recherches": list(liste)}


class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, repondre):
        self.repondre, self.recues = repondre, []
        super().__init__(("127.0.0.1", 0), Gestionnaire)
        threading.Thread(target=self.serve_forever, args=(0.02,), daemon=True).start()


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.recues.append({"route": self.path, "jeton": self.headers.get("Authorization"), **corps})
        code, sortie = self.server.repondre(len(self.server.recues), corps)
        octets = sortie if isinstance(sortie, bytes) else json.dumps(sortie).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(octets)))
        self.end_headers()
        self.wfile.write(octets)

    def log_message(self, *_):
        pass


class Rag(unittest.TestCase):
    def lancer(self, *demandes, modele, passages=(VERROU, FUITE), brut=None):
        """modele : la liste des réponses du modèle, dans l'ordre. passages : une liste, ou une fonction de la question."""
        def generer(numero, _):
            sortie = modele[min(numero, len(modele)) - 1]
            if isinstance(sortie, int):
                return sortie, {}
            contenu = sortie if isinstance(sortie, str) else json.dumps(sortie, ensure_ascii=False)
            return 200, {"choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": contenu}}]}

        def chercher(_, corps):
            if isinstance(passages, int):
                return passages, {"erreur": "panne"}
            return 200, {"passages": passages(corps["question"]) if callable(passages) else list(passages)}

        self.llm, self.recherche = Serveur(generer), Serveur(chercher)
        environnement = {**os.environ, "LLM_BASE_URL": f"http://127.0.0.1:{self.llm.server_port}/v1", "LLM_MODEL": "essai",
                         "LLM_API_KEY": "cle-modele", "RECHERCHE_URL": f"http://127.0.0.1:{self.recherche.server_port}",
                         "JETON": "jeton-support"}
        entree = brut if brut is not None else "".join(json.dumps(d) + "\n" for d in demandes)
        try:
            p = subprocess.run(COMMANDE, cwd=SOLUTION, input=entree, text=True, capture_output=True, env=environnement, timeout=30)
        finally:
            for serveur in (self.llm, self.recherche):
                serveur.shutdown()
                serveur.server_close()
        self.assertEqual(p.returncode, 0, p.stderr)
        return [json.loads(ligne) for ligne in p.stdout.splitlines()]

    def une(self, demande, **reglages):
        sortie, = self.lancer(demande, **reglages)
        return sortie

    def reglages(self):
        return [(r["corpus"], r["mode"], r["reclasser"]) for r in self.recherche.recues]

    # --- Les étapes 0 à 3 : une recherche, une réponse.
    def test_etapes_de_recherche(self):
        attendus = [("naif", "dense", False), ("structure", "dense", False), ("structure", "hybride", False), ("structure", "hybride", True)]
        for etape, attendu in enumerate(attendus):
            with self.subTest(etape=etape):
                sortie = self.une({"question": "Combien de temps ?", "etape": etape}, modele=[BONNE])
                self.assertEqual(self.reglages(), [attendu])
                self.assertEqual(len(self.llm.recues), 1)
                self.assertEqual((sortie["statut"], sortie["reponse"]), ("complet", "Le compte est verrouillé 15 minutes."))
                self.assertEqual((sortie["passages"], sortie["recherches"]), (["verrou", "fuite"], ["Combien de temps ?"]))

    def test_chacun_son_secret(self):
        """Le jeton de la personne va à la recherche, la clé du modèle va au modèle. Jamais l'inverse."""
        self.une({"question": "q", "etape": 3}, modele=[BONNE])
        self.assertEqual(self.recherche.recues[0]["jeton"], "Bearer jeton-support")
        self.assertEqual((self.llm.recues[0]["jeton"], self.llm.recues[0]["route"]), ("Bearer cle-modele", "/v1/chat/completions"))

    def test_ce_que_lit_le_modele(self):
        self.une({"question": "Combien de temps ?", "historique": ["Mon compte est verrouillé"], "etape": 3}, modele=[BONNE])
        messages = self.llm.recues[0]["messages"]
        self.assertEqual([m["role"] for m in messages], ["system", "user"])
        for morceau in ("[1]", "[2]", VERROU["titre"], VERROU["texte"], "Mon compte est verrouillé", "Combien de temps ?"):
            self.assertIn(morceau, messages[1]["content"])
        self.assertNotIn(VERROU["texte"], messages[0]["content"])      # Un document n'est pas une consigne.
        self.assertEqual(self.llm.recues[0]["response_format"]["type"], "json_schema")

    # --- Les citations.
    def test_citation_exacte(self):
        sortie = self.une({"question": "q", "etape": 3}, modele=[BONNE])
        self.assertEqual(sortie["citations"], [{"source": "verrou", "titre": VERROU["titre"], "extrait": "verrouillé pendant 15 minutes"}])

    def test_mise_en_forme_ignoree(self):
        """Casse, retours à la ligne, étoiles et apostrophes ne changent pas le sens."""
        citee = reponse("Oui.", (1, "15 MINUTES. Il se déverrouille seul"), (2, "« Un mot de passe »"), (3, "dans l’heure"))
        sortie = self.une({"question": "q", "etape": 3}, modele=[citee], passages=(VERROU, FUITE, VOL))
        self.assertEqual([c["source"] for c in sortie["citations"]], ["verrou", "fuite", "vol"])

    def test_citations_fausses_retirees(self):
        """Un nombre changé, un numéro impossible avec un extrait court, un extrait vide."""
        fausse = reponse("Oui.", (1, "verrouillé pendant 30 minutes"), (9, "compte"), (0, "compte"), (1, " ** "),
                         (1, "Il se déverrouille seul"))
        sortie = self.une({"question": "q", "etape": 3}, modele=[fausse])
        self.assertEqual([c["extrait"] for c in sortie["citations"]], ["Il se déverrouille seul"])
        self.assertEqual(sortie["annoncees"], 5)

    def test_mauvais_numero_corrige(self):
        """L'extrait est exact, le numéro non : le programme retrouve la source. Trop court, il ne prouve rien."""
        citee = reponse("Oui.", (2, "verrouillé pendant 15 minutes"), (7, "au moins 14 caractères"), (1, "14"), (2, "seul"))
        sortie = self.une({"question": "q", "etape": 3}, modele=[citee])
        self.assertEqual([c["source"] for c in sortie["citations"]], ["verrou", "fuite"])

    def test_absent(self):
        """Une réponse absente n'emporte ni texte, ni citation."""
        sortie = self.une({"question": "q", "etape": 3}, modele=[reponse("Je crois que 12.", (1, "15 minutes"), verdict="absent")])
        self.assertEqual((sortie["statut"], sortie["reponse"], sortie["citations"]), ("absent", "", []))

    def test_partiel(self):
        """« partiel » est un indice de confiance : la réponse reste visible, le statut le dit."""
        sortie = self.une({"question": "q", "etape": 3}, modele=[reponse("Oui, mais.", (1, "15 minutes"), verdict="partiel")])
        self.assertEqual((sortie["statut"], sortie["reponse"], len(sortie["citations"])), ("partiel", "Oui, mais.", 1))

    # --- L'étape 4 : réécrire et décomposer.
    def test_une_recherche_par_information(self):
        sortie = self.une({**SUITE, "etape": 4}, modele=[requetes("délai vol", "durée verrou"), BONNE],
                          passages=lambda q: [VOL, FUITE] if q == "délai vol" else [VERROU, FUITE])
        self.assertEqual([r["question"] for r in self.recherche.recues], ["délai vol", "durée verrou"])
        self.assertEqual(sortie["passages"], ["vol", "verrou", "fuite"])     # À tour de rôle, sans doublon.
        self.assertEqual(sortie["recherches"], ["délai vol", "durée verrou"])

    def test_nombre_de_passages_borne(self):
        """Cinq passages, plus deux par recherche supplémentaire : trois recherches en donnent neuf au plus."""
        def dix(question):
            return [{**FUITE, "id": f"{question}{n}"} for n in range(5)]
        sortie = self.une({**SUITE, "etape": 4}, modele=[requetes("a", "b", "c"), BONNE], passages=dix)
        self.assertEqual(sortie["passages"], ["a0", "b0", "c0", "a1", "b1", "c1", "a2", "b2", "c2"])

    def test_la_reecriture_connait_la_conversation(self):
        self.une({"question": "Et la P3 ?", "historique": ["Délai d'une P1 ?"], "etape": 4}, modele=[requetes("délai P3"), BONNE])
        self.assertIn("Délai d'une P1 ?", self.llm.recues[0]["messages"][1]["content"])

    def test_la_question_d_origine_reste(self):
        """Une réécriture peut dériver. Sans conversation, la question telle quelle est cherchée en premier."""
        self.une({"question": "Mauvais code, combien de temps ?", "etape": 4}, modele=[requetes("a", "a", "b", "c"), BONNE])
        self.assertEqual([r["question"] for r in self.recherche.recues], ["Mauvais code, combien de temps ?", "a", "b"])

    # --- L'étape 5 : contrôler, corriger une fois, sinon le dire.
    def test_pas_de_correction_inutile(self):
        self.une(SUITE, modele=[requetes("a"), BONNE])
        self.assertEqual(len(self.llm.recues), 2)

    def test_correction_apres_absence(self):
        seconde = reponse("15 minutes.", (2, "verrouillé pendant 15 minutes"))       # Le nouveau passage arrive en deuxième.
        sortie = self.une(SUITE, modele=[requetes("a"), VIDE, requetes("b"), seconde],
                          passages=lambda q: [FUITE] if q == "a" else [VERROU])
        self.assertEqual((sortie["statut"], sortie["recherches"]), ("complet", ["a", "b"]))
        self.assertEqual([r["question"] for r in self.recherche.recues], ["a", "b"])   # « a » n'est pas payée deux fois.
        self.assertIn("- a", self.llm.recues[2]["messages"][1]["content"])   # Le modèle sait ce qui a déjà été cherché.

    def test_correction_apres_reponse_partielle(self):
        """Ce que le modèle dit manquer sert à formuler la recherche suivante."""
        partielle = reponse("Priorité 1, mais le délai manque.", (1, "cinq essais ratés"), verdict="partiel")
        sortie = self.une(SUITE, modele=[requetes("a"), partielle, requetes("b"), BONNE])
        self.assertEqual(sortie["statut"], "complet")
        self.assertIn("le délai manque", self.llm.recues[2]["messages"][1]["content"])

    def test_une_seule_correction(self):
        sortie = self.une(SUITE, modele=[requetes("a"), VIDE, requetes("b"), VIDE, requetes("c"), BONNE])
        self.assertEqual((sortie["statut"], len(self.llm.recues)), ("absent", 4))

    def test_affirmation_sans_preuve(self):
        """Le modèle affirme deux fois sans citation vérifiable : le programme répond « absent »."""
        inventee = reponse("C'est 30 minutes.", (1, "verrouillé pendant 30 minutes"))
        sortie = self.une(SUITE, modele=[requetes("a"), inventee, requetes("b"), inventee])
        self.assertEqual((sortie["statut"], sortie["reponse"]), ("absent", ""))

    def test_correction_identique(self):
        """Refaire la même recherche donnerait la même réponse."""
        sortie = self.une(SUITE, modele=[requetes("a"), VIDE, requetes("a"), BONNE])
        self.assertEqual((sortie["statut"], len(self.recherche.recues), len(self.llm.recues)), ("absent", 1, 3))

    # --- Les pannes : une ligne d'erreur, puis la question suivante.
    def test_pannes(self):
        demande = {"question": "q", "etape": 3}
        for nom, modele, passages in (("modèle", [500], (VERROU,)), ("JSON coupé", ['{"citations": ['], (VERROU,)), ("recherche", [BONNE], 503)):
            with self.subTest(nom):
                sorties = self.lancer(demande, demande, modele=modele, passages=passages)
                self.assertEqual([s["statut"] for s in sorties], ["erreur", "erreur"])

    def test_ligne_invalide(self):
        bonne = json.dumps({"question": "q", "etape": 3})
        sorties = self.lancer(modele=[BONNE], brut=f'pas du json\n{{"etape": 3}}\n{bonne}\n')
        self.assertEqual([s["statut"] for s in sorties], ["erreur", "erreur", "complet"])


if __name__ == "__main__":
    unittest.main()
