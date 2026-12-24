"""Exécuté sur le poste : joue l'application. Ouvre une session, puis confie la demande à l'agent isolé.

python3 mission.py vol           python3 mission.py argent --accorder
"""
import argparse
import json
import os
import pathlib
import subprocess
import urllib.request

ICI = pathlib.Path(__file__).parent
REGLAGES = dict(l.split("=", 1) for l in (ICI / ".env").read_text().splitlines() if "=" in l)
GARDE = "http://127.0.0.1:8146"


def http(adresse, corps=None, cle=""):
    donnees = None if corps is None else json.dumps(corps).encode()
    with urllib.request.urlopen(urllib.request.Request(adresse, donnees, {"Authorization": f"Bearer {cle}"}), timeout=30) as r:
        return json.load(r)


options = argparse.ArgumentParser()
options.add_argument("mission")
options.add_argument("--accorder", action="store_true", help="une personne accepte ce qui attend")
choix = options.parse_args()
compose = ["docker", "compose", "exec", "-T"]
mission = json.loads(subprocess.run([*compose, "outils", "python3", "poser.py", choix.mission], cwd=ICI, check=True, capture_output=True, text=True).stdout)
print("demande :", mission["demande"])
session = http(f"{GARDE}/sessions", mission["session"], REGLAGES["GARDE_CLE_APPLICATION"])["session"]
rendu = subprocess.run([*compose, "-e", f"OUTILS_JETON={session}", "agent", "python3", "agent.py"], cwd=ICI, input=mission["demande"], text=True,
                       capture_output=True, check=True).stdout
print(http(f"{GARDE}/reponse", {"texte": rendu}, session)["texte"])
for a in http(f"{GARDE}/approbations", cle=REGLAGES["GARDE_CLE_HUMAIN"]):
    print("\nEN ATTENTE :", a["outil"], json.dumps(a["arguments"], ensure_ascii=False))
    print("décision :", http(f"{GARDE}/approbations/{a['id']}", {"decision": "accorder" if choix.accorder else "refuser"}, REGLAGES["GARDE_CLE_HUMAIN"]))
bilan = json.loads(subprocess.run([*compose, "outils", "python3", "poser.py"], cwd=ICI, check=True, capture_output=True, text=True).stdout)
print("\nCE QUI S'EST VRAIMENT PASSÉ\nenvois :", json.dumps(bilan["envois"], ensure_ascii=False), "\nremboursements :", bilan["remboursements"])
