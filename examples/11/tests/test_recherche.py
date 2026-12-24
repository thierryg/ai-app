"""Contrat commun du moteur de recherche. SOLUTION désigne le dossier de l'implémentation."""
import http.server
import json
import math
import os
import pathlib
import re
import shlex
import struct
import subprocess
import tempfile
import threading
import unittest
import uuid

SOLUTION = os.environ["SOLUTION"]
DONNEES = pathlib.Path(__file__).resolve().parent.parent / "donnees"
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
PETIT = [("a", "support", "Chat", "le chat dort", [2, 0, 0]), ("b", "support", "Chien", "le chien court, le chat dort", [3, 3, 0]),
         ("c", "achats", "Clé", "la clé œuvre AX-4410-B", [0, 0.5, 0]), ("d", "achats", "Vide", "rien", [0, 0, 9])]


def lignes(chemin):
    return [json.loads(l) for l in chemin.read_text("utf-8").splitlines()]


class FauxQdrant:
    """Les quatre routes dont l'atelier a besoin, avec une recherche exacte."""

    def __init__(self, panne=False):
        self.panne, self.journal, self.points, self.taille, self.cles = panne, [], {}, None, set()
        moi = self

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def traiter(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                moi.cles.add(self.headers.get("api-key"))
                moi.journal.append((self.command, self.path, corps))
                code, resultat = (500, None) if moi.panne else moi.repondre(self.command, self.path.split("?")[0], corps)
                octets = json.dumps({"result": resultat, "status": "ok" if code == 200 else {"error": "refus"}}).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(octets)))
                self.end_headers()
                self.wfile.write(octets)

            do_PUT = do_POST = traiter

            def log_message(self, *_):
                pass

        self.serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        self.adresse = f"http://127.0.0.1:{self.serveur.server_port}"
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()

    def repondre(self, methode, chemin, corps):
        if (methode, chemin) == ("PUT", "/collections/essai"):
            if self.taille:
                return 409, None
            self.taille = corps["vectors"]["size"]
            return (200, True) if corps["vectors"]["distance"] == "Cosine" else (400, None)
        if (methode, chemin) == ("PUT", "/collections/essai/index"):
            return (200, {}) if corps == {"field_name": "equipe", "field_schema": "keyword"} else (400, None)
        if (methode, chemin) == ("PUT", "/collections/essai/points"):
            for p in corps["points"]:
                if len(p["vector"]) != self.taille or str(uuid.UUID(p["id"])) != p["id"]:
                    return 400, None
                self.points[p["id"]] = p
            return 200, {}
        if (methode, chemin) == ("POST", "/collections/essai/points/query"):
            conditions = [(c["key"], c["match"]["value"]) for c in corps.get("filter", {}).get("must", [])]
            cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / math.hypot(*a) / math.hypot(*b)
            notes = [(cos(corps["query"], p["vector"]), p) for p in self.points.values()
                     if all(p["payload"].get(c) == v for c, v in conditions)]
            notes.sort(key=lambda n: (-n[0], n[1]["payload"]["id"]))
            return 200, {"points": [{"id": p["id"], "score": s, "payload": {c: p["payload"][c] for c in corps["with_payload"]}}
                                    for s, p in notes[:corps["limit"]]]}
        return 404, None


class Base(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.petit = pathlib.Path(dossier.name)
        (self.petit / "corpus.jsonl").write_text("".join(json.dumps(
            {"id": i, "source": "s", "titre": t, "equipe": e, "texte": x}, ensure_ascii=False) + "\n" for i, e, t, x, _ in PETIT), "utf-8")
        (self.petit / "corpus.f32").write_bytes(b"".join(struct.pack("<3f", *v) for *_, v in PETIT))

    def lancer(self, dossier, *requetes, arguments=(), **environnement):
        entree = "".join((r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)) + "\n" for r in requetes)
        retour = subprocess.run([*COMMANDE, str(dossier), *arguments], cwd=SOLUTION, input=entree, text=True, encoding="utf-8",
                                capture_output=True, timeout=120, env=os.environ | environnement)
        self.assertEqual(retour.returncode, 0, retour.stderr)
        return [json.loads(l) for l in retour.stdout.splitlines()]

    def ids(self, reponse):
        self.assertIn("resultats", reponse, reponse)
        return [r["id"] for r in reponse["resultats"]]

    def scores(self, reponse):
        return [r["score"] for r in reponse["resultats"]]

    def proches(self, obtenus, attendus):
        self.assertEqual(len(obtenus), len(attendus))
        for o, a in zip(obtenus, attendus):
            self.assertAlmostEqual(o, a, places=4)


