"""Le SDK officiel d'avant la révision 2026-07-28 (paquet mcp 1.30.0). Il commence toujours par « initialize »."""
import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


async def dialoguer(flux):
    async with ClientSession(flux[0], flux[1]) as session:
        accueil = await session.initialize()
        print("version :", accueil.protocolVersion, "| serveur :", accueil.serverInfo.name)
        print("outils  :", [o.name for o in (await session.list_tools()).tools])
        print("appel   :", (await session.call_tool("etat_service", {"service": "orion"})).content[0].text)


async def principal():
    if url := os.environ.get("MCP_URL"):
        async with streamablehttp_client(url, {"Authorization": f"Bearer {os.environ['MCP_JETON']}"}) as flux:
            await dialoguer(flux)
    else:
        async with stdio_client(StdioServerParameters(command=sys.argv[1], args=sys.argv[2:], env=dict(os.environ))) as flux:
            await dialoguer(flux)


def racine(e):
    while isinstance(e, BaseExceptionGroup):
        e = e.exceptions[0]
    return e


if __name__ == "__main__":
    try:
        asyncio.run(asyncio.wait_for(principal(), 20))
    except Exception as e:
        print("ÉCHEC   :", type(racine(e)).__name__, "|", racine(e))
        sys.exit(1)
