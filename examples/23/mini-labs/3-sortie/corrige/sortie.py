"""La seule porte vers l'extérieur : un relais qui ne laisse passer que les destinations écrites dans une liste.

SORTIES=modele:11700 python3 sortie.py 3128          l'agent reçoit http_proxy=http://sortie:3128
"""
import datetime
import http.client
import http.server
import os
import select
import socket
import sys
import urllib.parse


def lire_liste(texte):
    """« hote:port,hote:port » devient un ensemble de couples. Sans port, l'entrée est refusée : on veut un choix, pas un oubli."""
    paires = [e.strip().rpartition(":") for e in texte.split(",") if e.strip()]
    if any(not hote or not port.isdecimal() for hote, _, port in paires):
        raise ValueError("chaque sortie s'écrit hote:port")
    return {(hote.lower(), int(port)) for hote, _, port in paires}


def destination(methode, cible):
    """Rend (hôte, port) à partir de la ligne de demande, ou None si elle est mal formée."""
    try:
        u = urllib.parse.urlsplit(f"//{cible}" if methode == "CONNECT" else cible)
        if u.username is not None or not u.hostname or (methode != "CONNECT" and u.scheme != "http"):
            return None
        return u.hostname.lower(), u.port or (443 if methode == "CONNECT" else 80)
    except ValueError:
        return None


def permise(methode, cible, liste):
    """L'égalité exacte, sur l'hôte ET le port. Jamais « contient », jamais « finit par »."""
    return destination(methode, cible) in liste


class Relais(http.server.BaseHTTPRequestHandler):
    def noter(self, decision):
        print(datetime.datetime.now().isoformat(timespec="seconds"), decision, self.command, self.path.split("?")[0][:120], flush=True)

    def refuser(self):
        self.noter("REFUSÉ")
        self.send_error(403, "sortie interdite")

    def do_CONNECT(self):                                       # HTTPS : le contenu est chiffré, on ne voit que l'hôte et le port.
        if not permise("CONNECT", self.path, self.server.liste):
            return self.refuser()
        self.noter("permis")
        with socket.create_connection(destination("CONNECT", self.path), timeout=10) as loin:
            self.send_response(200)
            self.end_headers()
            deux = [self.connection, loin]
            while prets := select.select(deux, [], [], 60)[0]:
                for prise in prets:
                    if not (octets := prise.recv(65536)):
                        return
                    (loin if prise is self.connection else self.connection).sendall(octets)

    def relayer(self):
        if not permise(self.command, self.path, self.server.liste):
            return self.refuser()
        self.noter("permis")
        (hote, port), u = destination(self.command, self.path), urllib.parse.urlsplit(self.path)
        corps = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        entetes = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "connection", "proxy-connection", "proxy-authorization")}
        loin = http.client.HTTPConnection(hote, port, timeout=300)
        loin.request(self.command, urllib.parse.urlunsplit(("", "", u.path or "/", u.query, "")), corps, entetes)
        r = loin.getresponse()                                  # Une redirection est rendue telle quelle : la suivre serait sortir sans contrôle.
        contenu = r.read()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(contenu)))
        self.end_headers()
        self.wfile.write(contenu)

    do_GET = do_POST = relayer

    def log_message(self, *_):
        pass


def servir(port, liste, hote="0.0.0.0"):
    serveur = http.server.ThreadingHTTPServer((hote, port), Relais)
    serveur.daemon_threads, serveur.liste = True, liste
    return serveur


if __name__ == "__main__":
    sorties = lire_liste(os.environ["SORTIES"])
    print("sorties permises :", ", ".join(f"{h}:{p}" for h, p in sorted(sorties)), flush=True)
    servir(int(sys.argv[1]), sorties).serve_forever()
