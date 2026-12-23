"""Contrat commun du client de discussion. SOLUTION désigne le dossier de l'implémentation."""
import http.server
import json
import os
import pathlib
import shlex
import signal
import subprocess
import threading
import time
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
SCHEMA = pathlib.Path(__file__).resolve().parent.parent / "donnees/incident.schema.json"
INCIDENT = {"service": "PostgreSQL", "gravite": "haute", "hote": "db-3", "port": 5432}


def sse(objet, fin=b"\n"):
    texte = objet if isinstance(objet, str) else json.dumps(objet, ensure_ascii=False)
    return b"data: " + texte.encode() + fin + fin


def openai(*morceaux, raison="stop", terminer=True, usage=(12, 7)):
    blocs = [{"choices": [{"index": 0, "delta": {"role": "assistant", "content": None}, "finish_reason": None}]}]
    blocs += [{"choices": [{"index": 0, "delta": {"content": m}, "finish_reason": None}]} for m in morceaux]
    if terminer:
        blocs += [{"choices": [{"index": 0, "delta": {}, "finish_reason": raison}]},
                  {"choices": [], "usage": {"prompt_tokens": usage[0], "completion_tokens": usage[1]}}, "[DONE]"]
    return [sse(b) for b in blocs]


def anthropic(*morceaux, raison="end_turn", terminer=True):
    blocs = [{"type": "message_start", "message": {"usage": {
        "input_tokens": 4, "cache_read_input_tokens": 8, "cache_creation_input_tokens": 0, "output_tokens": 1}}},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}, {"type": "ping"}]
    blocs += [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": m}}
              for m in morceaux]
    if terminer:
        blocs += [{"type": "content_block_stop", "index": 0}, {"type": "un_type_futur"},
                  {"type": "message_delta", "delta": {"stop_reason": raison}, "usage": {"output_tokens": 7}},
                  {"type": "message_stop"}]
    return [f"event: {b['type']}\n".encode() + sse(b) for b in blocs]


class Serveur:
    """Rejoue un scénario par requête : (code, en-têtes, étapes). Une étape est un paquet ou une pause."""

    def __init__(self, *scenarios):
        self.requetes, self.instants, self.rupture = [], [], None
        verrou, moi = threading.Lock(), self

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with verrou:
                    rang = len(moi.requetes)
                    moi.requetes.append((self.path, dict(self.headers.items()), corps))
                    moi.instants.append(time.monotonic())
                code, entetes, etapes = scenarios[min(rang, len(scenarios) - 1)]
                try:
                    self.send_response(code)
                    self.send_header("Content-Type", "text/event-stream" if code == 200 else "application/json")
                    for nom, valeur in entetes.items():
                        self.send_header(nom, valeur)
                    self.end_headers()
                    for etape in etapes:
                        if isinstance(etape, bytes):
                            self.wfile.write(etape)
                            self.wfile.flush()
                        else:
                            time.sleep(etape)
                except OSError:
                    moi.rupture = time.monotonic()

            def log_message(self, *_):
                pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        self.http.daemon_threads = True
        self.base = f"http://127.0.0.1:{self.http.server_port}/v1"

    def __enter__(self):
        threading.Thread(target=self.http.serve_forever, args=(0.02,), daemon=True).start()
        return self

    def __exit__(self, *_):
        self.http.shutdown()
        self.http.server_close()


def ok(etapes):
    return 200, {}, etapes


def environnement(base, **reglages):
    propre = {k: v for k, v in os.environ.items() if not k.startswith("LLM_")}
    return {**propre, "LLM_BASE_URL": base, "LLM_API_KEY": "cle-secrete-42", "ATTENTE_MS": "20", **reglages}


def lancer(serveur, *arguments, question="Que fait un serveur ?", **reglages):
    r = subprocess.run([*COMMANDE, *arguments], cwd=SOLUTION, input=question.encode(), capture_output=True,
                       timeout=30, env=environnement(serveur.base, **reglages))
    r.stdout, r.stderr = r.stdout.decode(), r.stderr.decode()
    return r


