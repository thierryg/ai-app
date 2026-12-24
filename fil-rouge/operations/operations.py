"""Des opérations qui reprennent après une panne. Ce service a la même interface que la salle des machines : la console n'a pas changé.

    python3 operations.py 8000

Une lecture ou un aperçu traverse. Une action devient une exécution Temporal, dont l'identifiant est la clé d'idempotence :
elle a lieu une fois, même si ce service, la console ou la salle tombe au milieu. Un redémarrage est ensuite surveillé.
"""
import asyncio
import concurrent.futures
import http.server
import json
import os
import sys
import threading
import urllib.error
import urllib.request
from datetime import timedelta

from temporalio import activity
from temporalio.client import Client, WorkflowUpdateFailedError
from temporalio.common import WorkflowIDConflictPolicy, WorkflowIDReusePolicy
from temporalio.service import RPCError
from temporalio.worker import Worker

from intervention import Intervention

SALLE = os.environ.get("SALLE_URL", "http://127.0.0.1:8018")
FILE = os.environ.get("FILE", "operations")
PATIENCE = float(os.environ.get("PATIENCE", "20"))         # Au-delà, l'appelant est rendu à lui-même. L'opération, elle, continue.


def salle(methode, chemin, corps=None, cle=None):
    entetes = {"Content-Type": "application/json", **({"Idempotency-Key": cle} if cle else {})}
    donnees = json.dumps(corps).encode() if methode == "POST" else None
    try:
        with urllib.request.urlopen(urllib.request.Request(SALLE + chemin, donnees, entetes, method=methode), timeout=10) as reponse:
            return [reponse.status, json.load(reponse)]
    except urllib.error.HTTPError as erreur:
        if erreur.code >= 500 or erreur.code == 429:
            raise                                          # Passager : Temporal réessaiera, avec la même clé.
        return [erreur.code, json.load(erreur)]            # 409, 422 : une réponse du métier, pas une panne.


@activity.defn
def demander_a_la_salle(chemin: str, corps: dict, cle: str) -> list:
    return salle("POST", chemin, corps, cle)


async def agir(client, cle, ordre):
    execution = await client.start_workflow(Intervention.run, ordre, id=cle, task_queue=FILE,
                                            id_conflict_policy=WorkflowIDConflictPolicy.USE_EXISTING,
                                            id_reuse_policy=WorkflowIDReusePolicy.ALLOW_DUPLICATE_FAILED_ONLY)
    try:
        return await execution.execute_update(Intervention.reponse_de_l_action)
    except (WorkflowUpdateFailedError, RPCError):          # Terminée entre-temps : son résultat est la réponse.
        return await execution.result()


class Facade(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def rendre(self, code, corps):
        donnees = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(donnees)))
        self.end_headers()
        self.wfile.write(donnees)

    def traiter(self, methode, corps=None):
        cle = self.headers.get("Idempotency-Key")
        try:
            if methode == "POST" and self.path == "/actions" and cle:
                tache = asyncio.run_coroutine_threadsafe(self.server.agir(cle, corps), self.server.boucle)
                return self.rendre(*tache.result(PATIENCE))
            return self.rendre(*salle(methode, self.path, corps, cle))
        except Exception as erreur:                        # Aucune réponse vaut mieux qu'une réponse fausse : la console écrira « résultat inconnu ».
            print("sans réponse :", type(erreur).__name__, file=sys.stderr, flush=True)
            self.close_connection = True

    def do_GET(self):
        self.traiter("GET")

    def do_POST(self):
        self.traiter("POST", json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"))


async def principal(port):
    client = await Client.connect(os.environ.get("TEMPORAL_ADDRESS", "127.0.0.1:7233"))
    serveur = http.server.ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), port), Facade)
    serveur.boucle, serveur.agir = asyncio.get_running_loop(), lambda cle, ordre: agir(client, cle, ordre)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    with concurrent.futures.ThreadPoolExecutor(10) as fils:
        # Si ce service meurt, sa file attitrée est abandonnée après une seconde, au lieu de dix : la reprise est plus vive.
        async with Worker(client, task_queue=FILE, workflows=[Intervention], activities=[demander_a_la_salle], activity_executor=fils,
                          sticky_queue_schedule_to_start_timeout=timedelta(seconds=1)):
            print("prêt", serveur.server_port, flush=True)
            await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(principal(int(sys.argv[1]) if len(sys.argv) > 1 else 8000))
