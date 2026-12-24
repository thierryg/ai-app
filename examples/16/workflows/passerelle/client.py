"""Client MCP des deux époques. Il parle la révision 2026-07-28, et se replie sur 2025-11-25 si le serveur est ancien."""
import base64
import itertools
import json
import os
import urllib.error
import urllib.parse
import urllib.request

RECENTE, ANCIENNE = "2026-07-28", "2025-11-25"
P = "io.modelcontextprotocol/"
IDENTITE = {"name": "cursus", "version": "1.0.0"}


def jeton_de(personne, ressource):
    """Pour le TP. Un vrai hôte ouvrirait le navigateur : code d'autorisation et PKCE."""
    corps = urllib.parse.urlencode({"grant_type": "demonstration", "personne": personne, "resource": ressource, "scope": "lire agir"}).encode()
    with urllib.request.urlopen(os.environ["JETONS_URL"] + "/token", corps, timeout=10) as r:
        return json.load(r)["access_token"]


class ErreurMCP(Exception):
    def __init__(self, statut, erreur, defi=""):
        super().__init__(erreur.get("message", f"statut {statut}"))
        self.statut, self.code, self.data, self.defi = statut, erreur.get("code"), erreur.get("data") or {}, defi


def en_tete(valeur):
    """Un en-tête HTTP n'accepte que de l'ASCII simple. Le reste voyage en base64, entre deux marques."""
    simple = valeur == valeur.strip() and all(32 <= ord(c) < 127 for c in valeur) and not (valeur.startswith("=?base64?") and valeur.endswith("?="))
    return valeur if simple else "=?base64?" + base64.b64encode(valeur.encode()).decode() + "?="


class Client:
    def __init__(self, url, jeton, capacites=None, delai=30):
        """« jeton » est une fonction : un jeton expire, il faut pouvoir en redemander un."""
        self.url, self.jeton, self.capacites, self.delai = url, jeton, capacites or {}, delai
        self.version, self.session, self.numeros = RECENTE, None, itertools.count(1)
        self.trace = []

    # ---- Un aller-retour HTTP ----

    def poster(self, message, entetes):
        requete = urllib.request.Request(self.url, json.dumps(message).encode(), entetes | {
            "Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": f"Bearer {self.jeton()}"})
        try:
            with urllib.request.urlopen(requete, timeout=self.delai) as r:
                statut, recus, octets = r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:                   # Un statut 400 peut porter une explication : on lit le corps.
            statut, recus, octets = e.code, e.headers, e.read()
        reponse = self.lire(recus.get("Content-Type", ""), octets)
        self.trace.append({"envoye": message, "statut": statut, "recu": reponse})
        return statut, recus, reponse

    @staticmethod
    def lire(genre, octets):
        """Le serveur choisit : un objet JSON, ou un flux dont le dernier message est la réponse."""
        try:
            if "text/event-stream" not in genre:
                return json.loads(octets) if octets else {}
            blocs = octets.decode().replace("\r\n", "\n").split("\n\n")
            messages = [json.loads("\n".join(x[5:].lstrip() for x in b.split("\n") if x.startswith("data:"))) for b in blocs if "data:" in b]
            return next((m for m in reversed(messages) if "result" in m or "error" in m), {})
        except ValueError:
            return {}

    def recent(self, methode, params):
        meta = {P + "protocolVersion": RECENTE, P + "clientInfo": IDENTITE, P + "clientCapabilities": self.capacites}
        entetes = {"MCP-Protocol-Version": RECENTE, "Mcp-Method": methode}
        if nom := params.get("name") or params.get("uri"):
            entetes["Mcp-Name"] = en_tete(nom)
        return self.poster({"jsonrpc": "2.0", "id": next(self.numeros), "method": methode, "params": params | {"_meta": meta}}, entetes)

    def ancien(self, methode, params):
        if self.session is None:
            statut, entetes, r = self.poster({"jsonrpc": "2.0", "id": next(self.numeros), "method": "initialize", "params": {
                "protocolVersion": ANCIENNE, "capabilities": self.capacites, "clientInfo": IDENTITE}}, {})
            if "result" not in r:
                raise ErreurMCP(statut, r.get("error", {}), entetes.get("WWW-Authenticate", ""))
            self.session = entetes.get("Mcp-Session-Id", "")
            self.poster({"jsonrpc": "2.0", "method": "notifications/initialized"}, self.suite())
        return self.poster({"jsonrpc": "2.0", "id": next(self.numeros), "method": methode, "params": params}, self.suite())

    def suite(self):
        return {"MCP-Protocol-Version": ANCIENNE} | ({"Mcp-Session-Id": self.session} if self.session else {})

    # ---- Ce que voit l'application ----

    def demander(self, methode, **params):
        statut, entetes, r = (self.recent if self.version == RECENTE else self.ancien)(methode, params)
        erreur = r.get("error") or {}
        if self.version == RECENTE and statut in (400, 404, 405) and not -32099 <= (erreur.get("code") or 0) <= -32020 and erreur.get("code") not in (-32601, -32602):
            self.version = ANCIENNE                           # Ce refus n'est pas celui d'un serveur récent. On change d'époque.
            return self.demander(methode, **params)
        if erreur or "result" not in r:
            raise ErreurMCP(statut, erreur, entetes.get("WWW-Authenticate", ""))
        return {"resultType": "complete"} | r["result"]       # Un serveur ancien omet ce champ : il vaut « complete ».

    def outils(self):
        return self.demander("tools/list")["tools"]

    def appeler(self, nom, arguments, repondre=None):
        """« repondre » interroge la personne. La demande est renvoyée entière, avec l'état reçu, sans jamais l'ouvrir."""
        suite = {}
        for _ in range(5):
            r = self.demander("tools/call", name=nom, arguments=arguments, **suite)
            if r["resultType"] != "input_required" or repondre is None:
                return r
            suite = {"inputResponses": {cle: repondre(q["params"]) for cle, q in r.get("inputRequests", {}).items()}}
            if "requestState" in r:
                suite["requestState"] = r["requestState"]
        raise ErreurMCP(200, {"message": "le serveur ne cesse de redemander"})
