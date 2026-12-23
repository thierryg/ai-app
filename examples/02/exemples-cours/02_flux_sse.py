"""Un flux SSE vu octet par octet : le serveur envoie, le client affiche exactement ce qu'il reçoit."""
import http.server
import socket
import threading
import time


class Flux(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        for numero, mot in enumerate(("Bon", "jour", " !"), 1):
            self.wfile.write(f"id: {numero}\ndata: {mot}\n\n".encode())  # La ligne vide termine l'événement.
            time.sleep(0.1)
        self.wfile.write(b"event: fin\ndata: {}\n\n")

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Flux)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    with socket.create_connection(serveur.server_address) as prise:
        prise.sendall(b"GET / HTTP/1.0\r\n\r\n")
        debut = time.monotonic()
        while morceau := prise.recv(4096):
            print(f"{(time.monotonic() - debut) * 1000:4.0f} ms  {morceau!r}")
    serveur.shutdown()