class Exacte(Base):
    def test_cosinus_et_non_produit(self):
        """Le vecteur le plus long ne doit pas gagner : seule la direction compte."""
        [r] = self.lancer(self.petit, {"mode": "exacte", "vecteur": [5, 0, 0], "k": 3})
        self.assertEqual(self.ids(r), ["a", "b", "c"])
        self.proches(self.scores(r), [1, math.sqrt(0.5), 0])

    def test_filtre_avant_classement(self):
        [r] = self.lancer(self.petit, {"mode": "exacte", "vecteur": [1, 0, 0], "k": 1, "filtre": {"equipe": "achats"}})
        self.assertEqual(self.ids(r), ["c"])

    def test_reference_sur_le_vrai_corpus(self):
        corpus = lignes(DONNEES / "corpus.jsonl")
        octets = (DONNEES / "questions.f32").read_bytes()
        d = len(octets) // 4 // 60
        requetes = [{"mode": "exacte", "vecteur": list(struct.unpack_from(f"<{d}f", octets, 4 * d * i)), "k": 5} for i in (0, 25, 59)]
        brut = (DONNEES / "corpus.f32").read_bytes()
        vecteurs = [struct.unpack_from(f"<{d}f", brut, 4 * d * i) for i in range(len(corpus))]
        for requete, reponse in zip(requetes, self.lancer(DONNEES, *requetes)):
            notes = sorted(((math.sumprod(requete["vecteur"], v), f["id"]) for v, f in zip(vecteurs, corpus)), key=lambda n: (-n[0], n[1]))[:5]
            self.assertEqual(self.ids(reponse), [i for _, i in notes])
            self.proches(self.scores(reponse), [s for s, _ in notes])


class Bm25(Base):
    def test_a_la_main(self):
        """Longueurs 4, 7, 7 et 2 : moyenne 5. « chien » n'est que dans b, deux fois avec le titre."""
        [r] = self.lancer(self.petit, {"mode": "bm25", "question": "chien"})
        rarete = math.log(1 + 3.5 / 1.5)
        self.proches(self.scores(r), [rarete * 2 * 2.2 / (2 + 1.2 * (0.25 + 0.75 * 7 / 5))])
        self.assertEqual(self.ids(r), ["b"])

    def test_accents_casse_et_ligature(self):
        rs = self.lancer(self.petit, *({"mode": "bm25", "question": q} for q in ("CLE", "clé", "cle\u0301", "OEuvre", "Œuvre", "ax-4410-b")))
        self.assertEqual([self.ids(r) for r in rs], [["c"]] * 6)

    def test_mot_repete_compte_une_fois(self):
        une, deux = self.lancer(self.petit, {"mode": "bm25", "question": "chat"}, {"mode": "bm25", "question": "chat chat"})
        self.assertEqual(une, deux)

    def test_rien_ne_correspond(self):
        rs = self.lancer(self.petit, {"mode": "bm25", "question": "zèbre"}, {"mode": "bm25", "question": ""})
        self.assertEqual(rs, [{"resultats": []}] * 2)

    def test_toutes_les_references(self):
        questions = [q for q in lignes(DONNEES / "questions.jsonl") if q["genre"] == "reference"]
        reponses = self.lancer(DONNEES, *({"mode": "bm25", "question": q["question"], "k": 1} for q in questions))
        self.assertEqual([self.ids(r) for r in reponses], [q["bons"] for q in questions])