class Discuter(unittest.TestCase):
    def verifier(self, r, code, texte):
        self.assertEqual((r.returncode, r.stdout.strip("\n")), (code, texte), r.stderr)
        self.assertNotIn("cle-secrete-42", r.stdout + r.stderr)

    def test_texte_et_consommation(self):
        with Serveur(ok(openai("Un ", "serveur", " répond."))) as s:
            r = lancer(s, "discuter")
        self.verifier(r, 0, "Un serveur répond.")
        self.assertIn("fin=complet entree=12 sortie=7", r.stderr)
        chemin, entetes, corps = s.requetes[0]
        self.assertEqual(chemin, "/v1/chat/completions")
        self.assertEqual({k.lower(): v for k, v in entetes.items()}["authorization"], "Bearer cle-secrete-42")
        self.assertEqual(corps["messages"], [{"role": "user", "content": "Que fait un serveur ?"}])
        self.assertIs(corps["stream"], True)
        self.assertIs(corps["stream_options"]["include_usage"], True)

    def test_un_octet_par_paquet(self):
        texte = "Été 2026 : « ça marche » 😀"
        octets = b"".join(openai(texte[:9], texte[9:]))
        with Serveur(ok([bytes([o]) for o in octets])) as s:
            self.verifier(lancer(s, "discuter"), 0, texte)

    def test_plusieurs_evenements_par_paquet(self):
        with Serveur(ok([b"".join(openai("a", "b", "c"))])) as s:
            self.verifier(lancer(s, "discuter"), 0, "abc")

    def test_details_de_sse(self):
        """Commentaires, fins de ligne CRLF, espace facultatif et données sur deux lignes."""
        coupe = b'data:{"choices":[{"index":0,\r\ndata: "delta":{"content":"oui"},"finish_reason":null}]}\r\n\r\n'
        with Serveur(ok([b": coucou\r\n\r\n", coupe, *openai(" !")])) as s:
            self.verifier(lancer(s, "discuter"), 0, "oui !")

    def test_affichage_au_fil_de_l_eau(self):
        blocs = openai("Premier", " second")
        with Serveur(ok([*blocs[:2], 1.5, *blocs[2:]])) as s:
            p = subprocess.Popen([*COMMANDE, "discuter"], cwd=SOLUTION, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environnement(s.base))
            p.stdin.write(b"?")
            p.stdin.close()
            recu = p.stdout.read(7)
            ecoule = time.monotonic() - s.instants[0]
            reste = p.stdout.read()
            p.stderr.read()
            p.wait()
            p.stdout.close()
            p.stderr.close()
        self.assertEqual((recu, reste.strip()), (b"Premier", b"second"))
        self.assertLess(ecoule, 1.2)

    def test_coupure_apres_affichage(self):
        with Serveur(ok(openai("Un début", terminer=False)), ok(openai("Autre"))) as s:
            r = lancer(s, "discuter")
        self.verifier(r, 3, "Un début")
        self.assertEqual(len(s.requetes), 1)

    def test_coupure_en_plein_transfert(self):
        """Le serveur annonce 9 999 octets et ferme avant."""
        with Serveur((200, {"Content-Length": "9999"}, openai("Un début", terminer=False))) as s:
            self.verifier(lancer(s, "discuter"), 3, "Un début")

    def test_coupure_avant_affichage(self):
        with Serveur(ok(openai(terminer=False)), ok(openai("Oui"))) as s:
            self.verifier(lancer(s, "discuter"), 0, "Oui")
        self.assertEqual(len(s.requetes), 2)

    def test_erreur_dans_le_flux(self):
        panne = [sse({"error": {"message": "surcharge"}})]
        with Serveur(ok(openai("Un", terminer=False) + panne)) as s:
            self.verifier(lancer(s, "discuter"), 3, "Un")

    def test_flux_bloque(self):
        with Serveur(ok([*openai("Un", terminer=False), 8])) as s:
            debut = time.monotonic()
            self.verifier(lancer(s, "discuter", DELAI_S="1"), 3, "Un")
            self.assertLess(time.monotonic() - debut, 5)

    def test_quota_puis_reussite(self):
        with Serveur((429, {"Retry-After": "1"}, [b"{}"]), ok(openai("Oui"))) as s:
            self.verifier(lancer(s, "discuter"), 0, "Oui")
        self.assertGreaterEqual(s.instants[1] - s.instants[0], 1)

    def test_quota_definitif(self):
        with Serveur((429, {"x-should-retry": "false"}, [b"{}"])) as s:
            self.verifier(lancer(s, "discuter"), 1, "")
        self.assertEqual(len(s.requetes), 1)

    def test_nombre_d_essais(self):
        with Serveur((503, {}, [b"{}"])) as s:
            self.verifier(lancer(s, "discuter", ESSAIS="3"), 1, "")
        self.assertEqual(len(s.requetes), 3)

    def test_requete_refusee(self):
        with Serveur((400, {}, [b'{"error": {"message": "cle-secrete-42"}}'])) as s:
            self.verifier(lancer(s, "discuter"), 1, "")
        self.assertEqual(len(s.requetes), 1)

    def test_longueur_atteinte(self):
        with Serveur(ok(openai("Il était", raison="length"))) as s:
            r = lancer(s, "discuter", LLM_MAX_JETONS="5")
        self.verifier(r, 0, "Il était")
        self.assertIn("fin=longueur", r.stderr)
        self.assertEqual(s.requetes[0][2]["max_completion_tokens"], 5)

    def test_refus(self):
        with Serveur(ok(openai("", raison="content_filter"))) as s:
            r = lancer(s, "discuter")
        self.verifier(r, 4, "")
        self.assertIn("fin=refus", r.stderr)

    def test_annulation(self):
        """Ctrl+C : le texte reçu reste affiché, et le serveur voit la connexion se fermer."""
        lent = [etape for i in range(100) for etape in (openai(f"m{i} ", terminer=False)[1], 0.05)]
        with Serveur(ok(lent)) as s:
            p = subprocess.Popen([*COMMANDE, "discuter"], cwd=SOLUTION, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=environnement(s.base))
            p.stdin.write(b"?")
            p.stdin.close()
            recu = p.stdout.read(3)
            p.send_signal(signal.SIGINT)
            code, instant = p.wait(5), time.monotonic()
            erreurs = p.stderr.read()
            p.stdout.close()
            p.stderr.close()
            while s.rupture is None and time.monotonic() - instant < 2:
                time.sleep(0.02)
        self.assertEqual(recu, b"m0 ")
        self.assertIn(code, (130, -signal.SIGINT))
        self.assertNotIn(b"Traceback", erreurs)
        self.assertIsNotNone(s.rupture, "le serveur continue d'écrire pour personne")

    def test_usage_incorrect(self):
        with Serveur(ok(openai("Oui"))) as s:
            for arguments, reglages in (((), {}), (("extraire",), {}), (("discuter",), {"LLM_API": "inconnue"}),
                                        (("discuter",), {"LLM_BASE_URL": ""})):
                self.assertEqual(lancer(s, *arguments, **reglages).returncode, 2, (arguments, reglages))
        self.assertEqual(s.requetes, [])


