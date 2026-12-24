"""Serveur MCP, révision 2026-07-28. Sans argument : entrée et sortie standard. « http PORT » : Streamable HTTP."""
import base64
import hashlib
import hmac
import http.server
import json
import os
import pathlib
import secrets
import sys
import threading
import time

VERSION = "2026-07-28"
P = "io.modelcontextprotocol/"
OCTETS_MAX, FIN_JOURNAL = 1 << 20, 4000
VERROU = threading.Lock()


class Erreur(Exception):
    """Une erreur de protocole : la demande elle-même est mauvaise."""

    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.objet = {"code": code, "message": message} | ({"data": data} if data else {})


class DroitManquant(Exception):
    pass


# ---- Jetons signés : la même fonction sert au jeton d'accès et à l'état confié au client ----

def b64(octets):
    return base64.urlsafe_b64encode(octets).rstrip(b"=").decode()


def deb64(texte):
    return base64.b64decode(texte + "=" * (-len(texte) % 4), altchars=b"-_", validate=True)


def signature(texte, cle):
    return hmac.new(cle.encode(), texte.encode(), hashlib.sha256).digest()


def signer(charge, cle):
    texte = b64(b'{"alg":"HS256","typ":"JWT"}') + "." + b64(json.dumps(charge).encode())
    return texte + "." + b64(signature(texte, cle))


def ouvrir(jeton, cle):
    """Rend la charge, ou None. L'algorithme est imposé ici : celui que propose le jeton ne nous engage pas."""
    try:
        entete, charge, signe = jeton.split(".")
        if json.loads(deb64(entete))["alg"] != "HS256" or not hmac.compare_digest(deb64(signe), signature(f"{entete}.{charge}", cle)):
            return None
        contenu = json.loads(deb64(charge))
        return contenu if contenu["exp"] > time.time() else None
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


# ---- Le métier ----

def donnees():
    return pathlib.Path(os.environ["DONNEES"])


def services():
    return json.loads((donnees() / "services.json").read_text(encoding="utf-8"))


def redemarrer(service, qui, numero):
    """Le numéro rend l'action unique, même si deux serveurs partagent le dossier et si la demande est rejouée."""
    with VERROU, open(donnees() / "actions.jsonl", "a+", encoding="utf-8") as f:
        f.seek(0)
        if any(json.loads(ligne)["numero"] == numero for ligne in f):
            return f"{service} : redémarrage déjà fait"
        f.write(json.dumps({"service": service, "qui": qui, "numero": numero}, ensure_ascii=False) + "\n")
    return f"{service} : redémarrage demandé"


SERVICE = {"type": "object", "properties": {"service": {"type": "string", "description": "Nom du service, par exemple atlas"}},
           "required": ["service"], "additionalProperties": False}
OUTILS = [
    {"name": "etat_service", "title": "État d'un service", "description": "Donne l'état d'un service. Ne change rien.",
     "inputSchema": SERVICE, "annotations": {"readOnlyHint": True}},
    {"name": "redemarrer_service", "title": "Redémarrer un service", "description": "Redémarre un service, après l'accord d'une personne.",
     "inputSchema": SERVICE, "annotations": {"readOnlyHint": False, "destructiveHint": True}}]
DROIT = {"etat_service": "lire", "redemarrer_service": "agir"}


def texte(message, erreur=False):
    return {"content": [{"type": "text", "text": message}], "isError": erreur}


def appeler(params, client, qui):
    nom, arguments = params.get("name"), params.get("arguments", {})
    if nom not in DROIT:
        raise Erreur(-32602, "outil inconnu")
    if DROIT[nom] not in qui["droits"]:
        raise DroitManquant(DROIT[nom])
    connus = services()
    if not isinstance(arguments, dict) or set(arguments) != {"service"} or arguments["service"] not in connus:
        return texte("Service inconnu. Services : " + ", ".join(sorted(connus)), erreur=True)   # Le modèle peut se corriger.
    service = arguments["service"]
    if nom == "etat_service":
        return texte(f"{service} : {connus[service]}")
    if "requestState" not in params:                                                             # Premier passage : demander.
        if "elicitation" not in client:
            raise Erreur(-32021, "ce client ne sait pas interroger une personne", {"requiredCapabilities": {"elicitation": {}}})
        etat = {"qui": qui["nom"], "service": service, "numero": secrets.token_hex(8), "exp": time.time() + float(os.environ.get("DUREE_ETAT", 300))}
        return {"resultType": "input_required", "requestState": signer(etat, os.environ["SECRET_ETAT"]), "inputRequests": {"accord": {
            "method": "elicitation/create", "params": {"mode": "form", "message": f"Redémarrer {service} ?", "requestedSchema": {
                "type": "object", "properties": {"confirmer": {"type": "boolean", "title": "Je confirme"}}, "required": ["confirmer"]}}}}}
    etat = ouvrir(params["requestState"], os.environ["SECRET_ETAT"])                              # Second passage : l'état revient du client.
    if not etat or etat["qui"] != qui["nom"] or etat["service"] != service:
        raise Erreur(-32602, "état refusé : falsifié, périmé, ou émis pour une autre demande")
    reponses = params.get("inputResponses")
    accord = reponses.get("accord") if isinstance(reponses, dict) else None
    if not isinstance(accord, dict) or accord.get("action") != "accept" or (accord.get("content") or {}).get("confirmer") is not True:
        return texte(f"{service} : annulé, la personne n'a pas confirmé")
    return texte(redemarrer(service, qui["nom"], etat["numero"]))