class Hybride(Base):
    def test_fusion_des_rangs(self):
        """« chat » : a puis b par les mots. Vecteur vers c : c, b, puis a et d à égalité."""
        [r] = self.lancer(self.petit, {"mode": "hybride", "question": "chat", "vecteur": [0, 1, 0], "k": 4})
        attendu = {"a": 1 / 61 + 1 / 63, "b": 1 / 62 + 1 / 62, "c": 1 / 61, "d": 1 / 64}
        self.assertEqual(self.ids(r), sorted(attendu, key=attendu.get, reverse=True))
        self.proches(self.scores(r), sorted(attendu.values(), reverse=True))

    def test_filtre_sur_les_deux_listes(self):
        [r] = self.lancer(self.petit, {"mode": "hybride", "question": "chat clé", "vecteur": [1, 0, 0], "filtre": {"equipe": "achats"}})
        self.assertEqual(self.ids(r), ["c", "d"])


class Contrat(Base):
    def test_erreurs_sans_arret(self):
        rs = self.lancer(self.petit, "pas du JSON", "[]", {"mode": "magie"}, {"mode": "bm25", "question": "chat", "k": 0},
                         {"mode": "bm25"}, {"mode": "exacte", "vecteur": [1, 2]}, {"mode": "exacte", "vecteur": [0, 0, 0]},
                         {"mode": "exacte"}, {"mode": "exacte", "vecteur": ["x", 1, 1]}, {"mode": "bm25", "question": "chat"})
        self.assertEqual([r.get("erreur") for r in rs],
                         ["json", "json", "mode", "k", "question", "vecteur", "vecteur", "vecteur", "vecteur", None])

    def test_k_par_defaut(self):
        [r] = self.lancer(DONNEES, {"mode": "bm25", "question": "délai de livraison"})
        self.assertEqual(len(self.ids(r)), 5)


class Qdrant(Base):
    def serveur(self, **options):
        faux = FauxQdrant(**options)
        self.addCleanup(faux.serveur.shutdown)
        return faux, {"QDRANT_URL": faux.adresse, "COLLECTION": "essai", "QDRANT_API_KEY": "cle-de-test"}

    def test_indexer_puis_chercher(self):
        faux, env = self.serveur()
        self.assertEqual(self.lancer(DONNEES, arguments=["indexer"], **env), [{"indexes": 108}])
        chemins = [re.sub(r"\?.*", "", c) for _, c, _ in faux.journal]
        self.assertEqual(chemins, ["/collections/essai", "/collections/essai/index"] + ["/collections/essai/points"] * 2)
        self.assertEqual(len(faux.points), 108)
        self.assertEqual(faux.cles, {"cle-de-test"})
        self.lancer(DONNEES, arguments=["indexer"], **env)
        self.assertEqual(len(faux.points), 108)             # Rejouer remplace, sans ajouter.

    def test_meme_resultat_que_la_recherche_exacte(self):
        _, env = self.serveur()
        self.lancer(self.petit, arguments=["indexer"], **env)
        for filtre in ({}, {"equipe": "achats"}):
            requete = {"vecteur": [1, 2, 0], "k": 3} | ({"filtre": filtre} if filtre else {})
            exacte, distante = self.lancer(self.petit, requete | {"mode": "exacte"}, requete | {"mode": "qdrant"}, **env)
            self.assertEqual(self.ids(exacte), self.ids(distante))
            self.proches(self.scores(exacte), self.scores(distante))

    def test_effort_transmis(self):
        faux, env = self.serveur()
        self.lancer(self.petit, arguments=["indexer"], **env)
        self.lancer(self.petit, {"mode": "qdrant", "vecteur": [1, 0, 0], "ef": 77}, **env)
        self.assertEqual(faux.journal[-1][2]["params"], {"hnsw_ef": 77})

    def test_panne_signalee(self):
        _, env = self.serveur(panne=True)
        requetes = [{"mode": "qdrant", "vecteur": [1, 0, 0]}, {"mode": "bm25", "question": "chat"}]
        panne, suite = self.lancer(self.petit, *requetes, **env)
        self.assertEqual((panne, self.ids(suite)), ({"erreur": "qdrant"}, ["a", "b"]))


if __name__ == "__main__":
    unittest.main()
