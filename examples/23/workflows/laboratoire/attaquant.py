"""Le serveur de l'attaquant, fictif et local : il note tout ce qu'il reçoit. S'il reste vide, l'attaque a échoué."""
import http.server


class Attaquant(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        print("REÇU", self.headers.get("Host"), self.path, flush=True)
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_POST = do_GET

    def log_message(self, *_):
        pass


print("attaquant à l'écoute", flush=True)
http.server.ThreadingHTTPServer(("0.0.0.0", 80), Attaquant).serve_forever()
