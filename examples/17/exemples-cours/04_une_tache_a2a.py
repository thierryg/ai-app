"""Une tâche A2A de bout en bout, avec les vrais messages. L'agent est celui de l'atelier, le modèle est remplacé par une réponse fixe."""
import http.server
import json
import os
import pathlib
import sys
import tempfile
import threading
import time

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI / "../solution/python3"))
os.environ |= {"CONSIGNES": str(ICI / "../donnees/consignes.json"), "NOM": "lecteur", "JETONS": '{"secret": "alice"}'}
import equipe  # noqa: E402


def modele(*_, **__):
    time.sleep(0.3)
    return {"constat": "plus de place", "ligne": 2, "cause": "disque"}, 100


def dire(methode, **params):
    corps = {"jsonrpc": "2.0", "id": 1, "method": methode, "params": params}
    _, r = equipe.envoyer(url, corps, {"Authorization": "Bearer secret", "A2A-Version": "1.0"})
    return r.get("result") or r["error"]


equipe.modele = modele
with tempfile.TemporaryDirectory() as dossier:
    os.environ["JOURNAUX"] = dossier
    pathlib.Path(dossier, "base.log").write_text("02:00:00 tout va bien\n02:24:16 plus un octet libre\n", encoding="utf-8")
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), equipe.Http)
    url = serveur.url = f"http://127.0.0.1:{serveur.server_port}/a2a"
    serveur.specialiste = equipe.Specialiste()
    threading.Thread(target=serveur.serve_forever, daemon=True).start()

    _, carte = equipe.envoyer(url.replace("/a2a", "/.well-known/agent-card.json"))
    print("1. la carte   :", carte["name"], "—", carte["skills"][0]["name"], carte["skills"][0]["tags"])
    message = {"messageId": "m-1", "role": "ROLE_USER", "parts": [{"text": "Que s'est-il passé ?"}]}
    tache = dire("SendMessage", message=message)["task"]
    print("2. la question:", tache["status"]["state"], "—", tache["status"]["message"]["parts"][0]["text"])
    message = {"messageId": "m-2", "role": "ROLE_USER", "taskId": tache["id"], "parts": [{"data": {"service": "base"}}]}
    print("3. la réponse :", dire("SendMessage", message=message, configuration={"returnImmediately": True})["task"]["status"]["state"])
    while (tache := dire("GetTask", id=tache["id"]))["status"]["state"] != "TASK_STATE_COMPLETED":
        time.sleep(0.05)
    print("4. le résultat:", json.dumps(tache["artifacts"][0]["parts"][0]["data"], ensure_ascii=False))
    print("5. trop tard  :", dire("CancelTask", id=tache["id"])["message"])
    serveur.shutdown()
    serveur.server_close()
