#!/usr/bin/env python3
"""Faux serveur LLM déterministe, compatible avec l'API « Chat Completions ».

Il sert aux tests des exemples dans les sept langages : ni GPU, ni clé, ni réseau.
La même requête produit toujours la même réponse. Bibliothèque standard uniquement.

    python3 faux_llm.py --port 8099 [--scenario scenario.json] [--latence 300]

Points d'entrée
    GET  /sante                  état du serveur
    GET  /v1/models              liste des modèles
    POST /v1/chat/completions    réponse complète ou en flux (SSE), outils, schéma JSON
    POST /v1/embeddings          vecteurs déterministes et normalisés
    GET  /_journal               requêtes reçues, pour les assertions des tests
    POST /_reinitialiser         vide le journal et les compteurs de pannes

Choix de la réponse, dans l'ordre
    1. la première règle du scénario dont « contient » figure dans le dernier message ;
    2. un appel d'outil, si le message utilisateur cite le nom d'un outil fourni ;
    3. un objet conforme au schéma, si « response_format » en demande un ;
    4. un écho : « Écho : <dernier message> ».

Pannes, demandées par l'en-tête « X-Panne »
    429, 500, 503      code HTTP renvoyé
    429x2              deux échecs, puis succès (compteur par en-tête X-Session)
    lent:1500          attente en millisecondes avant la réponse
    coupure            flux SSE interrompu après deux fragments
    json_invalide      corps JSON tronqué
"""
import argparse
import hashlib
import json
import math
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODELE = "faux-llm-1"
DIMENSION = 64
TAILLE_MAX = 4 * 1024 * 1024


def jetons(texte):
    """Découpage simplifié : mots et signes. Suffisant pour des compteurs stables."""
    return re.findall(r"\w+|[^\w\s]", texte)


def texte_de(message):
    contenu = message.get("content") or ""
    if isinstance(contenu, list):
        return " ".join(bloc.get("text", "") for bloc in contenu if isinstance(bloc, dict))
    return contenu


def valeur_schema(schema, racine=None):
    """Construit la plus petite valeur valide pour un schéma JSON courant."""
    racine = racine or schema
    if "$ref" in schema:
        cible = racine
        for cle in schema["$ref"].removeprefix("#/").split("/"):
            cible = cible[cle]
        return valeur_schema(cible, racine)
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    for cle in ("anyOf", "oneOf"):
        if cle in schema:
            return valeur_schema(schema[cle][0], racine)
    genre = schema.get("type", "object")
    if isinstance(genre, list):
        genre = genre[0]
    if genre == "object":
        return {nom: valeur_schema(sous, racine) for nom, sous in schema.get("properties", {}).items()}
    if genre == "array":
        return [valeur_schema(schema.get("items", {"type": "string"}), racine)
                for _ in range(schema.get("minItems", 1))]
    if genre in ("integer", "number"):
        return schema.get("minimum", 1)
    if genre == "boolean":
        return True
    return None if genre == "null" else "exemple".ljust(schema.get("minLength", 0), "x")


def vecteur(texte):
    """Sac de mots haché : deux textes qui partagent des mots ont des vecteurs proches."""
    valeurs = [0.0] * DIMENSION
    for mot in jetons(texte.lower()):
        empreinte = hashlib.sha256(mot.encode()).digest()
        valeurs[empreinte[0] % DIMENSION] += 1.0 if empreinte[1] % 2 else -1.0
    norme = math.sqrt(sum(v * v for v in valeurs))
    if norme == 0:
        valeurs[0] = norme = 1.0
    return [round(v / norme, 6) for v in valeurs]


def repondre(requete, regles):
    """Renvoie (texte, appels d'outils) pour une requête de discussion."""
    messages = requete["messages"]
    dernier = messages[-1]
    texte = texte_de(dernier)
    for regle in regles:
        if regle["contient"].lower() in texte.lower() and regle.get("role", dernier["role"]) == dernier["role"]:
            return regle.get("texte", ""), regle.get("outils", [])
    if dernier["role"] == "tool":
        return f"Résultat de l'outil : {texte}", []
    if requete.get("tool_choice") != "none":
        for outil in requete.get("tools") or []:
            fonction = outil["function"]
            if fonction["name"].lower() in texte.lower():
                return "", [{"nom": fonction["name"],
                             "arguments": valeur_schema(fonction.get("parameters") or {"type": "object"})}]
    format_ = requete.get("response_format") or {}
    if format_.get("type") == "json_schema":
        return json.dumps(valeur_schema(format_["json_schema"]["schema"]), ensure_ascii=False), []
    if format_.get("type") == "json_object":
        return json.dumps({"echo": texte}, ensure_ascii=False), []
    return f"Écho : {texte}", []


