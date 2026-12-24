"""La barrière, le pont et la vraie API du fil rouge, avec un faux modèle : du premier appel à la décision."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent / "api")]
import pont  # noqa: E402
from assistant import adaptateurs, documents, domaine, web  # noqa: E402

BARRIERE = ICI.parents[1] / "examples/21/solution/python3/barriere.py"
CAS = [json.loads(x) for x in (ICI / "cas.jsonl").read_text("utf-8").splitlines()]


class Modele:
    """Répond juste à tout, sauf aux questions de « ratees »."""

    def __init__(self, ratees=()):
        self.ratees, self.appels = ratees, 0

    def completer(self, question):
        self.appels += 1
        c = next(c for c in CAS if c["question"] == question)
        dits = [v["valeur"] if isinstance(v["valeur"], str) else v["valeur"][0] for v in c["verifications"] if v["type"] == "contient"]
        cites = [v["valeur"] for v in c["verifications"] if v["type"] == "cite"]
        texte = "Voir la source." if c["id"] in self.ratees else " ; ".join(dits)
        return texte + ("\n\nSources :\n" + "\n".join(f"- {t} : « {' '.join(dits)} »" for t in cites) if cites else "")


class Evaluation(unittest.TestCase):
    def jouer(self, modele):
        api = web.creer(domaine.Assistant(modele, adaptateurs.DepotMemoire()))
        relais = pont.servir(f"http://127.0.0.1:{api.server_port}")
        for serveur in (api, relais):
            threading.Thread(target=serveur.serve_forever, daemon=True).start()
            self.addCleanup(serveur.server_close)
            self.addCleanup(serveur.shutdown)
        r = subprocess.run([sys.executable, str(BARRIERE), "jouer", str(ICI / "cas.jsonl")], text=True, capture_output=True,
                           env=os.environ | {"APP_URL": f"http://127.0.0.1:{relais.server_port}/repondre", "REPETITIONS": "2"})
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_du_premier_appel_a_la_decision(self):
        modele = Modele()
        bon = self.jouer(modele)
        self.assertEqual((bon["score"], modele.appels), (1, 2 * len(CAS)), "deux essais : deux vraies réponses, pas une relue")
        critique = next(c["id"] for c in CAS if c.get("critique"))
        moins_bon = self.jouer(Modele([critique]))
        with tempfile.TemporaryDirectory() as dossier:
            chemins = [pathlib.Path(dossier) / n for n in ("a.json", "b.json")]
            for chemin, releve in zip(chemins, (bon, moins_bon)):
                chemin.write_text(json.dumps(releve), "utf-8")
            r = subprocess.run([sys.executable, str(BARRIERE), "decider", *map(str, chemins)], text=True, capture_output=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["critiques"]), (3, [critique]))

    def test_ce_que_l_on_note(self):
        rendu = pont.traduire("Voir la source.\n\nSources :\n- Mots de passe : « au moins 14 caractères »")
        self.assertEqual((rendu["reponse"], rendu["citations"]), ("Voir la source.", ["Mots de passe"]))
        self.assertEqual(pont.traduire(documents.ABSENT)["citations"], [])

    def test_une_cle_par_passage_et_par_essai(self):
        self.assertEqual(len({pont.cle("q", e, p) for e in (1, 2) for p in ("a", "b")}), 4)
        self.assertRegex(pont.cle("q", 1), web.CLE)


if __name__ == "__main__":
    unittest.main()
