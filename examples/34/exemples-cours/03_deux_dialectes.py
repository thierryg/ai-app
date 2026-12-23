"""La même demande d'outil dans les deux formats d'API les plus répandus."""
import json

# Réponse au format « Chat Completions », compris par de nombreux serveurs, dont Ollama et vLLM.
COMPLETIONS = {"choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": [
    {"id": "call_1", "type": "function",
     "function": {"name": "etat_du_depot", "arguments": "{\"nom\": \"Flowise\"}"}}]}}]}

# La même réponse au format « Messages » d'Anthropic.
MESSAGES = {"role": "assistant", "stop_reason": "tool_use", "content": [
    {"type": "tool_use", "id": "toolu_1", "name": "etat_du_depot", "input": {"nom": "Flowise"}}]}


def lire_completions(reponse):
    message = reponse["choices"][0]["message"]
    appels = [(a["id"], a["function"]["name"], json.loads(a["function"]["arguments"]))
              for a in message.get("tool_calls") or []]
    return message["content"] or "", appels


def lire_messages(reponse):
    texte = "".join(b["text"] for b in reponse["content"] if b["type"] == "text")
    appels = [(b["id"], b["name"], b["input"]) for b in reponse["content"] if b["type"] == "tool_use"]
    return texte, appels


if __name__ == "__main__":
    for nom, lire, reponse in (("Chat Completions", lire_completions, COMPLETIONS),
                               ("Messages", lire_messages, MESSAGES)):
        print(f"{nom:<17}-> {lire(reponse)}")
