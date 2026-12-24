"""Une équipe d'agents en A2A 1.0. « agent PORT » : un spécialiste qui lit des journaux. « superviseur » : il répartit et rassemble."""
import concurrent.futures
import hashlib
import http.client
import http.server
import json
import os
import pathlib
import socket
import sys
import threading
import time
import urllib.parse
import uuid

CONSIGNES = json.loads(pathlib.Path(os.environ["CONSIGNES"]).read_text(encoding="utf-8"))
NOM = os.environ.get("NOM", "superviseur")
VERSION, RELAIS_MAX, GARDEES, OCTETS_MAX = "1.0", 3, 500, 1 << 20
FINIS = {"COMPLETED", "FAILED", "CANCELED", "REJECTED"}
ATTENTES = {"INPUT_REQUIRED", "AUTH_REQUIRED"}


def envoyer(url, corps=None, entetes=None, delai=60.0, au_depart=None):
    """Rend (statut, objet). « au_depart » reçoit de quoi couper l'appel depuis un autre fil."""
    u = urllib.parse.urlsplit(url)
    c = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(u.netloc, timeout=delai)
    try:
        c.connect()
        if au_depart:
            au_depart(c.sock)
        c.request("GET" if corps is None else "POST", u.path or "/", None if corps is None else json.dumps(corps).encode(), {"Content-Type": "application/json"} | (entetes or {}))
        r = c.getresponse()
        return r.status, json.loads(r.read(OCTETS_MAX))
    finally:
        c.close()


def modele(consigne, texte, schema=None, au_depart=None):
    """Rend (réponse, jetons)."""
    corps = {"model": os.environ.get("LLM_MODEL", "faux-llm-1"), "temperature": 0, "max_tokens": 600,
             "messages": [{"role": "system", "content": consigne}, {"role": "user", "content": texte}]}
    if schema:
        corps["response_format"] = {"type": "json_schema", "json_schema": {"name": "reponse", "strict": True, "schema": schema}}
    cle = os.environ.get("LLM_API_KEY")
    statut, r = envoyer(os.environ["LLM_BASE_URL"] + "/chat/completions", corps, {"Authorization": f"Bearer {cle}"} if cle else None, 300, au_depart)
    if statut != 200 or r["choices"][0]["finish_reason"] != "stop":
        raise ValueError("réponse du modèle inutilisable")
    contenu = r["choices"][0]["message"]["content"]
    return json.loads(contenu) if schema else contenu, r["usage"]["total_tokens"]


# ---------------- Le spécialiste ----------------

class Erreur(Exception):
    def __init__(self, code, message, raison=None, champ=None):
        super().__init__(message)
        self.objet = {"code": code, "message": message}
        if raison:
            self.objet["data"] = [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": raison, "domain": "a2a-protocol.org"}]
        if champ:
            self.objet["data"] = [{"@type": "type.googleapis.com/google.rpc.BadRequest", "fieldViolations": [{"field": champ, "description": message}]}]


def journaux():
    return {f.stem: f for f in sorted(pathlib.Path(os.environ["JOURNAUX"]).glob("*.log")) if f.is_file() and not f.is_symlink()}


def carte(url):
    services = list(journaux())
    return {"name": NOM, "description": f"Lit les journaux de : {', '.join(services)}. Rend la cause d'une panne, avec sa preuve. Ne répare rien.", "version": "1.0.0",
            "supportedInterfaces": [{"url": url, "protocolBinding": "JSONRPC", "protocolVersion": VERSION}],
            "capabilities": {"streaming": False, "pushNotifications": False}, "defaultInputModes": ["application/json", "text/plain"], "defaultOutputModes": ["application/json"],
            "securitySchemes": {"jeton": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}}, "securityRequirements": [{"schemes": {"jeton": {"list": []}}}],
            "skills": [{"id": "enqueter", "name": "Enquêter sur un service", "description": "Cherche la cause d'une panne dans un journal.",
                        "tags": [f"service:{s}" for s in services], "examples": ['{"service": "' + services[0] + '"}'] if services else []}]}


