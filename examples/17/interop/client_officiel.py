"""Le client du SDK officiel interroge n'importe quel agent : python3 client_officiel.py http://127.0.0.1:8120 base"""
import asyncio
import json
import os
import sys

import httpx
from a2a.client import ClientConfig, create_client
from a2a.helpers import get_data_parts, new_data_part, new_message
from a2a.types import CancelTaskRequest, GetTaskRequest, ListTasksRequest, Role, SendMessageRequest, TaskState


async def interroger(adresse, service):
    """Rend ce que le client officiel a compris de l'agent."""
    async with httpx.AsyncClient(headers={"Authorization": "Bearer " + os.environ["JETON"]}, timeout=60) as http:
        client = await create_client(adresse, ClientConfig(httpx_client=http, streaming=False))
        message = new_message([new_data_part({"service": service}, "application/json")], role=Role.ROLE_USER)
        async for reponse in client.send_message(SendMessageRequest(message=message)):
            tache = reponse.task
        relue = await client.get_task(GetTaskRequest(id=tache.id))
        try:
            await client.cancel_task(CancelTaskRequest(id=tache.id))
            refus = None
        except Exception as e:
            refus = type(e).__name__
        return {"etat": TaskState.Name(relue.status.state), "rapport": get_data_parts(relue.artifacts[0].parts)[0] if relue.artifacts else None,
                "taches": (await client.list_tasks(ListTasksRequest())).total_size, "annuler_trop_tard": refus}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(interroger(sys.argv[1], sys.argv[2])), ensure_ascii=False))
