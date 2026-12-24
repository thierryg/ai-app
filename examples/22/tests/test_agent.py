"""Contrat commun de l'agent instrumenté. Un faux modèle en flux, le vrai monde simulé, et un collecteur OTLP qui vérifie tout."""
import http.server
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys
import threading
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "13/monde"))
import monde  # noqa: E402

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True, capture_output=True, check=True).stdout)
PARENT = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"            # L'exemple de la norme W3C.
BORNES = [0.01, 0.02, 0.04, 0.08, 0.16, 0.32, 0.64, 1.28, 2.56, 5.12, 10.24, 20.48, 40.96, 81.92]


def appel(nom, identifiant="a1", brut=None, **arguments):
    return {"id": identifiant, "type": "function", "function": {"name": nom, "arguments": brut or json.dumps(arguments, ensure_ascii=False)}}


def fin(issue="resolu", compte_rendu="Service réparé."):
    return [appel("terminer", "fin", issue=issue, compte_rendu=compte_rendu)]


REDEMARRER, LIRE = [appel("redemarrer", service="cache")], [appel("lire_etat", service="cache")]


class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, gestionnaire, **etat):
        self.__dict__.update(etat)
        super().__init__(("127.0.0.1", 0), gestionnaire)
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def handle_error(self, *_):
        pass

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_address[1]}"