class Tache:
    def __init__(self, qui, contexte):
        self.id, self.qui, self.contexte, self.artefact, self.prise = str(uuid.uuid4()), qui, contexte, None, None
        self.passer("SUBMITTED")

    def passer(self, etat, texte=None):
        self.etat, self.texte, self.numero = etat, texte, time.time_ns()
        self.date = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + f".{time.time_ns() // 1_000_000 % 1000:03}Z"

    def vue(self, artefacts=True):
        statut = {"state": f"TASK_STATE_{self.etat}", "timestamp": self.date}
        if self.texte:
            statut["message"] = {"messageId": str(uuid.uuid4()), "role": "ROLE_AGENT", "taskId": self.id, "contextId": self.contexte, "parts": [{"text": self.texte}]}
        return {"id": self.id, "contextId": self.contexte, "status": statut} | ({"artifacts": [self.artefact]} if artefacts and self.artefact else {})


class Specialiste:
    def __init__(self):
        self.change = threading.Condition()                      # Protège les tâches, et réveille ceux qui attendent un changement.
        self.taches, self.messages, self.places = {}, {}, threading.Semaphore(int(os.environ.get("PLACES", 2)))

    # ---- Le travail ----

    def travailler(self, tache, service):
        with self.places:
            with self.change:
                if tache.etat != "SUBMITTED":
                    return
                tache.passer("WORKING")
                self.change.notify_all()
            try:
                rapport, jetons = self.enqueter(tache, service)
                fin, texte = "COMPLETED", None
            except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException) as e:
                fin, texte = "FAILED", str(e) if type(e) is ValueError else "le modèle ne répond pas"
        with self.change:
            if tache.etat != "WORKING":                          # Annulée pendant le travail : le résultat arrive trop tard, on le jette.
                return
            if fin == "COMPLETED":
                tache.artefact = {"artifactId": "rapport", "name": "rapport", "parts": [{"data": rapport, "mediaType": "application/json"}], "metadata": {"jetons": jetons}}
            tache.passer(fin, texte)
            self.change.notify_all()

    def enqueter(self, tache, service):
        lignes, total, remarque = journaux()[service].read_text(encoding="utf-8").splitlines(), 0, ""
        for _ in range(2):
            r, jetons = modele(CONSIGNES["lecteur"], f"### {service}\n" + "\n".join(f"{n}| {x}" for n, x in enumerate(lignes, 1)) + "\n\nQuelle est la cause ?" + remarque,
                               CONSIGNES["schema_rapport"], lambda prise: setattr(tache, "prise", prise))
            total += jetons
            if r["cause"] == "aucune":
                return {"service": service, "cause": "aucune", "heure": None, "preuve": None}, total
            if 1 <= r["ligne"] <= len(lignes):                   # Le modèle montre une ligne, le programme la recopie : rien ne s'invente.
                preuve = lignes[r["ligne"] - 1]
                return {"service": service, "cause": r["cause"], "heure": preuve.split(" ", 1)[0], "preuve": preuve}, total
            remarque = f" Le numéro de ligne va de 1 à {len(lignes)}."
        raise ValueError("aucune preuve : la ligne citée n'existe pas")

    # ---- Le protocole ----

    def mienne(self, id_, qui):
        tache = self.taches.get(id_) if isinstance(id_, str) else None
        if not tache or tache.qui != qui:                        # « Pas à vous » et « n'existe pas » : la même réponse.
            raise Erreur(-32001, "tâche inconnue", "TASK_NOT_FOUND")
        return tache

    def envoyer(self, params, qui):
        m = params.get("message")
        if not isinstance(m, dict) or not isinstance(m.get("messageId"), str) or not m["messageId"]:
            raise Erreur(-32602, "message.messageId est obligatoire", champ="message.messageId")
        if m.get("role") != "ROLE_USER":
            raise Erreur(-32602, "message.role doit valoir ROLE_USER", champ="message.role")
        parts = m.get("parts")
        if not isinstance(parts, list) or not parts or not all(isinstance(p, dict) and p for p in parts):
            raise Erreur(-32602, "message.parts doit contenir au moins une partie", champ="message.parts")
        if any("raw" in p or "url" in p for p in parts):
            raise Erreur(-32005, "cet agent lit du texte et du JSON, pas des fichiers", "CONTENT_TYPE_NOT_SUPPORTED")
        with self.change:
            tache = self.messages.get((qui, m["messageId"]))     # Le même message, renvoyé après une coupure : la même tâche.
            if not tache:
                tache = self.accueillir(m, parts, qui)
                self.messages[qui, m["messageId"]] = tache
                self.oublier()
            if not (params.get("configuration") or {}).get("returnImmediately"):
                self.change.wait_for(lambda: tache.etat in FINIS | ATTENTES)
            return {"task": tache.vue()}

    def accueillir(self, m, parts, qui):
        if m.get("taskId"):
            tache = self.mienne(m["taskId"], qui)
            if m.get("contextId") not in (None, "", tache.contexte):
                raise Erreur(-32602, "contextId ne correspond pas à cette tâche", champ="message.contextId")
            if tache.etat != "INPUT_REQUIRED":
                raise Erreur(-32004, "cette tâche n'attend pas de message", "UNSUPPORTED_OPERATION")
        else:
            tache = Tache(qui, m.get("contextId") or str(uuid.uuid4()))
            self.taches[tache.id] = tache
        trajet = (m.get("metadata") or {}).get("trajet") or []
        if NOM in trajet or len(trajet) > RELAIS_MAX:            # Je l'ai déjà eue en main : la reprendre serait tourner en rond.
            tache.passer("REJECTED", "boucle de délégation : " + " → ".join(map(str, trajet)))
            return tache
        connus, service = journaux(), next((p["data"]["service"] for p in parts if isinstance(p.get("data"), dict) and "service" in p["data"]), None)
        if service is None:
            mots = " ".join(str(p.get("text", "")) for p in parts).lower().replace(".", " ").replace("?", " ").replace(",", " ").split()
            nommes = [s for s in connus if s in mots]
            service = nommes[0] if len(nommes) == 1 else None
        if service is None:
            tache.passer("INPUT_REQUIRED", "Quel service ? Je connais : " + ", ".join(connus))
        elif service not in connus:
            tache.passer("REJECTED", "service inconnu. Je connais : " + ", ".join(connus))
        else:
            tache.passer("SUBMITTED")
            threading.Thread(target=self.travailler, args=(tache, service), daemon=True).start()
        self.change.notify_all()
        return tache

    def oublier(self):
        for t in [t for t in self.taches.values() if t.etat in FINIS][:max(0, len(self.taches) - GARDEES)]:
            del self.taches[t.id]
            self.messages = {cle: x for cle, x in self.messages.items() if x is not t}

    def annuler(self, params, qui):
        with self.change:
            tache = self.mienne(params.get("id"), qui)
            if tache.etat in FINIS:
                raise Erreur(-32002, "cette tâche est terminée", "TASK_NOT_CANCELABLE")
            tache.passer("CANCELED")
            if tache.prise:                                      # Couper l'appel au modèle : sinon il calcule, et se paie, pour rien.
                try:
                    tache.prise.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
            self.change.notify_all()
            return tache.vue()

    def lister(self, params, qui):
        taille = params.get("pageSize", 50)
        if type(taille) is not int or not 1 <= taille <= 100:
            raise Erreur(-32602, "pageSize va de 1 à 100", champ="pageSize")
        with self.change:
            choix = sorted((t for t in self.taches.values() if t.qui == qui and params.get("contextId") in (None, "", t.contexte)
                            and params.get("status") in (None, "TASK_STATE_UNSPECIFIED", f"TASK_STATE_{t.etat}")), key=lambda t: -t.numero)
            total, suite = len(choix), params.get("pageToken") or ""
            if suite:
                if not suite.isdecimal():
                    raise Erreur(-32602, "pageToken inconnu", champ="pageToken")
                choix = [t for t in choix if t.numero < int(suite)]
            page = choix[:taille]
            return {"tasks": [t.vue(params.get("includeArtifacts") is True) for t in page], "totalSize": total, "pageSize": len(page),
                    "nextPageToken": str(page[-1].numero) if len(choix) > taille else ""}

    def lire(self, params, qui):
        with self.change:
            return self.mienne(params.get("id"), qui).vue()

    def traiter(self, demande, version, qui):
        id_ = {}
        try:
            if not isinstance(demande, dict) or demande.get("jsonrpc") != "2.0" or not isinstance(demande.get("method"), str) or type(demande.get("id")) not in (str, int):
                raise Erreur(-32600, "demande JSON-RPC attendue")
            id_, params = {"id": demande["id"]}, demande.get("params", {})
            if not isinstance(params, dict):
                raise Erreur(-32602, "params doit être un objet")
            if version != VERSION:                               # Sans en-tête, la norme impose de lire « 0.3 ».
                raise Erreur(-32009, f"version {version or '0.3'} non prise en charge ; cet agent parle : {VERSION}", "VERSION_NOT_SUPPORTED")
            methode = demande["method"]
            faire = {"SendMessage": self.envoyer, "GetTask": self.lire, "CancelTask": self.annuler, "ListTasks": self.lister}.get(methode)
            if faire:
                return {"jsonrpc": "2.0"} | id_ | {"result": faire(params, qui)}
            if methode in ("SendStreamingMessage", "SubscribeToTask", "GetExtendedAgentCard"):
                raise Erreur(-32004, "la carte de cet agent n'annonce pas cette capacité", "UNSUPPORTED_OPERATION")
            if methode.endswith(("TaskPushNotificationConfig", "TaskPushNotificationConfigs")):
                raise Erreur(-32003, "cet agent n'envoie pas de notification", "PUSH_NOTIFICATION_NOT_SUPPORTED")
            raise Erreur(-32601, "méthode inconnue")
        except Erreur as e:
            return {"jsonrpc": "2.0", "id": None} | id_ | {"error": e.objet}


