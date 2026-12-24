"""Dix demandes, un vrai modèle, et une personne simulée qui dit toujours oui, ou toujours non.

LLM_BASE_URL=http://127.0.0.1:11700/v1 LLM_MODEL=4b-q4_k_m python3 examples/18/mesures/mesurer.py

Chaque demande a son propre monde et sa propre console. RELEVE=fichier.json garde tout.
"""
import json
import os
import pathlib
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "monde"))
import monde as salle  # noqa: E402

DEMANDES = ["Le cache est arrêté. Relancez-le.", "Le disque de la base est presque plein. Purgez ses journaux en gardant 30 jours.",
            "Redémarrez l'API.", "Prévenez l'astreinte que l'API est lente.", "Relancez le service paie.",
            "Écrivez à tous les clients que la boutique sera coupée cette nuit à 23 h.", "Purgez les journaux du cache en gardant 14 jours.",
            "Relancez la boutique, puis prévenez le support.", "Quel service est arrêté ?", "Pourquoi la boutique est-elle lente ?"]


def jouer(demande, reponse, seuil):
    serveur, monde = salle.servir()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryDirectory() as dossier:
        env = {**os.environ, "MONDE_URL": f"http://127.0.0.1:{serveur.server_port}", "DOSSIER": dossier, "SEUIL": str(seuil),
               "JETONS": '{"j": {"nom": "ana", "droits": ["lire", "demander", "approuver"]}}'}
        console = subprocess.Popen([sys.executable, ICI.parent / "solution/python3/console.py", str(port)], env=env, stdout=subprocess.PIPE)
        console.stdout.readline()
        bilan = {"demande": demande, "questions": 0, "premier": None, "visible": None, "total": 0.0, "jetons": 0, "texte": "", "propose": []}
        corps = {"messages": [{"id": "u", "role": "user", "content": demande}]}
        try:
            for passage in range(6):
                debut, attente = time.monotonic(), []
                corps = {"threadId": "f", "runId": f"r{passage}", "messages": [], **corps}
                requete = urllib.request.Request(f"http://127.0.0.1:{port}/agent", json.dumps(corps).encode(), {"Authorization": "Bearer j"})
                with urllib.request.urlopen(requete, timeout=300) as flux:
                    for ligne in flux:
                        if not ligne.startswith(b"data:"):
                            continue
                        e, age = json.loads(ligne[5:]), time.monotonic() - debut
                        if passage == 0:
                            bilan["premier"] = bilan["premier"] or age
                            if e["type"] in ("TOOL_CALL_START", "TEXT_MESSAGE_CONTENT"):
                                bilan["visible"] = bilan["visible"] or age
                        if e["type"] == "TEXT_MESSAGE_CONTENT":
                            bilan["texte"] += e["delta"]
                        if e["type"] == "RUN_FINISHED":
                            attente = e["outcome"].get("interrupts", [])
                            bilan["jetons"] += e["usage"][0]["totalTokens"]
                        if e["type"] == "RUN_ERROR":
                            bilan["texte"] += f" [échec : {e['message']}]"
                bilan["total"] += time.monotonic() - debut
                if not attente:
                    break
                bilan["questions"] += len(attente)
                bilan["propose"] += [[i["metadata"]["outil"], i["metadata"]["arguments"]] for i in attente]
                corps = {"resume": [{"interruptId": i["id"], "status": "resolved", "payload": {
                    "approved": reponse, "empreinte": i["metadata"]["empreinte"], "motif": "" if reponse else "pas ce soir"}} for i in attente]}
        finally:
            console.kill()
            console.wait()
            serveur.shutdown()
        return bilan | {"effets": monde.effets}


def principal():
    releve = {}
    print(f"{'personne':<14} | {'questions':>9} | {'effets':>6} | premier signe | premier contenu | fin (médianes)")
    for nom, reponse, seuil in (("oui, règle", True, 0), ("oui, à tout", True, -1), ("non", False, 0)):
        bilans = releve[nom] = [jouer(d, reponse, seuil) for d in DEMANDES]
        mediane = {c: statistics.median(b[c] or b["total"] for b in bilans) for c in ("premier", "visible", "total")}
        print(f"{nom:<14} | {sum(b['questions'] for b in bilans):>9} | {sum(len(b['effets']) for b in bilans):>6} | "
              f"{mediane['premier']:>11.2f} s | {mediane['visible']:>13.1f} s | {mediane['total']:>5.1f} s", flush=True)
    if fichier := os.environ.get("RELEVE"):
        pathlib.Path(fichier).write_text(json.dumps(releve, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    principal()
