"""Contrat commun du client résilient. SOLUTION désigne le dossier de l'implémentation."""
import http.server
import json
import os
import re
import shlex
import subprocess
import threading
import time
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
VALIDE = json.dumps({"choices": [{"message": {"content": "ok"}}], "usage": {}}).encode()


class Serveur:
    """« reponse(rang) » renvoie (code, durée, en-têtes) pour la rang-ième requête reçue, à partir de 1."""

    def __init__(self, reponse):
        self.arrivees, self.questions, self.simultanees, self.maximum = [], [], 0, 0
        verrou, moi = threading.Lock(), self

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with verrou:
                    moi.arrivees.append(time.monotonic())
                    moi.questions.append(corps["messages"][0]["content"])
                    rang = len(moi.arrivees)
                    moi.simultanees += 1
                    moi.maximum = max(moi.maximum, moi.simultanees)
                code, duree, entetes = reponse(rang)
                time.sleep(duree)
                with verrou:
                    moi.simultanees -= 1
                try:
                    self.send_response(code)
                    for nom, valeur in entetes.items():
                        self.send_header(nom, valeur)
                    self.send_header("Content-Length", str(len(VALIDE)))
                    self.end_headers()
                    self.wfile.write(VALIDE)
                except OSError:
                    pass  # Le client a abandonné : c'est attendu dans le test du délai.

            def log_message(self, *_):
                pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        self.http.daemon_threads = True

    def __enter__(self):
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.http.server_port}/v1"
        return self

    def __exit__(self, *_):
        self.http.shutdown()
        self.http.server_close()

    def ecarts(self):
        return [b - a for a, b in zip(self.arrivees, self.arrivees[1:])]


def executer(nombre, base, **reglages):
    env = {**os.environ, "LLM_BASE_URL": base, "LLM_API_KEY": "", "LLM_REASONING_EFFORT": "", "DELAI_MS": "2000",
           "ESSAIS": "3", "ATTENTE_MS": "20", "SEUIL": "100", "REPOS_MS": "300", "CONCURRENCE": "1",
           "INTERVALLE_MS": "0", **{cle: str(valeur) for cle, valeur in reglages.items()}}
    debut = time.monotonic()
    retour = subprocess.run([*COMMANDE, str(nombre)], cwd=SOLUTION, text=True, capture_output=True, timeout=60, env=env)
    bilan = re.fullmatch(r"reussies=(\d+) echouees=(\d+) refusees=(\d+) tentatives=(\d+)\n", retour.stdout)
    if not bilan:
        raise AssertionError(f"bilan illisible : {retour.stdout!r} {retour.stderr!r}")
    return retour.returncode, tuple(map(int, bilan.groups())), time.monotonic() - debut


def suite(*codes):
    return lambda rang: (codes[min(rang, len(codes)) - 1], 0, {})


