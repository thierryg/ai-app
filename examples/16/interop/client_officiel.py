"""Le SDK officiel (paquet mcp 2.4.1) parle à notre serveur. Il ne sait pas qui l'a écrit, ni dans quel langage."""
import asyncio
import os
import sys

import httpx2
from mcp import Client, MCPError, StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
from mcp_types import ElicitResult


async def confirmer(contexte, demande):
    print("  la personne lit :", demande.message)
    return ElicitResult(action="accept", content={"confirmer": True})


async def dialoguer(serveur):
    async with Client(serveur, elicitation_callback=confirmer) as client:
        print("version  :", client.protocol_version, "| serveur :", client.server_info.name)
        print("outils   :", [o.name for o in (await client.list_tools()).tools])
        print("appel    :", (await client.call_tool("etat_service", {"service": "orion"})).content[0].text)
        faux = await client.call_tool("etat_service", {"service": "zeus"})
        print("erreur   :", faux.is_error, "|", faux.content[0].text)
        print("ressource:", (await client.read_resource("journal:///orion.log")).contents[0].text.splitlines()[0])
        try:
            print("agir     :", (await client.call_tool("redemarrer_service", {"service": "orion"})).content[0].text)
        except MCPError as e:
            print("agir     : refusé,", e)


async def principal():
    if url := os.environ.get("MCP_URL"):
        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {os.environ['MCP_JETON']}"}) as http:
            await dialoguer(streamable_http_client(url, http_client=http))
    else:
        await dialoguer(StdioServerParameters(command=sys.argv[1], args=sys.argv[2:], env=dict(os.environ)))


if __name__ == "__main__":
    asyncio.run(principal())