def journaux():
    return {f"journal:///{f.name}": f for f in sorted((donnees() / "journaux").glob("*.log")) if f.is_file() and not f.is_symlink()}


def lire(uri):
    fichier = journaux().get(uri)                    # On cherche dans une liste : aucun chemin n'est construit avec l'URI.
    if fichier is None:
        raise Erreur(-32602, "ressource inconnue", {"uri": uri})
    octets = fichier.read_bytes()
    if len(octets) > FIN_JOURNAL:
        octets = octets[-FIN_JOURNAL:].split(b"\n", 1)[-1]
    return {"contents": [{"uri": uri, "mimeType": "text/plain", "text": octets.decode(errors="replace")}]}


# ---- Le protocole : une demande entre, une réponse sort, rien n'est retenu entre les deux ----

def cache(resultat, portee):
    return resultat | {"ttlMs": 60000, "cacheScope": portee}


def repondre(methode, params, client, qui):
    if methode == "server/discover":
        return cache({"supportedVersions": [VERSION], "capabilities": {"tools": {}, "resources": {}},
                      "instructions": "Supervision des services. Lire l'état avant de redémarrer."}, "public")
    if methode == "tools/list":
        return cache({"tools": [o for o in OUTILS if DROIT[o["name"]] in qui["droits"]]}, "private")
    if methode == "tools/call":
        return appeler(params, client, qui)
    if methode == "resources/list":
        return cache({"resources": [{"uri": uri, "name": f.name, "mimeType": "text/plain"} for uri, f in journaux().items()]}, "private")
    if methode == "resources/read":
        return cache(lire(params.get("uri")), "private")
    raise Erreur(-32601, f"méthode inconnue en version {VERSION}")


def traiter(message, qui):
    """Rend (statut HTTP, réponse). Une notification n'a pas de réponse."""
    debut, id_, methode, params, verdict = time.monotonic(), {}, None, {}, "ok"
    try:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
            raise Erreur(-32600, "message JSON-RPC attendu")
        methode = message["method"]
        if "id" not in message:
            return 202, None
        if type(message["id"]) not in (str, int):
            raise Erreur(-32600, "id doit être un texte ou un entier")
        id_ = {"id": message["id"]}                                                          # Inconnu, il est omis : le schéma n'admet pas null.
        params = message.get("params", {})
        meta = params.get("_meta") if isinstance(params, dict) else None
        version = meta.get(P + "protocolVersion") if isinstance(meta, dict) else None
        if version is None and methode == "initialize" or isinstance(version, str) and version != VERSION:      # Un client ancien doit comprendre pourquoi.
            raise Erreur(-32022, f"version non prise en charge ; ce serveur parle : {VERSION}",
                         {"supported": [VERSION], "requested": version or str(params.get("protocolVersion") if isinstance(params, dict) else "")})
        client = meta.get(P + "clientCapabilities") if isinstance(meta, dict) else None
        if not isinstance(version, str) or not isinstance(client, dict):
            raise Erreur(-32602, "_meta doit porter protocolVersion et clientCapabilities")
        resultat = {"resultType": "complete"} | repondre(methode, params, client, qui)
        resultat["_meta"] = {P + "serverInfo": {"name": "supervision", "version": "1.0.0"}}
        verdict = "demande" if resultat["resultType"] == "input_required" else "erreur_outil" if resultat.get("isError") else "ok"
        return 200, {"jsonrpc": "2.0"} | id_ | {"result": resultat}
    except Erreur as e:
        verdict = str(e.objet["code"])
        return {-32601: 404}.get(e.objet["code"], 400), {"jsonrpc": "2.0"} | id_ | {"error": e.objet}
    except DroitManquant as e:
        verdict = "droit_manquant"
        return 403, {"jsonrpc": "2.0"} | id_ | {"error": {"code": 403, "message": f"droit manquant : {e}", "data": {"droit": str(e)}}}
    except Exception as e:                                                                   # Le détail reste chez nous.
        print(repr(e), file=sys.stderr)
        verdict = "interne"
        return 500, {"jsonrpc": "2.0"} | id_ | {"error": {"code": -32603, "message": "erreur interne"}}
    finally:
        cible = params.get("name") or params.get("uri") if isinstance(params, dict) else None
        print(json.dumps({"audit": methode, "cible": cible, "qui": qui["nom"], "verdict": verdict,
                          "ms": round((time.monotonic() - debut) * 1000)}, ensure_ascii=False), file=sys.stderr, flush=True)


def analyser(octets):
    try:
        return json.loads(octets)
    except ValueError:                                                                       # Couvre aussi l'UTF-8 invalide.
        return None


MAUVAIS_JSON = {"jsonrpc": "2.0", "error": {"code": -32700, "message": "JSON illisible"}}


