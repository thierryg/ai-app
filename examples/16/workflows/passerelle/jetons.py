"""Mini serveur d'autorisation, pour le TP seulement : il croit la personne sur parole. En production : Keycloak, Entra ID…

Il montre ce qui compte : un jeton par service, des droits réduits, et l'échange de jeton de la RFC 8693."""
import http.server
import json
import os
import sys
import time
import urllib.parse

sys.path[:0] = [os.environ.get("SOLUTION_PYTHON", os.path.join(os.path.dirname(__file__), "../../solution/python3"))]
import serveur  # noqa: E402

ECHANGE = "urn:ietf:params:oauth:grant-type:token-exchange"


def lire(nom):
    return json.loads(os.environ[nom])


class Refus(Exception):
    pass


def emettre(sub, ressource, droits, duree, **plus):
    charge = {"iss": os.environ["EMETTEUR"], "sub": sub, "aud": ressource, "scope": " ".join(sorted(droits)), "exp": time.time() + duree}
    return {"access_token": serveur.signer(charge | plus, lire("SECRETS")[ressource]), "token_type": "Bearer", "expires_in": duree, "scope": charge["scope"]}


def jeton(d):
    ressource = d.get("resource")
    if ressource not in lire("SECRETS"):
        raise Refus("invalid_target")                         # RFC 8707 : on dit toujours pour quel service.
    demandes = set(d.get("scope", "lire").split())
    if d.get("grant_type") == "demonstration":
        personnes = lire("PERSONNES")
        if d.get("personne") not in personnes:
            raise Refus("invalid_grant")
        return emettre(d["personne"], ressource, demandes & set(personnes[d["personne"]]), 900)
    if d.get("grant_type") != ECHANGE:
        raise Refus("unsupported_grant_type")
    intermediaire = lire("INTERMEDIAIRES").get(d.get("client_id"))
    if not intermediaire or d.get("client_secret") != intermediaire["secret"] or ressource not in intermediaire["vers"]:
        raise Refus("invalid_client")
    origine = serveur.ouvrir(d.get("subject_token", ""), lire("SECRETS")[intermediaire["ressource"]])
    if not origine or origine["aud"] != intermediaire["ressource"]:
        raise Refus("invalid_grant")
    return emettre(origine["sub"], ressource, demandes & set(origine["scope"].split()), 60, act={"sub": d["client_id"]})   # Jamais plus de droits qu'à l'origine.


class Http(http.server.BaseHTTPRequestHandler):
    def rendre(self, statut, corps):
        octets = json.dumps(corps).encode()
        self.send_response(statut)
        for nom, valeur in (("Content-Type", "application/json"), ("Cache-Control", "no-store"), ("Content-Length", str(len(octets)))):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):
        emetteur = os.environ["EMETTEUR"]
        if self.path == "/.well-known/oauth-authorization-server":
            return self.rendre(200, {"issuer": emetteur, "token_endpoint": emetteur + "/token", "grant_types_supported": [ECHANGE], "response_types_supported": []})
        self.rendre(404, {})

    def do_POST(self):
        corps = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1 << 16)).decode()
        d = {k: v[0] for k, v in urllib.parse.parse_qs(corps).items()}
        try:
            r = jeton(d)
            print(json.dumps({"emis": d["grant_type"].rsplit(":", 1)[-1], "pour": d["resource"], "droits": r["scope"]}), file=sys.stderr, flush=True)
            self.rendre(200, r)
        except Refus as e:
            self.rendre(400, {"error": str(e)})

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), int(sys.argv[1])), Http).serve_forever()