class Extraire(unittest.TestCase):
    def essai(self, *scenarios, **reglages):
        with Serveur(*scenarios) as s:
            return lancer(s, "extraire", str(SCHEMA), question="PostgreSQL ne répond plus.", **reglages), s

    def test_sortie_valide(self):
        texte = json.dumps(INCIDENT, indent=1)
        r, s = self.essai(ok(openai(texte[:20], texte[20:])))
        self.assertEqual((r.returncode, json.loads(r.stdout)), (0, INCIDENT), r.stderr)
        self.assertEqual(r.stdout.count("\n"), 1)
        corps = s.requetes[0][2]
        self.assertEqual([m["role"] for m in corps["messages"]], ["system", "user"])
        format_ = corps["response_format"]
        self.assertEqual((format_["type"], format_["json_schema"]["strict"]), ("json_schema", True))
        self.assertEqual(format_["json_schema"]["schema"], json.loads(SCHEMA.read_text()))

    def test_valeurs_absentes(self):
        attendu = {"service": "Réseau « cœur »", "gravite": "basse", "hote": None, "port": None}
        r, _ = self.essai(ok(openai(json.dumps(attendu))))
        self.assertEqual((r.returncode, json.loads(r.stdout or "0")), (0, attendu), r.stderr)

    def test_sorties_invalides(self):
        cas = [json.dumps(INCIDENT | c) for c in (
            {"port": 70000}, {"port": 0}, {"port": "5432"}, {"port": True}, {"port": 1.5}, {"gravite": "critique"},
            {"gravite": None}, {"service": " "}, {"service": None}, {"hote": 3}, {"commentaire": "en trop"})]
        cas += [json.dumps({k: v for k, v in INCIDENT.items() if k != "port"}), "[]", "Voici le résultat :",
                json.dumps(INCIDENT)[:-5], json.dumps(INCIDENT) + " Voilà."]
        for texte in cas:
            r, _ = self.essai(ok(openai(texte)))
            self.assertEqual((r.returncode, r.stdout), (4, ""), texte)

    def test_troncature(self):
        """Un JSON tronqué peut rester valide : seule la raison de fin le révèle."""
        r, s = self.essai(ok(openai(json.dumps(INCIDENT), raison="length")))
        self.assertEqual((r.returncode, r.stdout), (4, ""))
        self.assertEqual(len(s.requetes), 1)

    def test_coupure_reprise(self):
        """Rien n'a été montré : recommencer est sans danger."""
        r, s = self.essai(ok(openai('{"service": "Po', terminer=False)), ok(openai(json.dumps(INCIDENT))))
        self.assertEqual((r.returncode, json.loads(r.stdout or "0"), len(s.requetes)), (0, INCIDENT, 2), r.stderr)


