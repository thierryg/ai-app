"""Écrit demandes.jsonl : des demandes justes, et une demande fausse par article du contrat."""
import copy
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from parc import parc  # noqa: E402

disques = {}
for jour, disque, role, capacite, utilise, ecrit in parc(40, 24, 7):
    d = disques.setdefault(disque, {"disque": disque, "role": role, "capacite_gio": capacite, "mesures": []})
    d["mesures"].append({"jour": jour, "utilise_pct": utilise, "ecrit_gio": ecrit})
justes = [{**d, "mesures": d["mesures"][f - 8:f]} for d in disques.values() for f in (12, 25, 40)]


def fausse(changement):
    d = copy.deepcopy(justes[5])
    changement(d)
    return json.dumps(d, ensure_ascii=False)


faux = ["pas du JSON", fausse(lambda d: d.pop("role")), fausse(lambda d: d.update(role="cache")), fausse(lambda d: d["mesures"].pop()),
        fausse(lambda d: d["mesures"].pop(3) and d["mesures"].insert(0, {"jour": 0, "utilise_pct": 5, "ecrit_gio": 1})),
        fausse(lambda d: d["mesures"][2].update(utilise_pct=140)), fausse(lambda d: [m.update(utilise_pct=m["utilise_pct"] / 100) for m in d["mesures"]])]
pathlib.Path(__file__).with_name("demandes.jsonl").write_text("\n".join([json.dumps(d) for d in justes] + faux) + "\n", encoding="utf-8")
