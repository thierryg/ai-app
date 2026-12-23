"""Contrat commun de l'observatoire. SOLUTION désigne le dossier de l'implémentation."""
import http.server
import json
import os
import pathlib
import shlex
import subprocess
import tempfile
import threading
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)


def fiche(nom, etat="actif", couche="plateforme", licence="libre", depot=None):
    return {"nom": nom, "couche": couche, "etat": etat, "type_licence": licence, "depot": depot}


class Forge:
    """Fausse API de forge. « reponses » associe « compte/projet » à (code, corps)."""

    def __init__(self, reponses):
        self.demandes, self.entetes = [], []
        moi = self

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                depot = self.path.removeprefix("/repos/")
                moi.demandes.append(depot)
                moi.entetes.append(dict(self.headers))
                code, corps = reponses.get(depot, (404, {"message": "Not Found"}))
                donnees = json.dumps(corps).encode()
                self.send_response(code)
                if code == 301:
                    self.send_header("Location", corps["url"])
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(donnees)))
                self.end_headers()
                self.wfile.write(donnees)

            def log_message(self, *_):
                pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)

    def __enter__(self):
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.http.server_port}"
        return self

    def __exit__(self, *_):
        self.http.shutdown()
        self.http.server_close()


def depot(nom, archive=False, envoi="2026-12-20T08:00:00Z"):
    return 200, {"full_name": nom, "archived": archive, "pushed_at": envoi}


