"""Le même genre de spécialiste, écrit avec le SDK officiel a2a-sdk 1.4 : le protocole est fourni, il reste le métier.

    python3 agent_officiel.py PORT        journaux dans JOURNAUX, jetons admis dans JETONS
"""
import json
import os
import pathlib
import sys

import uvicorn
from a2a.helpers import get_data_parts, new_data_part, new_task_from_user_message, new_text_message
from a2a.server.agent_execution import AgentExecutor
from a2a.server.request_handlers import DefaultRequestHandlerV2
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from starlette.applications import Starlette
from starlette.authentication import AuthCredentials, AuthenticationBackend, AuthenticationError, SimpleUser
from starlette.middleware import Middleware
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.responses import JSONResponse

INDICES = {"octet libre": "disque", "validité": "certificat", "ne répond pas": "dependance"}


class Lecteur(AgentExecutor):
    """Ce spécialiste-là n'a pas de modèle : il cherche des mots. A2A ne dit rien de l'intérieur d'un agent."""

    async def execute(self, contexte, file):
        tache = contexte.current_task or new_task_from_user_message(contexte.message)
        await file.enqueue_event(tache)
        suivi = TaskUpdater(file, tache.id, tache.context_id)
        await suivi.start_work()
        service = next((d["service"] for d in get_data_parts(contexte.message.parts) if "service" in d), "")
        journaux = {f.stem: f for f in pathlib.Path(os.environ["JOURNAUX"]).glob("*.log")}
        if service not in journaux:
            return await suivi.reject(new_text_message("service inconnu"))
        for ligne in journaux[service].read_text(encoding="utf-8").splitlines():
            for mots, cause in INDICES.items():
                if mots in ligne:
                    await suivi.add_artifact([new_data_part({"service": service, "cause": cause, "heure": ligne[:8], "preuve": ligne}, "application/json")], name="rapport")
                    return await suivi.complete()
        await suivi.add_artifact([new_data_part({"service": service, "cause": "aucune", "heure": None, "preuve": None}, "application/json")], name="rapport")
        await suivi.complete()

    async def cancel(self, contexte, file):
        await TaskUpdater(file, contexte.task_id, contexte.context_id).cancel()


class Jetons(AuthenticationBackend):
    async def authenticate(self, connexion):
        if connexion.scope["method"] == "GET":                   # La carte est publique.
            return None
        qui = json.loads(os.environ["JETONS"]).get(connexion.headers.get("Authorization", "").removeprefix("Bearer "))
        if not qui:                                              # Le SDK range les tâches par utilisateur ; c'est à vous de refuser les inconnus.
            raise AuthenticationError("jeton attendu")
        return AuthCredentials(["agent"]), SimpleUser(qui)


def application(port):
    services = sorted(f.stem for f in pathlib.Path(os.environ["JOURNAUX"]).glob("*.log"))
    carte = AgentCard(name="officiel", description="Lit des journaux, avec le SDK officiel.", version="1.0.0",
                      supported_interfaces=[AgentInterface(url=f"http://127.0.0.1:{port}/a2a", protocol_binding="JSONRPC", protocol_version="1.0")],
                      capabilities=AgentCapabilities(streaming=True), default_input_modes=["application/json"], default_output_modes=["application/json"],
                      skills=[AgentSkill(id="enqueter", name="Enquêter", description="Cherche la cause d'une panne.", tags=[f"service:{s}" for s in services])])
    traitant = DefaultRequestHandlerV2(agent_executor=Lecteur(), task_store=InMemoryTaskStore(), agent_card=carte)
    refuser = lambda _, e: JSONResponse({"erreur": str(e)}, 401, {"WWW-Authenticate": "Bearer"})
    return Starlette(routes=create_agent_card_routes(carte) + create_jsonrpc_routes(traitant, "/a2a"),
                     middleware=[Middleware(AuthenticationMiddleware, backend=Jetons(), on_error=refuser)])


if __name__ == "__main__":
    uvicorn.run(application(int(sys.argv[1])), host=os.environ.get("ADRESSE", "127.0.0.1"), port=int(sys.argv[1]), log_level="warning")
