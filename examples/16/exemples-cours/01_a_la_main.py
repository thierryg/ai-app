"""Un serveur MCP est un programme qui lit une ligne et en rend une. Aucune bibliothèque n'est nécessaire."""
import json
import subprocess
import sys

from commun import ICI, demande, donnees, environnement

messages = [demande("server/discover", 1), demande("tools/list", 2), demande("tools/call", 3, name="etat_service", arguments={"service": "orion"})]
entree = "".join(json.dumps(m) + "\n" for m in messages)
sortie = subprocess.run([sys.executable, str(ICI / "../solution/python3/serveur.py")], input=entree, env=environnement(donnees()),
                        capture_output=True, text=True, check=True).stdout
for message, ligne in zip(messages, sortie.splitlines()):
    r = json.loads(ligne)["result"]
    utile = r.get("supportedVersions") or [o["name"] for o in r.get("tools", [])] or r["content"][0]["text"]
    print(f"→ {message['method']:<16} {len(json.dumps(message)):>4} octets    ← {len(ligne.encode()):>4} octets  {r['resultType']}  {utile}")