class Observatoire(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.addCleanup(self.dossier.cleanup)

    def ecrire(self, nom, contenu):
        chemin = pathlib.Path(self.dossier.name) / nom
        chemin.write_text(contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False))
        return str(chemin)

    def lancer(self, *arguments, **variables):
        env = {**os.environ, "GITHUB_TOKEN": "", "AUJOURD_HUI": "2026-12-23", "SEUIL_JOURS": "180", **variables}
        return subprocess.run([*COMMANDE, *arguments], cwd=SOLUTION, env=env, capture_output=True, text=True, timeout=30)

    def choisir(self, fiches, **besoin):
        besoin = {"couche": "plateforme", "licence_libre": False, "poids": {"x": 1}, "notes": {}, **besoin}
        retour = self.lancer("choisir", self.ecrire("c.json", fiches), self.ecrire("b.json", besoin))
        return retour.returncode, json.loads(retour.stdout)

    def veiller(self, fiches, reponses, **variables):
        with Forge(reponses) as forge:
            retour = self.lancer("veiller", self.ecrire("c.json", fiches), GITHUB_API=forge.base, **variables)
        return retour.returncode, json.loads(retour.stdout), forge

    # --- choisir
    def test_classement_par_note(self):
        code, r = self.choisir([fiche("A"), fiche("B")], poids={"x": 3, "y": 1},
                               notes={"A": {"x": 1, "y": 5}, "B": {"x": 4, "y": 2}})
        self.assertEqual(code, 0)
        self.assertEqual(r["retenus"], [{"nom": "B", "note": 350}, {"nom": "A", "note": 200}])

    def test_arrondi_au_plus_proche(self):
        _, r = self.choisir([fiche("A")], poids={"x": 1, "y": 2}, notes={"A": {"x": 5, "y": 4}})
        self.assertEqual(r["retenus"][0]["note"], 433)
        _, r = self.choisir([fiche("A")], poids={"x": 1, "y": 2}, notes={"A": {"x": 4, "y": 5}})
        self.assertEqual(r["retenus"][0]["note"], 467)

    def test_egalite_departagee_par_le_nom(self):
        _, r = self.choisir([fiche("B"), fiche("A")], notes={"A": {"x": 3}, "B": {"x": 3}})
        self.assertEqual([x["nom"] for x in r["retenus"]], ["A", "B"])

    def test_archive_ecarte_malgre_sa_note(self):
        code, r = self.choisir([fiche("A", "archivé"), fiche("B")], notes={"A": {"x": 5}, "B": {"x": 1}})
        self.assertEqual((code, [x["nom"] for x in r["retenus"]]), (0, ["B"]))
        self.assertEqual(r["ecartes"], [{"nom": "A", "raison": "état : archivé"}])

    def test_licence_exigee(self):
        _, r = self.choisir([fiche("A", licence="à vérifier")], licence_libre=True, notes={"A": {"x": 5}})
        self.assertEqual(r["ecartes"], [{"nom": "A", "raison": "licence : à vérifier"}])

    def test_note_absente_signalee_et_non_inventee(self):
        code, r = self.choisir([fiche("A")], poids={"x": 1, "y": 1}, notes={"A": {"x": 5}})
        self.assertEqual((code, r["retenus"]), (1, []))
        self.assertEqual(r["ecartes"], [{"nom": "A", "raison": "note absente : y"}])

    def test_autre_couche_ignoree(self):
        _, r = self.choisir([fiche("A", couche="agent"), fiche("B")], notes={"A": {"x": 5}, "B": {"x": 1}})
        self.assertEqual(([x["nom"] for x in r["retenus"]], r["ecartes"]), (["B"], []))

    # --- veiller
    def test_rien_de_nouveau(self):
        code, r, _ = self.veiller([fiche("A", depot="https://github.com/a/a"), fiche("Service")], {"a/a": depot("a/a")})
        self.assertEqual((code, r), (0, {"changements": [], "deplaces": [], "non_verifies": [], "verifies": 1}))

    def test_archivage_detecte(self):
        code, r, _ = self.veiller([fiche("A", depot="https://github.com/a/a")], {"a/a": depot("a/a", archive=True)})
        self.assertEqual((code, r["changements"]), (1, [{"nom": "A", "avant": "actif", "apres": "archivé"}]))

    def test_inactivite_a_la_limite(self):
        # 180 jours avant le 23 décembre 2026 : le 26 juin.
        reponses = {"a/a": depot("a/a", envoi="2026-06-26T23:59:59Z"), "b/b": depot("b/b", envoi="2026-06-25T00:00:00Z")}
        code, r, _ = self.veiller([fiche("A", depot="https://github.com/a/a"), fiche("B", depot="https://github.com/b/b")], reponses)
        self.assertEqual((code, r["changements"]), (1, [{"nom": "B", "avant": "actif", "apres": "peu actif"}]))

    def test_introuvable(self):
        code, r, _ = self.veiller([fiche("A", depot="https://github.com/a/a")], {})
        self.assertEqual((code, r["changements"][0]["apres"]), (1, "introuvable"))

    def test_deplacement_suivi(self):
        with Forge({"n/a": depot("n/a")}) as cible:
            code, r, _ = self.veiller([fiche("A", depot="https://github.com/a/a")],
                                      {"a/a": (301, {"url": f"{cible.base}/repos/n/a"})})
        self.assertEqual((code, r["deplaces"], r["changements"]), (0, [{"nom": "A", "vers": "n/a"}], []))

    def test_quota_epuise_ne_condamne_personne(self):
        fiches = [fiche(n, depot=f"https://github.com/{n}/{n}") for n in "abc"]
        code, r, forge = self.veiller(fiches, {"a/a": depot("a/a"), "b/b": (403, {}), "c/c": depot("c/c")})
        self.assertEqual((code, r["changements"], r["non_verifies"], r["verifies"]), (3, [], ["b", "c"], 1))
        self.assertEqual(forge.demandes, ["a/a", "b/b"], "inutile d'insister après un refus")

    def test_panne_de_la_forge(self):
        fiches = [fiche(n, depot=f"https://github.com/{n}/{n}") for n in "ab"]
        code, r, _ = self.veiller(fiches, {"a/a": (500, {}), "b/b": depot("b/b")})
        self.assertEqual((code, r["non_verifies"], r["verifies"]), (3, ["a"], 1))

    def test_un_changement_l_emporte_sur_une_incertitude(self):
        fiches = [fiche(n, depot=f"https://github.com/{n}/{n}") for n in "ab"]
        code, _, _ = self.veiller(fiches, {"a/a": depot("a/a", archive=True), "b/b": (500, {})})
        self.assertEqual(code, 1)

    def test_jeton_transmis_mais_jamais_affiche(self):
        with Forge({"a/a": depot("a/a")}) as forge:
            chemin = self.ecrire("c.json", [fiche("A", depot="https://github.com/a/a")])
            retour = self.lancer("veiller", chemin, GITHUB_API=forge.base, GITHUB_TOKEN="jeton-de-test")
        entetes = {k.lower(): v for k, v in forge.entetes[0].items()}
        self.assertEqual(entetes.get("authorization"), "Bearer jeton-de-test")
        self.assertTrue(entetes.get("user-agent"))
        self.assertNotIn("jeton-de-test", retour.stdout + retour.stderr)

    # --- erreurs d'usage
    def test_mauvais_usage(self):
        self.assertEqual(self.lancer().returncode, 2)
        self.assertEqual(self.lancer("inconnu", "x").returncode, 2)
        self.assertEqual(self.lancer("veiller", "/absent.json").returncode, 2)
        self.assertEqual(self.lancer("veiller", self.ecrire("c.json", "{pas du json")).returncode, 2)


if __name__ == "__main__":
    unittest.main()