class Portabilite(unittest.TestCase):
    def test_discuter(self):
        with Serveur(ok(anthropic("Un ", "été"))) as s:
            r = lancer(s, "discuter", LLM_API="anthropic", LLM_MAX_JETONS="50")
        self.assertEqual((r.returncode, r.stdout.strip("\n")), (0, "Un été"), r.stderr)
        self.assertIn("fin=complet entree=12 sortie=7", r.stderr)
        chemin, entetes, corps = s.requetes[0]
        entetes = {k.lower(): v for k, v in entetes.items()}
        self.assertEqual((chemin, corps["max_tokens"]), ("/v1/messages", 50))
        self.assertEqual((entetes["x-api-key"], entetes["anthropic-version"]), ("cle-secrete-42", "2026-10-21"))
        self.assertNotIn("stream_options", corps)

    def test_extraire(self):
        with Serveur(ok(anthropic(json.dumps(INCIDENT)))) as s:
            r = lancer(s, "extraire", str(SCHEMA), LLM_API="anthropic")
        self.assertEqual((r.returncode, json.loads(r.stdout or "0")), (0, INCIDENT), r.stderr)
        corps = s.requetes[0][2]
        self.assertEqual([m["role"] for m in corps["messages"]], ["user"])
        self.assertTrue(corps["system"])
        self.assertEqual(corps["output_config"]["format"],
                         {"type": "json_schema", "schema": json.loads(SCHEMA.read_text())})

    def test_pannes(self):
        erreur = [sse({"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}})]
        for etapes, code in ((anthropic("Un", terminer=False) + erreur, 3), (anthropic("Un", terminer=False), 3),
                             (anthropic("", raison="refusal"), 4), (anthropic("Un", raison="max_tokens"), 0)):
            with Serveur(ok(etapes)) as s:
                self.assertEqual(lancer(s, "discuter", LLM_API="anthropic").returncode, code)


if __name__ == "__main__":
    unittest.main()
