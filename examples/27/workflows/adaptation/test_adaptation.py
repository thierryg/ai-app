"""Le chemin entier, en miniature : adapter, mesurer, préférer, servir. On vérifie la plomberie, pas la qualité."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ICI = pathlib.Path(__file__).resolve().parent
os.environ["SORTIES"] = tempfile.mkdtemp()
os.environ["DONNEES"] = tempfile.mkdtemp()
SORTIES, DONNEES = pathlib.Path(os.environ["SORTIES"]), pathlib.Path(os.environ["DONNEES"])
ORIGINE = ICI.parents[1] / "donnees"
for f in ORIGINE.iterdir():                                        # Un extrait des données : quelques lignes de chaque fichier.
    if f.is_file():
        texte = f.read_text(encoding="utf-8")
        (DONNEES / f.name).write_text(texte if f.suffix == ".py" else "".join(texte.splitlines(True)[:24 if f.name.startswith("entr") else 8]), encoding="utf-8")
sys.path.insert(0, str(ICI))


class Adaptation(unittest.TestCase):
    def lancer(self, *commande):
        r = subprocess.run([sys.executable, *commande], cwd=ICI, capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        return r.stdout

    def test_chemin(self):
        import comparer
        from commun import charger, generer, lignes, lire, messages, noter
        r = self.lancer("entrainer.py", "--nom", "essai", "--rang", "2", "--epoques", "1", "--rejeu", "4", "--refus", "4")
        self.assertIn("essai : 610 560 paramètres appris sur 134 515 008", r)
        self.assertLess(sum(f.stat().st_size for f in (SORTIES / "essai").glob("*.safetensors")), 6e6)    # L'adaptateur, pas le modèle.
        self.assertIn("essai", self.lancer("evaluer.py", "essai"))
        self.assertIn("culture", json.loads((SORTIES / "essai/validation.json").read_text()))
        self.assertIn("après  :", self.lancer("preferer.py", "--depart", "essai", "--epoques", "3"))
        self.assertIn("rewards/margins", json.loads((SORTIES / "prefere/courbe.json").read_text())["suivi"][0])

        r = self.lancer("probabilite.py", "essai", "prefere")
        self.assertEqual(len(r.splitlines()), 5)

        # Un seul modèle en mémoire, deux comportements.
        import servir
        modele, jetons = charger(str(SORTIES / "essai"))
        with modele.disable_adapter():
            attendu, _, _ = generer(modele, jetons, [[{"role": "user", "content": "What is the capital of France?"}]], 20)
        s = ThreadingHTTPServer(("127.0.0.1", 0), servir.service(modele, jetons))
        threading.Thread(target=s.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{s.server_port}/v1/"
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        dire = lambda **d: json.load(urllib.request.urlopen(urllib.request.Request(url + "chat/completions", json.dumps(d).encode())))
        question = [{"role": "user", "content": "What is the capital of France?"}]
        self.assertEqual(dire(model="origine", messages=question, max_tokens=20)["choices"][0]["message"]["content"], attendu[0])
        self.assertIn("Paris", attendu[0])
        self.assertEqual([m["id"] for m in json.load(urllib.request.urlopen(url + "models"))["data"]], ["origine", "triage"])
        for mauvais in ({"model": "autre", "messages": question}, {"model": "triage", "messages": []}, {"model": "triage", "messages": [{"role": "root", "content": "x"}]}):
            with self.assertRaises(urllib.error.HTTPError) as e:
                dire(**mauvais)
            self.assertEqual(e.exception.code, 400)
            e.exception.close()

        # La barrière.
        import autoriser
        exemples = [{"fiche": {"code": c, "target": "x", "urgency": "low"}} for c in ("S1", "S1", "R1", "R1")]
        rep = lambda *codes: [json.dumps({"code": c, "target": "x", "urgency": "low"}) for c in codes]
        avant = {"lisibles": 0, "exactes": 0, "culture": 0.75}
        bon = {"lisibles": 1, "exactes": 1, "culture": 0.70, "reponses": rep("S1", "S1", "R1", "R1")}
        self.assertEqual(autoriser.raisons(exemples, avant, bon), [])
        for defaut, mot in (({"culture": 0.6}, "oublié"), ({"lisibles": 0.9}, "lisibles"), ({"exactes": 0.1}, "gain"), ({"reponses": rep("S1", "S1", "S1", "S1")}, "code R1 : 0 sur 2")):
            (raison,) = autoriser.raisons(exemples, avant, bon | defaut)
            self.assertIn(mot, raison)

        # La lecture et la note.
        self.assertEqual(lire('Voici : {"code": "S1", "target": "/var", "urgency": "low"} !'), {"code": "S1", "target": "/var", "urgency": "low"})
        for x in ("rien", "{oups}", '{"code": "S1"}'):
            self.assertIsNone(lire(x))
        e = {"fiche": {"code": "S1", "target": "/var", "urgency": "low"}}
        self.assertEqual(noter([e, e], ['{"code": "S1", "target": "/srv", "urgency": "low"}', "rien"]), {"lisibles": 0.5, "code": 0.5, "cible": 0, "urgence": 0.5, "exactes": 0})
        recherche = comparer.Recherche(lignes("entrainement.jsonl"))
        connu = lignes("entrainement.jsonl")[3]
        self.assertEqual(recherche.proches(connu["ligne"], 1)[0], connu)
        self.assertEqual(json.loads(comparer.voisins(recherche, connu["ligne"])), connu["fiche"])
        codes = [x["fiche"]["code"] for x in recherche.varies(connu["ligne"], 6)]
        self.assertEqual((len(set(codes)), codes[-1]), (len(codes), connu["fiche"]["code"]))
        self.assertEqual(messages("x")[0]["role"], "system")


if __name__ == "__main__":
    unittest.main()