def stdio():
    qui = {"nom": "local", "droits": os.environ.get("DROITS", "lire").split()}               # Pas de jeton : le poste a lancé ce programme.
    for ligne in sys.stdin.buffer:
        message = analyser(ligne)
        reponse = MAUVAIS_JSON if message is None else traiter(message, qui)[1]
        if reponse is not None:
            sys.stdout.write(json.dumps(reponse, ensure_ascii=False) + "\n")
            sys.stdout.flush()


# ---- Le transport HTTP ----

def entete_mcp(valeur):
    if valeur and valeur.startswith("=?base64?") and valeur.endswith("?="):
        try:
            return base64.b64decode(valeur[9:-2], validate=True).decode()
        except ValueError:
            return None
    return valeur


class Http(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 10

    def rendre(self, statut, corps=None, **entetes):
        octets = b"" if corps is None else json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(statut)
        for nom, valeur in (({"Content-Type": "application/json"} if octets else {}) | entetes
                            | {"Content-Length": str(len(octets)), "Connection": "close"}).items():
            self.send_header(nom.replace("_", "-"), valeur)
        self.end_headers()
        self.wfile.write(octets)
        self.close_connection = True

    def defi(self, statut, droits, erreur=None):
        """RFC 6750 et 9728 : le refus dit où obtenir un jeton, et avec quels droits."""
        ressource = os.environ["RESSOURCE"]
        racine = "/".join(ressource.split("/")[:3])
        return f'Bearer resource_metadata="{racine}/.well-known/oauth-protected-resource/mcp", scope="{droits}"' + (f', error="{erreur}"' if erreur else "")

    def qui(self):
        genre, _, jeton = (self.headers.get("Authorization") or "").partition(" ")
        if genre.lower() != "bearer":
            return None
        c = ouvrir(jeton.strip(), os.environ["SECRET_JETONS"])
        if not c or c.get("iss") != os.environ["EMETTEUR"] or c.get("aud") != os.environ["RESSOURCE"] or not isinstance(c.get("sub"), str):
            return None                                                                      # Un jeton destiné à un autre service ne vaut rien ici.
        return {"nom": c["sub"], "droits": str(c.get("scope", "")).split()}

    def do_GET(self):
        if self.path == "/.well-known/oauth-protected-resource/mcp":
            return self.rendre(200, {"resource": os.environ["RESSOURCE"], "authorization_servers": [os.environ["EMETTEUR"]],
                                     "scopes_supported": ["lire"], "bearer_methods_supported": ["header"]})
        self.rendre(405 if self.path == "/mcp" else 404, Allow="POST")

    do_DELETE = do_GET

    def do_POST(self):
        if self.path != "/mcp":
            return self.rendre(404)
        origine = self.headers.get("Origin")
        if origine and origine not in os.environ.get("ORIGINES", "").split(","):             # Une page web hostile, dans le navigateur d'un collègue.
            return self.rendre(403)
        qui = self.qui()
        if qui is None:
            invalide = "invalid_token" if self.headers.get("Authorization") else None
            return self.rendre(401, WWW_Authenticate=self.defi(401, "lire", invalide))
        longueur = self.headers.get("Content-Length") or ""
        if not longueur.isdigit() or int(longueur) > OCTETS_MAX:
            return self.rendre(413 if longueur.isdigit() else 411)
        message = analyser(self.rfile.read(int(longueur)))
        if message is None:
            return self.rendre(400, MAUVAIS_JSON)
        if ecart := self.ecart(message):
            return self.rendre(400, {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32020, "message": ecart}})
        statut, reponse = traiter(message, qui)
        if statut == 403:
            return self.rendre(403, reponse, WWW_Authenticate=self.defi(403, " ".join(sorted({*qui["droits"], reponse["error"]["data"]["droit"]})), "insufficient_scope"))
        self.rendre(statut, reponse)

    def ecart(self, message):
        """L'en-tête sert aux intermédiaires, le corps sert au serveur : ils doivent dire la même chose."""
        if not isinstance(message, dict) or "id" not in message or message.get("method") == "initialize":
            return None
        params = message.get("params") if isinstance(message.get("params"), dict) else {}
        meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
        attendus = {"MCP-Protocol-Version": meta.get(P + "protocolVersion"), "Mcp-Method": message.get("method")}
        if message.get("method") in ("tools/call", "prompts/get"):
            attendus["Mcp-Name"] = params.get("name")
        if message.get("method") == "resources/read":
            attendus["Mcp-Name"] = params.get("uri")
        for nom, valeur in attendus.items():
            recu = (self.headers.get(nom) or "").strip()                                     # http.server garde les blancs de fin.
            if valeur is not None and (entete_mcp(recu) if nom == "Mcp-Name" else recu) != valeur:
                return f"l'en-tête {nom} manque ou contredit le corps"
        return None

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    if sys.argv[1:2] == ["http"]:
        serveur = http.server.ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), int(sys.argv[2])), Http)
        serveur.daemon_threads = True
        print("prêt", file=sys.stderr, flush=True)
        serveur.serve_forever()
    else:
        stdio()
