"""Mini-lab 1, corrigé."""
import base64

P = "io.modelcontextprotocol/"


def message(id_, outil, arguments):
    return {"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": {
        "name": outil, "arguments": arguments, "_meta": {P + "protocolVersion": "2026-07-28", P + "clientCapabilities": {}}}}


def entetes(m):
    nom = m["params"]["name"]
    if not nom.isascii():
        nom = "=?base64?" + base64.b64encode(nom.encode()).decode() + "?="
    return {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": m["params"]["_meta"][P + "protocolVersion"], "Mcp-Method": m["method"], "Mcp-Name": nom}
