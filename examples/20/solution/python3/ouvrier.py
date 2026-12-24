"""L'ouvrier : il demande du travail au serveur, l'exécute, et rend compte.

    python3 ouvrier.py                       travaille sur la file « voyages »
    python3 ouvrier.py rejouer histoire.json vérifie que le code actuel sait relire cette histoire
"""
import asyncio
import concurrent.futures
import json
import os
import pathlib
import sys

from temporalio.client import Client, WorkflowHistory
from temporalio.worker import Replayer, Worker

import activites
from voyage import Voyage


async def travailler():
    client = await Client.connect(os.environ.get("TEMPORAL_ADDRESS", "127.0.0.1:7233"))
    with concurrent.futures.ThreadPoolExecutor(10) as fils:
        ouvrier = Worker(client, task_queue="voyages", workflows=[Voyage], activity_executor=fils,
                         activities=[activites.demander_modele, activites.chercher, activites.faire, activites.annuler])
        print("prêt", flush=True)
        await ouvrier.run()


async def rejouer(fichier):
    histoire = WorkflowHistory.from_json("rejeu", json.loads(pathlib.Path(fichier).read_text("utf-8")))
    await Replayer(workflows=[Voyage]).replay_workflow(histoire)
    print("histoire relue sans écart")


if __name__ == "__main__":
    asyncio.run(rejouer(sys.argv[2]) if sys.argv[1:2] == ["rejouer"] else travailler())
