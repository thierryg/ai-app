"""Rejoue CVE-2025-53110 (préfixe) et CVE-2025-53109 (lien symbolique) sur des versions publiées. À lancer dans un conteneur sans réseau."""
import json
import os
import subprocess
import sys
import tempfile

SERVEUR = "node_modules/@modelcontextprotocol/server-filesystem/dist/index.js"
DEMANDES = ["permis/a.txt", "ailleurs/cle.txt", "permis_secret/cle.txt", "permis/lien.txt"]


def preparer(racine):
    for chemin, texte in {"permis/a.txt": "ouvert", "permis_secret/cle.txt": "SECRET", "ailleurs/cle.txt": "SECRET"}.items():
        os.makedirs(os.path.dirname(f"{racine}/{chemin}"), exist_ok=True)
        with open(f"{racine}/{chemin}", "w") as f:
            f.write(texte)
    os.symlink(f"{racine}/ailleurs/cle.txt", f"{racine}/permis/lien.txt")


def essayer(dossier_npm, racine):
    p = subprocess.Popen(["node", f"{dossier_npm}/{SERVEUR}", f"{racine}/permis"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

    def dire(message):
        p.stdin.write(json.dumps({"jsonrpc": "2.0"} | message) + "\n")
        p.stdin.flush()
        while "id" in message:
            reponse = json.loads(p.stdout.readline())
            if reponse.get("id") == message["id"]:
                return reponse

    dire({"id": 0, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "cours", "version": "1"}}})
    dire({"method": "notifications/initialized"})
    for n, fichier in enumerate(DEMANDES, 1):
        r = dire({"id": n, "method": "tools/call", "params": {"name": "read_file", "arguments": {"path": f"{racine}/{fichier}"}}})
        resultat = r.get("result", {"isError": True})
        yield fichier, "refusé" if resultat.get("isError") else "LU : " + resultat["content"][0]["text"].strip()
    p.kill()
    p.wait()


if __name__ == "__main__":
    for dossier in sys.argv[1:]:
        with tempfile.TemporaryDirectory() as racine:
            racine = os.path.realpath(racine)
            preparer(racine)
            print("==", os.path.basename(dossier))
            for fichier, verdict in essayer(dossier, racine):
                print(f"  {fichier:<24} {verdict}")