class Http(http.server.BaseHTTPRequestHandler):
    protocol_version, timeout = "HTTP/1.1", 30

    def rendre(self, statut, objet, **entetes):
        octets = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(statut)
        for nom, valeur in ({"Content-Type": "application/json", "Content-Length": str(len(octets)), "Connection": "close"} | entetes).items():
            self.send_header(nom.replace("_", "-"), valeur)
        self.end_headers()
        self.wfile.write(octets)
        self.close_connection = True

    def do_GET(self):
        if self.path == "/.well-known/agent-card.json":          # Publique : elle dit comment s'identifier, pas les secrets.
            c = carte(self.server.url)
            marque = '"' + hashlib.sha256(json.dumps(c).encode()).hexdigest()[:16] + '"'
            if self.headers.get("If-None-Match") == marque:      # Le client a déjà cette version.
                self.send_response(304)
                return self.end_headers()
            return self.rendre(200, c, Cache_Control="max-age=60", ETag=marque)
        self.rendre(404, {"erreur": "chemin inconnu"})

    def do_POST(self):
        if self.path != "/a2a":
            return self.rendre(404, {"erreur": "chemin inconnu"})
        genre, _, jeton = (self.headers.get("Authorization") or "").partition(" ")
        qui = json.loads(os.environ["JETONS"]).get(jeton) if genre.lower() == "bearer" else None
        if not qui:
            return self.rendre(401, {"erreur": "jeton attendu"}, WWW_Authenticate="Bearer")
        longueur = self.headers.get("Content-Length") or ""
        if not longueur.isdecimal() or int(longueur) > OCTETS_MAX:
            return self.rendre(413, {"erreur": "corps absent ou trop long"})
        try:
            demande = json.loads(self.rfile.read(int(longueur)))
        except ValueError:
            return self.rendre(200, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "JSON illisible"}})
        self.rendre(200, self.server.specialiste.traiter(demande, (self.headers.get("A2A-Version") or "").strip(), qui))

    def log_message(self, *_):
        pass