class Base(http.server.BaseHTTPRequestHandler):
    def lire(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def rendre(self, code, corps=b"{}", genre="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", genre)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Modele(Base):
    """Récite un scénario, en flux. Une étape est une liste d'appels, un texte, un code d'erreur, ou « coupure »."""

    def do_POST(self):
        s = self.server
        s.requetes.append((self.lire(), dict(self.headers)))
        etape = s.scenario[min(len(s.requetes), len(s.scenario)) - 1]
        if isinstance(etape, int):
            return self.rendre(etape)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        time.sleep(s.attente)
        commun = {"id": f"rep-{len(s.requetes)}", "object": "chat.completion.chunk", "created": 0, "model": "faux-llm-1-2026"}
        deltas = [{"role": "assistant", "content": ""}]
        if isinstance(etape, str):
            deltas += [{"content": bout} for bout in re.findall(r".{1,5}", etape)]
        else:
            for n, a in enumerate(etape):
                texte, f = a["function"]["arguments"], a["function"]
                deltas.append({"tool_calls": [{"index": n, "id": a["id"], "type": "function", "function": {"name": f["name"], "arguments": ""}}]})
                deltas += [{"tool_calls": [{"index": n, "function": {"arguments": bout}}]} for bout in (texte[i:i + 9] for i in range(0, len(texte), 9))]
        for d in deltas:
            self.wfile.write(f"data: {json.dumps(commun | {'choices': [{'index': 0, 'delta': d, 'finish_reason': None}]}, ensure_ascii=False)}\n\n".encode())
        time.sleep(s.attente)
        if etape == "coupure":
            return
        raison = "stop" if isinstance(etape, str) else "tool_calls"
        self.wfile.write(f"data: {json.dumps(commun | {'choices': [{'index': 0, 'delta': {}, 'finish_reason': raison}]})}\n\n".encode())
        if s.usage:
            self.wfile.write(f"data: {json.dumps(commun | {'choices': [], 'usage': s.usage})}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


class Collecteur(Base):
    def do_POST(self):
        s = self.server
        corps = self.lire()
        s.appels += 1
        if s.muet:
            time.sleep(8)
        if s.pannes > 0:
            s.pannes -= 1
            return self.rendre(503)
        s.recus.append((self.path, corps))
        self.rendre(200)


def simple(v):
    """Une « AnyValue » redevient une valeur ordinaire. Échoue si la forme n'est pas celle d'OTLP."""
    ((genre, x),) = v.items()
    if genre == "intValue":
        assert isinstance(x, str), "un entier OTLP voyage en texte"
        return int(x)
    if genre == "arrayValue":
        return [simple(y) for y in x.get("values", [])]
    if genre == "kvlistValue":
        return plat(x.get("values", []))
    assert genre in ("stringValue", "boolValue", "doubleValue"), genre
    return x


def plat(attributs):
    noms = [a["key"] for a in attributs]
    assert len(noms) == len(set(noms)), f"attribut en double : {noms}"
    return {a["key"]: simple(a["value"]) for a in attributs}


class Agent(unittest.TestCase):
    def lancer(self, *scenario, missions=None, attente=0.0, pannes=0, muet=False, collecteur=True, tache="simple", code_monde=None,
               usage="defaut", journal=(), **environnement):
        self.monde = monde.servir(tache=tache)
        self.monde.monde.services["cache"]["journal"] += journal
        self.entetes_monde = []
        original = self.monde.RequestHandlerClass
        entetes = self.entetes_monde

        class Espion(original):
            def do_GET(self):
                entetes.append(self.headers.get("traceparent"))
                super().do_GET()

            def do_POST(self):
                entetes.append(self.headers.get("traceparent"))
                if code_monde:
                    self.rfile.read(int(self.headers["Content-Length"]))
                    return self.rendre({}, code_monde)
                super().do_POST()

        self.monde.RequestHandlerClass = Espion
        threading.Thread(target=self.monde.serve_forever, daemon=True).start()
        if usage == "defaut":
            usage = {"prompt_tokens": 1000, "completion_tokens": 50, "total_tokens": 1050, "prompt_tokens_details": {"cached_tokens": 800}}
        self.modele = Serveur(Modele, scenario=scenario, requetes=[], attente=attente, usage=usage)
        self.collecteur = Serveur(Collecteur, recus=[], pannes=pannes, muet=muet, appels=0)
        for s in (self.monde, self.modele, self.collecteur):
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/tmp"), "LLM_BASE_URL": self.modele.url + "/v1", "LLM_API_KEY": "secret-llm",
               "OUTILS_URL": f"http://127.0.0.1:{self.monde.server_address[1]}", "OTEL_SERVICE_NAME": "essai", "LLM_PROVIDER": "faux",
               "PRIX": "1,0.1,4", **({"OTEL_EXPORTER_OTLP_ENDPOINT": self.collecteur.url} if collecteur else {}), **environnement}
        lignes = [{"tache": "Répare le cache."}] if missions is None else missions
        with subprocess.Popen(COMMANDE, cwd=SOLUTION, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) as p:
            garde = threading.Timer(60, p.kill)
            garde.start()
            p.stdin.write("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in lignes))
            p.stdin.flush()
            premiere = p.stdout.readline()
            self.reponse_a = time.monotonic()             # L'instant où la personne lit sa première réponse.
            suite, self.erreurs = p.communicate()
            garde.cancel()
        self.assertEqual(p.returncode, 0, self.erreurs)
        self.bilans = [json.loads(x) for x in (premiere + suite).splitlines()]
        self.assertEqual(len(self.bilans), len(lignes))
        return self.bilans[0]

    def spans(self):
        sortie = []
        for chemin, corps in self.collecteur.recus:
            if chemin == "/v1/traces":
                for r in corps["resourceSpans"]:
                    self.assertEqual(plat(r["resource"]["attributes"])["service.name"], "essai")
                    sortie += [s | {"a": plat(s["attributes"])} for p in r["scopeSpans"] for s in p["spans"]]
        return sortie

    def metriques(self):
        corps = [c for chemin, c in self.collecteur.recus if chemin == "/v1/metrics"][-1]
        return {m["name"]: m for r in corps["resourceMetrics"] for p in r["scopeMetrics"] for m in p["metrics"]}

    def journaux(self):
        return [j | {"a": plat(j["attributes"])} for chemin, c in self.collecteur.recus if chemin == "/v1/logs"
                for r in c["resourceLogs"] for p in r["scopeLogs"] for j in p["logRecords"]]

    # ---- La trace ----

    def test_01_la_reponse_connait_sa_trace_et_son_cout(self):
        b = self.lancer(REDEMARRER, LIRE, fin())
        self.assertEqual((b["etat"], b["reponse"], b["tours"], b["jetons"]), ("resolu", "Service réparé.", 3, 3150))
        self.assertAlmostEqual(b["cout"], 3 * (200 * 1 + 800 * 0.1 + 50 * 4) / 1e6, 6)
        self.assertRegex(b["trace"], r"^(?!0{32})[0-9a-f]{32}$")
        self.assertEqual({s["traceId"] for s in self.spans()}, {b["trace"]})
        self.assertEqual(self.monde.monde.services["cache"]["etat"], "en marche")

    def test_02_l_arbre_des_spans(self):
        self.lancer(REDEMARRER, LIRE, fin(), attente=0.02)
        spans = sorted(self.spans(), key=lambda s: int(s["startTimeUnixNano"]))
        self.assertEqual([s["name"] for s in spans], ["invoke_agent exploitation", "chat faux-llm-1", "execute_tool redemarrer",
                                                      "chat faux-llm-1", "execute_tool lire_etat", "chat faux-llm-1"])
        self.assertEqual([s["kind"] for s in spans], [1, 3, 1, 3, 1, 3])
        racine = spans[0]
        self.assertFalse(racine.get("parentSpanId"))
        for s in spans:
            self.assertRegex(s["spanId"], r"^[0-9a-f]{16}$")
            self.assertIsInstance(s["startTimeUnixNano"], str)
            self.assertLessEqual(int(s["startTimeUnixNano"]), int(s["endTimeUnixNano"]))
        for s in spans[1:]:
            self.assertEqual(s["parentSpanId"], racine["spanId"])
            self.assertLessEqual(int(racine["startTimeUnixNano"]), int(s["startTimeUnixNano"]))
            self.assertLessEqual(int(s["endTimeUnixNano"]), int(racine["endTimeUnixNano"]) + 1_000_000)
        self.assertEqual(len({s["spanId"] for s in spans}), 6)

    def test_03_attributs_normalises(self):
        self.lancer(REDEMARRER, fin(), missions=[{"tache": "Répare le cache.", "conversation": "c-42"}], attente=0.05)
        racine, chat, outil, _ = sorted(self.spans(), key=lambda s: int(s["startTimeUnixNano"]))
        attendu = {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "faux", "gen_ai.request.model": "faux-llm-1", "gen_ai.request.stream": True,
                   "gen_ai.response.model": "faux-llm-1-2026", "gen_ai.response.id": "rep-1", "gen_ai.response.finish_reasons": ["tool_calls"],
                   "gen_ai.usage.input_tokens": 1000, "gen_ai.usage.output_tokens": 50, "gen_ai.usage.cache_read.input_tokens": 800,
                   "server.address": "127.0.0.1", "server.port": self.modele.server_address[1], "gen_ai.conversation.id": "c-42"}
        self.assertEqual({k: chat["a"].get(k) for k in attendu}, attendu)
        premier = chat["a"]["gen_ai.response.time_to_first_chunk"]
        duree = (int(chat["endTimeUnixNano"]) - int(chat["startTimeUnixNano"])) / 1e9
        self.assertTrue(0.04 < premier < duree - 0.03, f"premier fragment {premier}, durée {duree}")
        attendu = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": "redemarrer", "gen_ai.tool.call.id": "a1", "gen_ai.tool.type": "function",
                   "gen_ai.agent.name": "exploitation", "gen_ai.conversation.id": "c-42"}
        self.assertEqual({k: outil["a"].get(k) for k in attendu}, attendu)
        self.assertEqual((racine["a"]["gen_ai.usage.input_tokens"], racine["a"]["gen_ai.usage.output_tokens"], racine["a"]["cursus.issue"]), (2000, 100, "resolu"))

    def test_04_le_contexte_voyage(self):
        b = self.lancer(REDEMARRER, fin(), missions=[{"tache": "Répare.", "traceparent": PARENT}])
        self.assertEqual(b["trace"], "4bf92f3577b34da6a3ce929d0e0e4736")
        par_id = {s["spanId"]: s["name"] for s in self.spans()}
        racine = next(s for s in self.spans() if s["name"].startswith("invoke_agent"))
        self.assertEqual(racine["parentSpanId"], "00f067aa0ba902b7")
        recu = {k.lower(): v for k, v in self.modele.requetes[0][1].items()}["traceparent"].split("-")
        self.assertEqual((recu[0], recu[1], par_id[recu[2]], recu[3]), ("00", b["trace"], "chat faux-llm-1", "01"))
        self.assertEqual(par_id[self.entetes_monde[-1].split("-")[2]], "execute_tool redemarrer")

    def test_05_un_contexte_invalide_est_ignore(self):
        mauvais = ["00-" + "0" * 32 + "-00f067aa0ba902b7-01", "00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01", "bonjour", PARENT[:-3],
                   "00-4bf92f3577b34da6a3ce929d0e0e4736-" + "0" * 16 + "-01"]
        self.lancer(fin(), missions=[{"tache": "Répare.", "traceparent": m} for m in mauvais])
        self.assertEqual(len({b["trace"] for b in self.bilans} - {PARENT[3:35], "0" * 32}), len(mauvais))
        self.assertTrue(all(not s.get("parentSpanId") for s in self.spans() if s["name"].startswith("invoke_agent")))

    # ---- Les erreurs ----

    def test_06_une_erreur_d_outil_est_marquee(self):
        b = self.lancer([appel("redemarrer", service="inexistant")], [appel("fabriquer_du_cafe", "a2")], [appel("lire_etat", "a3", brut="{pas du json")], LIRE, fin())
        self.assertEqual(b["etat"], "echec")
        outils = {s["name"]: s for s in self.spans() if s["name"].startswith("execute_tool")}
        self.assertEqual({n: (s["a"]["error.type"], s["status"]["code"]) for n, s in outils.items()},
                         {"execute_tool redemarrer": ("outil", 2), "execute_tool inconnu": ("outil", 2), "execute_tool lire_etat": ("arguments", 2)})

    def test_07_une_panne_du_modele_laisse_une_trace(self):
        b = self.lancer(REDEMARRER, 503)
        self.assertEqual((b["etat"], b["reponse"], b["jetons"]), ("erreur", "503", 1050))
        dernier = max((s for s in self.spans() if s["name"].startswith("chat")), key=lambda s: int(s["startTimeUnixNano"]))
        self.assertEqual((dernier["a"]["error.type"], dernier["status"]["code"]), ("503", 2))
        self.assertNotIn("gen_ai.usage.input_tokens", dernier["a"])
        racine = next(s for s in self.spans() if s["name"].startswith("invoke_agent"))
        self.assertEqual((racine["a"]["error.type"], racine["status"]["code"]), ("erreur", 2))
        self.assertEqual((self.journaux()[0]["severityNumber"], self.journaux()[0]["traceId"]), (13, b["trace"]))

    def test_08_un_flux_coupe_est_une_erreur(self):
        b = self.lancer("coupure")
        self.assertEqual((b["etat"], b["reponse"]), ("erreur", "reponse"))
        chat = next(s for s in self.spans() if s["name"].startswith("chat"))
        self.assertEqual(chat["a"]["error.type"], "reponse")
        self.assertIn("gen_ai.response.time_to_first_chunk", chat["a"])

    def test_09_un_outil_injoignable(self):
        b = self.lancer(REDEMARRER, fin(), code_monde=500)
        self.assertEqual((b["etat"], b["reponse"]), ("erreur", "500"))
        self.assertEqual(next(s for s in self.spans() if s["name"].startswith("execute_tool"))["a"]["error.type"], "500")

    # ---- Les métriques ----

    def test_10_compteurs_et_histogrammes(self):
        self.lancer(REDEMARRER, LIRE, fin(), REDEMARRER, LIRE, fin(), missions=[{"tache": "A"}, {"tache": "B"}])
        m = self.metriques()
        for nom, total in (("input_tokens", 6000), ("output_tokens", 300), ("cache_read.input_tokens", 4800)):
            s = m[f"gen_ai.client.inference.usage.{nom}"]["sum"]
            self.assertEqual((s["aggregationTemporality"], s["isMonotonic"], [int(p["asInt"]) for p in s["dataPoints"]]), (2, True, [total]), nom)
            self.assertEqual(m[f"gen_ai.client.inference.usage.{nom}"]["unit"], "{token}")
        self.assertAlmostEqual(m["cursus.cout"]["sum"]["dataPoints"][0]["asDouble"], 6 * 480 / 1e6, 9)
        for nom, combien in (("gen_ai.client.inference.duration", [6]), ("gen_ai.client.inference.time_to_first_chunk", [6]),
                             ("gen_ai.invoke_agent.duration", [2]), ("gen_ai.execute_tool.duration", [2, 2])):
            h = m[nom]["histogram"]
            self.assertEqual((h["aggregationTemporality"], m[nom]["unit"], [int(p["count"]) for p in h["dataPoints"]]), (2, "s", combien), nom)
            for p in h["dataPoints"]:
                self.assertEqual(len(p["bucketCounts"]), 15)
                self.assertEqual(sum(map(int, p["bucketCounts"])), int(p["count"]))
                for lu, attendu in zip(p["explicitBounds"], BORNES, strict=True):
                    self.assertAlmostEqual(lu, attendu, 9)

    def test_11_la_bonne_case(self):
        self.lancer(fin(), attente=0.1)
        p = self.metriques()["gen_ai.client.inference.time_to_first_chunk"]["histogram"]["dataPoints"][0]
        case = [int(c) for c in p["bucketCounts"]].index(1)
        self.assertTrue(0.09 < p["sum"] < 5)
        self.assertLessEqual(p["sum"], BORNES[case])
        self.assertGreater(p["sum"], BORNES[case - 1])

    def test_12_aucune_etiquette_sans_limite(self):
        self.lancer([appel("outil_%d" % n, f"a{n}") for n in range(2)], LIRE, fin(), missions=[{"tache": "A", "conversation": "c-1"}])
        noms = {k for m in self.metriques().values() for p in (m.get("sum") or m["histogram"])["dataPoints"] for k in plat(p["attributes"])}
        self.assertLessEqual(noms, {"gen_ai.operation.name", "gen_ai.provider.name", "gen_ai.request.model", "gen_ai.agent.name", "gen_ai.tool.name", "error.type"})
        outils = {plat(p["attributes"])["gen_ai.tool.name"] for p in self.metriques()["gen_ai.execute_tool.duration"]["histogram"]["dataPoints"]}
        self.assertEqual(outils, {"inconnu", "lire_etat"})

    # ---- Les données sensibles ----

    def test_13_aucun_contenu_par_defaut(self):
        for reglage in ({}, {"OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT": "true"}):
            self.lancer(REDEMARRER, fin(compte_rendu="Prévenir lea@exemple.fr"), missions=[{"tache": "Le cache de Léa est en panne."}], **reglage)
            envoye = json.dumps(self.collecteur.recus, ensure_ascii=False)
            for interdit in ("Léa", "lea@", "Prévenir", "secret-llm", "gen_ai.input.messages", "gen_ai.tool.call.arguments"):
                self.assertNotIn(interdit, envoye)

    def test_14_contenu_masque_sur_demande(self):
        tache = "Répare le cache, puis écris à lea.durand+nuit@mail.exemple.fr ou appelle le 06 12 34 56 78, +33 612345678. Ticket 0612345678901, port 6379."
        b = self.lancer([appel("lire_journal", service="appeler 01.23.45.67.89")], [appel("lire_journal", service="cache")],
                        fin(compte_rendu="Écrit à lea.durand@exemple.fr."), missions=[{"tache": tache}], journal=["refus pour lea.durand@exemple.fr"],
                        OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT="SPAN_ONLY")
        self.assertEqual(b["reponse"], "Écrit à lea.durand@exemple.fr.", "le masque protège la trace, pas la réponse")
        racine = next(s for s in self.spans() if s["name"].startswith("invoke_agent"))["a"]
        masque = "Répare le cache, puis écris à [courriel] ou appelle le [telephone], [telephone]. Ticket 0612345678901, port 6379."
        self.assertEqual(racine["gen_ai.input.messages"], [{"role": "user", "parts": [{"type": "text", "content": masque}]}])
        self.assertEqual(racine["gen_ai.output.messages"], [{"role": "assistant", "parts": [{"type": "text", "content": "Écrit à [courriel]."}], "finish_reason": "stop"}])
        outil = next(s for s in self.spans() if s["name"].startswith("execute_tool"))["a"]
        self.assertEqual(outil["gen_ai.tool.call.arguments"], {"service": "appeler [telephone]"})
        self.assertIn("erreur", outil["gen_ai.tool.call.result"])
        lu = [s for s in self.spans() if s["name"].startswith("execute_tool")][1]["a"]["gen_ai.tool.call.result"]
        self.assertEqual(lu["resultat"][-1], "refus pour [courriel]", "un outil rend aussi des données personnelles")

    # ---- La télémétrie ne gêne jamais ----

    def test_15_collecteur_absent(self):
        for reglages in ({"collecteur": False}, {"OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:9"}):
            b = self.lancer(REDEMARRER, LIRE, fin(), **reglages)
            self.assertEqual((b["etat"], len(b["trace"])), ("resolu", 32))

    def test_16_collecteur_muet(self):
        debut = time.monotonic()
        b = self.lancer(fin(), muet=True)
        self.assertEqual(b["etat"], "resolu")
        self.assertLess(time.monotonic() - debut, 7, "deux secondes au plus par envoi")
        self.assertGreater(time.monotonic() - self.reponse_a, 1.5, "la personne a attendu la télémétrie")

    def test_17_une_panne_du_collecteur_se_rattrape(self):
        self.lancer(fin(), missions=[{"tache": "A"}, {"tache": "B"}], pannes=1)
        self.assertEqual({s["traceId"] for s in self.spans()}, {b["trace"] for b in self.bilans})
        self.assertEqual([j["traceId"] for j in self.journaux()], [b["trace"] for b in self.bilans])
        self.assertEqual(len(self.spans()), 4, "aucun doublon")

    def test_18_memoire_bornee(self):
        self.lancer(fin(), missions=[{"tache": "A"}] * 5, pannes=4, FILE_MAX="4")
        self.assertEqual(len(self.spans()), 4)
        self.assertEqual(json.loads(self.erreurs.strip().splitlines()[-1]), {"spans_perdus": 6})
        self.assertEqual({s["traceId"] for s in self.spans()}, {b["trace"] for b in self.bilans[-2:]})

    # ---- L'échantillonnage ----

    def test_19_le_tirage_epargne_les_echecs_et_les_lenteurs(self):
        self.lancer(fin(), 503, missions=[{"tache": "A"}, {"tache": "B"}], ECHANTILLON="0")
        self.assertEqual({s["traceId"] for s in self.spans()}, {self.bilans[1]["trace"]})
        self.assertEqual([j["a"]["cursus.trace_gardee"] for j in self.journaux()], [False, True])
        self.assertEqual(int(self.metriques()["gen_ai.invoke_agent.duration"]["histogram"]["dataPoints"][0]["count"]), 1)
        self.lancer(fin(), attente=0.15, ECHANTILLON="0", LENT_S="0.2")
        self.assertEqual(len(self.spans()), 2)

    def test_20_le_tirage_suit_la_trace(self):
        """Tous les services gardent les mêmes traces : la décision vient du numéro de trace, pas d'un dé lancé par chacun."""
        numeros = [f"{n:024x}{fin_:08x}" for n, fin_ in ((1, 0), (2, 0x3FFFFFFF), (3, 0x40000000), (4, 0xFFFFFFFF))]
        self.lancer(fin(), missions=[{"tache": "A", "traceparent": f"00-{n}-00f067aa0ba902b7-01"} for n in numeros], ECHANTILLON="0.25")
        self.assertEqual({s["traceId"] for s in self.spans()}, set(numeros[:2]))

    def test_21_deux_agents_ne_se_melangent_pas(self):
        """Même nom, même machine : sans identité propre, le second écraserait les compteurs du premier."""
        identites = []
        for _ in range(2):
            self.lancer(fin(), missions=[{"tache": "A"}, {"tache": "B"}])
            identites.append({plat(r["resource"]["attributes"])["service.instance.id"] for _, c in self.collecteur.recus for r in next(iter(c.values()))})
        self.assertEqual([len(i) for i in identites], [1, 1], "la même identité pendant toute la vie du programme")
        self.assertNotEqual(*identites)

    # ---- La boucle, brièvement ----

    def test_22_texte_puis_budget(self):
        b = self.lancer("Je réfléchis.", REDEMARRER, fin())
        self.assertEqual((b["etat"], b["tours"]), ("resolu", 3))
        envoye = self.modele.requetes[1][0]["messages"]
        self.assertEqual([m["role"] for m in envoye], ["system", "user", "assistant", "user"])
        self.assertEqual(envoye[2]["content"], "Je réfléchis.")
        derniers = self.modele.requetes[2][0]["messages"][-2:]
        self.assertEqual(json.loads(derniers[0]["tool_calls"][0]["function"]["arguments"]), {"service": "cache"})
        self.assertEqual(derniers[1]["tool_call_id"], "a1")
        self.assertEqual(self.modele.requetes[0][0]["stream_options"], {"include_usage": True})
        b = self.lancer(LIRE, TOURS="2")
        self.assertEqual((b["etat"], b["reponse"], b["tours"]), ("budget", "2 tours", 2))

    def test_23_un_fournisseur_sans_decompte(self):
        b = self.lancer(fin(), usage=None)
        self.assertEqual((b["etat"], b["jetons"], b["cout"]), ("resolu", 0, 0))
        self.assertNotIn("gen_ai.usage.input_tokens", next(s for s in self.spans() if s["name"].startswith("chat"))["a"], "inconnu n'est pas zéro")


if __name__ == "__main__":
    unittest.main()
