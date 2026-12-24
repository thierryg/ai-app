"""Un faux modèle qui récite ses réponses, et garde ce que le framework lui a envoyé. Aucun réseau, aucun coût."""
import http.server
import json
import threading


def outil(nom, **arguments):
    appel = {"id": f"appel_{nom}", "type": "function", "function": {"name": nom, "arguments": json.dumps(arguments, ensure_ascii=False)}}
    return {"role": "assistant", "content": None, "tool_calls": [appel]}


def texte(contenu):
    return {"role": "assistant", "content": contenu}


def modele(*reponses):
    """Rend l'adresse du faux modèle et la liste, vivante, des requêtes reçues."""
    recues = []

    class Modele(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            recues.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            message = reponses[min(len(recues), len(reponses)) - 1]
            corps = json.dumps({"id": "r", "object": "chat.completion", "created": 0, "model": "recite",
                                "choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}],
                                "usage": {"prompt_tokens": 90, "completion_tokens": 10, "total_tokens": 100}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *_):
            pass

    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Modele)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{serveur.server_address[1]}/v1", recues