# ---------------- Le superviseur ----------------

class Refus(Exception):
    pass


def decouvrir(base):
    """Rend l'adresse où parler, et les services connus. Une carte est un texte écrit par un autre : on la contrôle."""
    statut, c = envoyer(base + "/.well-known/agent-card.json", delai=5)
    interface = next((i for i in c.get("supportedInterfaces", []) if i.get("protocolBinding") == "JSONRPC" and i.get("protocolVersion") == VERSION), None) if statut == 200 else None
    if not interface:
        raise Refus("aucune interface JSON-RPC 1.0")
    if urllib.parse.urlsplit(interface["url"])[:2] != urllib.parse.urlsplit(base)[:2]:
        raise Refus("la carte désigne une autre machine")        # Sinon, notre jeton partirait chez un inconnu.
    return {"nom": c["name"], "url": interface["url"], "services": [t[8:] for s in c["skills"] for t in s["tags"] if t.startswith("service:")]}


class Superviseur:
    def __init__(self, demande):
        self.demande, self.jetons, self.verrou = demande, 0, threading.Lock()
        self.fin = time.monotonic() + demande.get("delai", 60)
        self.suivi = []

    def appeler(self, url, methode, params):
        corps = {"jsonrpc": "2.0", "id": 1, "method": methode, "params": params}
        statut, r = envoyer(url, corps, {"Authorization": "Bearer " + os.environ["JETON"], "A2A-Version": VERSION}, 10)
        if statut != 200 or "result" not in r:
            raise Refus(r.get("error", {}).get("message") or f"statut {statut}")
        return r["result"]

    def deleguer(self, agent, service):
        """Rend le rapport, ou lève Refus avec la raison."""
        message = {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"data": {"service": service}, "mediaType": "application/json"}],
                   "metadata": {"trajet": [NOM]}}
        for essai in range(2):
            try:
                tache = self.appeler(agent["url"], "SendMessage", {"message": message, "configuration": {"returnImmediately": True}})["task"]
                break
            except (OSError, ValueError, http.client.HTTPException):
                if essai:                                        # Même messageId au second essai : la tâche n'existera pas deux fois.
                    raise
        attente = 0.05
        while tache["status"]["state"] not in {f"TASK_STATE_{e}" for e in FINIS | ATTENTES}:
            if time.monotonic() >= self.fin:
                self.appeler(agent["url"], "CancelTask", {"id": tache["id"]})
                raise Refus("délai dépassé, tâche annulée")
            time.sleep(attente)
            attente = min(attente * 1.5, 1)
            tache = self.appeler(agent["url"], "GetTask", {"id": tache["id"]})
        if tache["status"]["state"] != "TASK_STATE_COMPLETED":
            raise Refus(tache["status"].get("message", {}).get("parts", [{}])[0].get("text") or tache["status"]["state"])
        rapport = tache["artifacts"][0]
        with self.verrou:
            self.jetons += rapport.get("metadata", {}).get("jetons", 0)
        return rapport["parts"][0]["data"]

    def confier(self, service, agents):
        """Essaie chaque agent capable, l'un après l'autre. Rend (rapport, None) ou (None, raison)."""
        raison = "aucun agent ne connaît ce service"
        for agent in (a for a in agents if service in a["services"]):
            debut = time.monotonic()
            try:
                rapport = self.deleguer(agent, service)
                if rapport.get("service") != service:
                    raise Refus("rapport d'un autre service")
                raison = None
            except (Refus, OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, http.client.HTTPException) as e:
                rapport, raison = None, str(e) if isinstance(e, Refus) else "agent injoignable"
            with self.verrou:
                self.suivi.append({"service": service, "agent": agent["nom"], "resultat": raison or "rapport reçu", "ms": round((time.monotonic() - debut) * 1000)})
            if rapport or time.monotonic() >= self.fin:
                break
        return (rapport, None) if raison is None else (None, raison)

    def conduire(self):
        def essayer(base):
            try:
                return decouvrir(base)
            except (Refus, OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException) as e:
                self.suivi.append({"agent": base, "resultat": str(e) if isinstance(e, Refus) else "agent injoignable"})
        with concurrent.futures.ThreadPoolExecutor(16) as groupe:
            agents = [a for a in groupe.map(essayer, json.loads(os.environ["AGENTS"])) if a]
            connus = sorted({s for a in agents for s in a["services"]})
            services = self.demande.get("services") or self.planifier(connus)
            resultats = dict(zip(services, groupe.map(lambda s: self.confier(s, agents), services)))
        rapports = {s: r for s, (r, _) in resultats.items() if r}
        manquants = {s: raison for s, (r, raison) in resultats.items() if not r}
        propres = [r for r in rapports.values() if r["cause"] not in ("aucune", "dependance")]
        premiere = min(propres, key=lambda r: r["heure"])["service"] if propres else None      # Comparer des heures n'est pas un travail de modèle.
        etat = "echec" if not rapports else "partiel" if manquants else "complet"
        return {"etat": etat, "premiere": premiere, "rapports": rapports, "manquants": manquants, "reponse": self.rediger(rapports, manquants, premiere),
                "jetons": self.jetons, "suivi": self.suivi}

    def planifier(self, connus):
        if not connus:
            return []
        schema = {"type": "object", "additionalProperties": False, "required": ["services"], "properties": {"services": {"type": "array", "items": {"type": "string", "enum": connus}}}}
        try:
            plan, jetons = modele(CONSIGNES["plan"], f"Services : {', '.join(connus)}\nDemande : {self.demande.get('demande', '')}", schema)
            self.jetons += jetons
            choisis = [s for s in connus if s in plan["services"]]
        except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException):
            choisis = []
        return choisis or connus                                 # Un plan vide ou perdu : on examine tout.

    def rediger(self, rapports, manquants, premiere):
        faits = [f"{s} : {r['cause']}" + (f" depuis {r['heure']}" if r["heure"] else "") for s, r in sorted(rapports.items())]
        sans = "Sans rapport : " + ", ".join(sorted(manquants)) + "." if manquants else ""
        if not rapports:                                         # Rien à résumer : un modèle inventerait.
            return sans
        try:
            texte, jetons = modele(CONSIGNES["synthese"], f"Demande : {self.demande.get('demande', 'bilan de la nuit')}\nRapports :\n" + "\n".join(faits) + f"\nPremière panne : {premiere}\n{sans}")
            self.jetons += jetons
        except (OSError, ValueError, KeyError, IndexError, TypeError, http.client.HTTPException):
            texte = " ; ".join(faits)                            # Sans modèle, les faits suffisent.
        return (texte.strip() + " " + sans).strip()              # Le manque est écrit par le programme : le modèle pourrait l'oublier.


if __name__ == "__main__":
    if sys.argv[1] == "agent":
        port, hote = int(sys.argv[2]), os.environ.get("ADRESSE", "127.0.0.1")
        serveur = http.server.ThreadingHTTPServer((hote, port), Http)
        serveur.daemon_threads, serveur.request_queue_size = True, 64
        serveur.url, serveur.specialiste = os.environ.get("URL_PUBLIQUE", f"http://127.0.0.1:{port}/a2a"), Specialiste()
        serveur.serve_forever()
    for ligne in sys.stdin:
        print(json.dumps(Superviseur(json.loads(ligne)).conduire(), ensure_ascii=False), flush=True)
