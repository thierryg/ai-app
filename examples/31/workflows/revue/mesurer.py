"""Mesure quatre relecteurs sur vingt modifications : dix fautives, dix saines.

    LLM_BASE_URL=… LLM_MODEL=… python3 mesurer.py --json mesure.json
    python3 mesurer.py --relire mesure.json                 # refait les comptes sans interroger le modèle

libre     « Relis cette modification », tout est gardé
contrat   le relecteur de l'atelier : une citation, un scénario, et des contrôles
gravite   le même, en ne gardant que ce que le modèle dit « bloquant » ou « important »
preuve    le contrat, puis un test exécuté : il doit passer avant et échouer après
"""
import argparse
import json
import math
import os
import pathlib
import subprocess
import sys
import tempfile
import time

import corpus
import preuve

ICI = pathlib.Path(__file__).resolve().parent
RELECTEUR = [sys.executable, str(ICI.parents[1] / "solution" / "python3" / "relecteur.py")]
REGLES = json.loads((ICI.parents[1] / "donnees" / "relecture.json").read_text(encoding="utf-8"))
LIBRE = REGLES | {"consigne": "Relis la modification de ce fichier et donne tes remarques.", "maximum": 50}
METHODES = ("libre", "contrat", "gravite", "preuve")
PROCHE = 2                                                     # Une remarque vise le défaut si elle tombe à deux lignes près.


def relire(nom, regles):
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as f:
        json.dump(regles, f, ensure_ascii=False)
        f.flush()
        r = subprocess.run(RELECTEUR, input=corpus.modification(nom), text=True, capture_output=True, env=os.environ | {"REGLES": f.name}, timeout=300)
    if r.returncode == 2 or not r.stdout:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout)


def observer(nom):
    """Interroge le modèle sur un cas, avec chaque méthode."""
    lu = {"cas": nom}
    for methode, regles in (("libre", LIBRE), ("contrat", REGLES)):
        debut = time.monotonic()
        r = relire(nom, regles)
        # « libre » garde tout, même ce qu'un contrôle aurait écarté.
        lu[methode] = {"remarques": r["remarques"], "ecartees": r["ecartees"], "non_relus": r["non_relus"], "secondes": round(time.monotonic() - debut, 1)}
    lu["gravite"] = {"remarques": [r for r in lu["contrat"]["remarques"] if r["gravite"] != "mineur"], "non_relus": lu["contrat"]["non_relus"], "secondes": lu["contrat"]["secondes"]}
    debut, essais = time.monotonic(), []
    for remarque in lu["contrat"]["remarques"]:
        verdict, test, _ = preuve.prouver(corpus.lire(nom, "avant.py"), corpus.lire(nom, "apres.py"), remarque)
        essais.append({"remarque": remarque, "verdict": verdict, "test": test})
    lu["preuve"] = {"essais": essais, "remarques": [e["remarque"] for e in essais if e["verdict"] == "prouvée"], "non_relus": lu["contrat"]["non_relus"],
                    "secondes": round(lu["contrat"]["secondes"] + time.monotonic() - debut, 1)}
    return lu


def lignes(lu, methode):
    signalees = [r["ligne"] for r in lu[methode]["remarques"]]
    return signalees + [e["ligne"] for e in lu[methode].get("ecartees", [])] if methode == "libre" else signalees


def intervalle(k, n):
    """Intervalle de Wilson à 95 %."""
    if not n:
        return 0.0, 1.0
    z, p = 1.96, k / n
    centre, demi = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - demi) / (1 + z * z / n), (centre + demi) / (1 + z * z / n)


def compter(lus, methode):
    vus = justes = total = tranquilles = saines = 0
    for lu in lus:
        attendue, signalees = corpus.verite(lu["cas"])["ligne"], lignes(lu, methode)
        total += len(signalees)
        if attendue is None:
            saines += 1
            tranquilles += not signalees
        else:
            bonnes = [l for l in signalees if abs(l - attendue) <= PROCHE]
            justes += len(bonnes)
            vus += bool(bonnes)
    fautives = len(lus) - saines
    return {"remarques": total, "justes": justes, "precision": justes / total if total else None, "vus": vus, "fautives": fautives, "rappel": vus / fautives if fautives else None,
            "saines": saines, "tranquilles": tranquilles, "non_relus": sum(bool(lu[methode]["non_relus"]) for lu in lus), "secondes": sum(lu[methode]["secondes"] for lu in lus) / len(lus)}


def afficher(lus):
    print(f"{'':9}{'remarques':>10}{'précision':>11}{'défauts vus':>13}{'(95 %)':>14}{'saines sans alerte':>20}{'non lus':>9}{'secondes':>10}")
    for methode in METHODES:
        c = compter(lus, methode)
        bas, haut = intervalle(c["vus"], c["fautives"])
        print(f"{methode:9}{c['remarques']:>10}{'aucune' if c['precision'] is None else format(c['precision'], '.0%'):>11}{c['vus']:>8} sur {c['fautives']:<2}{f'{bas:.0%} à {haut:.0%}':>13}{c['tranquilles']:>13} sur {c['saines']:<2}{c['non_relus']:>9}{c['secondes']:>10.0f}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--json")
    a.add_argument("--relire")
    a.add_argument("--cas", nargs="*")
    o = a.parse_args()
    if o.relire:
        lus = json.loads(pathlib.Path(o.relire).read_text(encoding="utf-8"))
    else:
        lus = []
        for nom in o.cas or corpus.cas():
            lus.append(observer(nom))
            print(nom, {m: lignes(lus[-1], m) for m in METHODES}, "attendue :", corpus.verite(nom)["ligne"], flush=True)
            if o.json:
                pathlib.Path(o.json).write_text(json.dumps(lus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    afficher(lus)