class Contrat(unittest.TestCase):
    def test_tout_va_bien(self):
        with Serveur(suite(200)) as s:
            self.assertEqual(executer(3, s.base)[:2], (0, (3, 0, 0, 3)))
        self.assertEqual(sorted(s.questions), ["requête 1", "requête 2", "requête 3"])

    def test_reprise_apres_erreurs_passageres(self):
        for code in (429, 500, 503):
            with self.subTest(code=code), Serveur(suite(code, code, 200)) as s:
                self.assertEqual(executer(1, s.base)[:2], (0, (1, 0, 0, 3)))
            self.assertEqual(set(s.questions), {"requête 1"})

    def test_abandon_apres_le_dernier_essai(self):
        with Serveur(suite(503)) as s:
            self.assertEqual(executer(1, s.base, ESSAIS=4)[:2], (1, (0, 1, 0, 4)))

    def test_pas_de_reprise_sur_une_erreur_du_client(self):
        for code in (400, 401, 404):
            with self.subTest(code=code), Serveur(suite(code)) as s:
                self.assertEqual(executer(1, s.base)[:2], (1, (0, 1, 0, 1)))

    def test_attente_exponentielle(self):
        # Attente n : entre la moitié et la totalité de ATTENTE_MS x 2^(n-1).
        with Serveur(suite(503)) as s:
            executer(1, s.base, ESSAIS=4, ATTENTE_MS=200)
        for ecart, plein in zip(s.ecarts(), (0.2, 0.4, 0.8), strict=True):
            self.assertGreaterEqual(ecart, plein / 2 - 0.005)
            self.assertLess(ecart, plein + 0.25)

    def test_attente_dispersee(self):
        ecarts = []
        for _ in range(4):
            with Serveur(suite(503)) as s:
                executer(1, s.base, ESSAIS=2, ATTENTE_MS=400)
            ecarts += s.ecarts()
        self.assertGreater(max(ecarts) - min(ecarts), 0.005, "les attentes sont identiques")

    def test_retry_after_respecte(self):
        with Serveur(lambda rang: (429, 0, {"Retry-After": "1"}) if rang == 1 else (200, 0, {})) as s:
            self.assertEqual(executer(1, s.base)[:2], (0, (1, 0, 0, 2)))
        self.assertGreaterEqual(s.ecarts()[0], 0.995)

    def test_delai_depasse(self):
        with Serveur(lambda rang: (200, 3 if rang == 1 else 0, {})) as s:
            code, bilan, duree = executer(1, s.base, DELAI_MS=300)
        self.assertEqual((code, bilan), (0, (1, 0, 0, 2)))
        self.assertLess(duree, 2.5)

    def test_serveur_absent(self):
        self.assertEqual(executer(1, "http://127.0.0.1:9/v1")[:2], (1, (0, 1, 0, 3)))

    def test_disjoncteur_s_ouvre(self):
        with Serveur(suite(503)) as s:
            _, bilan, _ = executer(10, s.base, ESSAIS=1, SEUIL=3, REPOS_MS=30000)
        self.assertEqual(bilan, (0, 3, 7, 3))
        self.assertEqual(len(s.arrivees), 3, "le serveur a été sollicité pendant l'ouverture")

    def test_disjoncteur_interrompt_les_reprises(self):
        with Serveur(suite(503)) as s:
            _, bilan, _ = executer(1, s.base, ESSAIS=5, SEUIL=2, REPOS_MS=30000)
        self.assertEqual(bilan, (0, 0, 1, 2))

    def test_disjoncteur_se_referme(self):
        # Ouvert après 2 échecs, il laisse passer un essai après 300 ms, puis tout le reste.
        with Serveur(suite(503, 503, 200)) as s:
            _, bilan, _ = executer(30, s.base, ESSAIS=1, SEUIL=2, REPOS_MS=300, INTERVALLE_MS=100)
        reussies, echouees, refusees, tentatives = bilan
        self.assertEqual((echouees, reussies + refusees, tentatives), (2, 28, 2 + reussies))
        # Le nombre exact de refus dépend de la vitesse de démarrage du programme, pas du contrat.
        self.assertGreaterEqual(refusees, 1)
        self.assertGreaterEqual(reussies, 1)
        self.assertGreaterEqual(s.ecarts()[1], 0.295)

    def test_disjoncteur_se_rouvre(self):
        with Serveur(suite(503)) as s:
            _, bilan, _ = executer(30, s.base, ESSAIS=1, SEUIL=2, REPOS_MS=350, INTERVALLE_MS=100)
        # Deux échecs, puis un seul essai par période de repos. Trois secondes laissent de la marge sur une machine chargée.
        self.assertTrue(3 <= bilan[1] <= 11, bilan)
        for ecart in s.ecarts()[1:]:
            self.assertGreaterEqual(ecart, 0.345)

    def test_une_erreur_du_client_n_ouvre_pas(self):
        with Serveur(suite(400)) as s:
            self.assertEqual(executer(6, s.base, SEUIL=2)[1], (0, 6, 0, 6))

    def test_un_succes_remet_le_compteur_a_zero(self):
        with Serveur(lambda rang: (200 if rang % 2 == 0 else 503, 0, {})) as s:
            self.assertEqual(executer(8, s.base, ESSAIS=1, SEUIL=2)[1], (4, 4, 0, 8))

    def test_concurrence_limitee(self):
        with Serveur(lambda rang: (200, 0.15, {})) as s:
            code, bilan, _ = executer(12, s.base, CONCURRENCE=4)
        self.assertEqual((code, bilan, s.maximum), (0, (12, 0, 0, 12), 4))

    def test_usage(self):
        for arguments in ([], ["abc"], ["0"], ["1", "2"]):
            with self.subTest(arguments=arguments):
                retour = subprocess.run([*COMMANDE, *arguments], cwd=SOLUTION, text=True, capture_output=True, timeout=20)
                self.assertEqual((retour.returncode, retour.stdout), (2, ""), retour.stderr)


if __name__ == "__main__":
    unittest.main()