class Serveur(ThreadingHTTPServer):
    latence = 0
    request_queue_size = 128  # 5 par défaut : trop peu pour des tests en parallèle.
    daemon_threads = True

    def __init__(self, adresse, regles=()):
        super().__init__(adresse, Gestionnaire)
        self.regles = list(regles)
        self.journal = []
        self.pannes = {}
        self.verrou = threading.Lock()


class Gestionnaire(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        """Silence : le journal utile est exposé par /_journal."""

    def envoyer(self, code, objet, entetes=()):
        corps = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        for nom, valeur in entetes:
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(corps)

    def erreur(self, code, message, genre="invalid_request_error", entetes=()):
        self.envoyer(code, {"error": {"message": message, "type": genre, "code": code}}, entetes)

    def do_GET(self):
        if self.path == "/sante":
            self.envoyer(200, {"etat": "ok"})
        elif self.path == "/v1/models":
            self.envoyer(200, {"object": "list", "data": [
                {"id": MODELE, "object": "model", "created": 0, "owned_by": "cursus"}]})
        elif self.path == "/_journal":
            with self.server.verrou:
                self.envoyer(200, self.server.journal)
        else:
            self.erreur(404, f"chemin inconnu : {self.path}")

    def do_POST(self):
        try:
            taille = int(self.headers.get("Content-Length", 0))
        except ValueError:
            taille = -1
        if not 0 <= taille <= TAILLE_MAX:
            self.close_connection = True
            return self.erreur(413, "corps absent, invalide ou trop volumineux")
        corps = self.rfile.read(taille)
        if self.path == "/_reinitialiser":
            with self.server.verrou:
                self.server.journal.clear()
                self.server.pannes.clear()
            return self.envoyer(200, {"etat": "ok"})
        try:
            requete = json.loads(corps)
            if not isinstance(requete, dict):
                raise ValueError("un objet est attendu")
        except ValueError as erreur:
            return self.erreur(400, f"JSON invalide : {erreur}")
        with self.server.verrou:
            self.server.journal.append({"chemin": self.path, "corps": requete})
        if self.path not in ("/v1/chat/completions", "/v1/embeddings"):
            return self.erreur(404, f"chemin inconnu : {self.path}")
        panne = self.headers.get("X-Panne", "")
        if self.panne_http(panne):
            return None
        time.sleep(self.server.latence)
        try:
            if self.path == "/v1/embeddings":
                return self.embeddings(requete)
            return self.discussion(requete, panne)
        except (KeyError, TypeError, IndexError, AttributeError) as erreur:
            return self.erreur(400, f"requête mal formée : {type(erreur).__name__} {erreur}")

    def panne_http(self, panne):
        """Applique une panne HTTP ou un délai. Renvoie True si la réponse est déjà partie."""
        if panne.startswith("lent:"):
            time.sleep(min(int(panne[5:]), 30000) / 1000)
            return False
        motif = re.fullmatch(r"(429|500|503)(?:x(\d+))?", panne)
        if not motif:
            return False
        if motif[2]:
            cle = (self.headers.get("X-Session", ""), panne)
            with self.server.verrou:
                self.server.pannes[cle] = self.server.pannes.get(cle, 0) + 1
                if self.server.pannes[cle] > int(motif[2]):
                    return False
        code = int(motif[1])
        entetes = [("Retry-After", "1")] if code in (429, 503) else []
        self.erreur(code, "panne simulée", "rate_limit_error" if code == 429 else "server_error", entetes)
        return True

    def embeddings(self, requete):
        entrees = requete["input"]
        entrees = [entrees] if isinstance(entrees, str) else entrees
        total = sum(len(jetons(texte)) for texte in entrees)
        self.envoyer(200, {
            "object": "list", "model": MODELE,
            "data": [{"object": "embedding", "index": i, "embedding": vecteur(texte)}
                     for i, texte in enumerate(entrees)],
            "usage": {"prompt_tokens": total, "total_tokens": total}})

    def discussion(self, requete, panne):
        if not requete["messages"]:
            return self.erreur(400, "« messages » est vide")
        texte, outils = repondre(requete, self.server.regles)
        empreinte = hashlib.sha256(json.dumps(requete, sort_keys=True).encode()).hexdigest()
        identifiant = "chatcmpl-" + empreinte[:12]
        appels = [{"id": f"call_{empreinte[:8]}_{i}", "type": "function",
                   "function": {"name": outil["nom"],
                                "arguments": json.dumps(outil["arguments"], ensure_ascii=False)}}
                  for i, outil in enumerate(outils)]
        entree = sum(len(jetons(texte_de(m))) for m in requete["messages"])
        sortie = len(jetons(texte)) + sum(len(jetons(a["function"]["arguments"])) for a in appels)
        fin = "tool_calls" if appels else "stop"
        limite = requete.get("max_completion_tokens") or requete.get("max_tokens")
        if texte and limite and len(jetons(texte)) > limite:
            morceaux = list(re.finditer(r"\w+|[^\w\s]", texte))
            texte, sortie, fin = texte[:morceaux[limite - 1].end()], limite, "length"
        usage = {"prompt_tokens": entree, "completion_tokens": sortie, "total_tokens": entree + sortie}
        if requete.get("stream"):
            options = requete.get("stream_options") or {}
            return self.flux(identifiant, texte, appels, fin,
                             usage if options.get("include_usage") else None, panne)
        message = {"role": "assistant", "content": texte or None}
        if appels:
            message["tool_calls"] = appels
        reponse = {"id": identifiant, "object": "chat.completion", "created": 0, "model": MODELE,
                   "choices": [{"index": 0, "message": message, "finish_reason": fin}], "usage": usage}
        if panne == "json_invalide":
            corps = json.dumps(reponse).encode()[:40]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            return self.wfile.write(corps)
        return self.envoyer(200, reponse)

    def flux(self, identifiant, texte, appels, fin, usage, panne):
        """Envoie la réponse par événements SSE, un fragment par mot."""
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

        def bloc(delta, raison=None):
            return {"id": identifiant, "object": "chat.completion.chunk", "created": 0, "model": MODELE,
                    "choices": [{"index": 0, "delta": delta, "finish_reason": raison}]}

        blocs = [bloc({"role": "assistant", "content": ""})]
        blocs += [bloc({"content": mot}) for mot in re.findall(r"\s*\S+|\s+$", texte)]
        for i, appel in enumerate(appels):
            arguments = appel["function"]["arguments"]
            milieu = len(arguments) // 2
            debut = {**appel, "index": i, "function": {"name": appel["function"]["name"], "arguments": ""}}
            blocs.append(bloc({"tool_calls": [debut]}))
            for part in (arguments[:milieu], arguments[milieu:]):
                blocs.append(bloc({"tool_calls": [{"index": i, "function": {"arguments": part}}]}))
        blocs.append(bloc({}, fin))
        if usage:
            blocs.append({**bloc({}), "choices": [], "usage": usage})
        for numero, contenu in enumerate(blocs):
            if panne == "coupure" and numero == 3:
                return  # La connexion se ferme sans « [DONE] ».
            self.wfile.write(b"data: " + json.dumps(contenu, ensure_ascii=False).encode() + b"\n\n")
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")


def main():
    analyseur = argparse.ArgumentParser(description="Faux serveur LLM déterministe")
    analyseur.add_argument("--hote", default="127.0.0.1")
    analyseur.add_argument("--port", type=int, default=8099)
    analyseur.add_argument("--scenario", help="fichier JSON : liste de règles {contient, texte, outils}")
    analyseur.add_argument("--latence", type=int, default=0, help="attente avant chaque réponse, en millisecondes")
    options = analyseur.parse_args()
    regles = []
    if options.scenario:
        with open(options.scenario, encoding="utf-8") as fichier:
            regles = json.load(fichier)
    serveur = Serveur((options.hote, options.port), regles)
    serveur.latence = options.latence / 1000
    print(f"Faux LLM sur http://{options.hote}:{serveur.server_port}/v1", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
