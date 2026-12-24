"""Console d'un agent : le flux AG-UI 1.0, les accords, et le registre des décisions.

python3 console.py PORT
  POST /agent               RunAgentInput → le flux d'événements de l'exécution
  GET  /fils/ID             la dernière exécution, rejouée depuis son début, puis suivie en direct
  POST /fils/ID/annuler     arrête l'exécution en cours
  POST /apercu              ce que ferait une action modifiée, et l'empreinte à renvoyer pour l'accepter
  GET  /audit               le registre
"""
import datetime
import hashlib
import http.client
import http.server
import json
import os
import pathlib
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

VERSION, TOURS_MAX, CORPS_MAX = "1.0", 8, 200_000
IDENTIFIANT = re.compile(r"[A-Za-z0-9_-]{1,64}")
DECISION = {"type": "object", "properties": {"approved": {"type": "boolean"}, "empreinte": {"type": "string"},
                                            "motif": {"type": "string"}, "editedArgs": {"type": "object"}},
            "required": ["approved"]}
CONSIGNE = ("Vous aidez l'équipe d'exploitation. Lisez avant de proposer. Appelez les outils pour agir : une personne "
            "donnera son accord si nécessaire. Un refus est définitif : ne reproposez pas la même action. Répondez en deux phrases.")


class Refus(Exception):
    def __init__(self, code, raison):
        super().__init__(raison)
        self.code = code


def canon(objet):
    return json.dumps(objet, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def maintenant():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Monde:
    def __init__(self, base):
        self.base = base
        with urllib.request.urlopen(base + "/outils", timeout=10) as r:
            contrats = json.load(r)
        self.effet = {c["function"]["name"]: c["effet"] for c in contrats}
        self.outils = [{"type": "function", "function": c["function"]} for c in contrats]

    def poster(self, chemin, objet, **entetes):
        demande = urllib.request.Request(self.base + chemin, json.dumps(objet).encode(),
                                         {"Content-Type": "application/json", **entetes})
        try:
            with urllib.request.urlopen(demande, timeout=30) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as erreur:
            return erreur.code, json.load(erreur)

    def apercu(self, outil, arguments):
        """Ce qui va se passer, et l'empreinte de ce que la personne aura sous les yeux."""
        code, vu = self.poster("/apercu", {"outil": outil, "arguments": arguments})
        if code != 200:
            raise Refus(422, vu["erreur"])
        return vu, hashlib.sha256(canon([outil, arguments, vu]).encode()).hexdigest()


class Registre:
    """Un fichier où l'on ajoute seulement. Chaque ligne contient l'empreinte de la précédente."""

    def __init__(self, chemin):
        self.chemin, self.verrou, self.precedent = chemin, threading.Lock(), "0" * 64
        if chemin.exists():
            for ligne in chemin.read_bytes().splitlines():
                self.precedent = hashlib.sha256(ligne).hexdigest()

    def noter(self, **faits):
        with self.verrou, self.chemin.open("ab") as f:
            ligne = canon({"le": maintenant(), "precedent": self.precedent, **faits}).encode()
            f.write(ligne + b"\n")
            f.flush()
            os.fsync(f.fileno())                                 # La décision survit à une coupure, avant toute action.
            self.precedent = hashlib.sha256(ligne).hexdigest()


class Fil:
    """Une conversation. Une seule exécution à la fois."""

    def __init__(self, ident, dossier):
        self.ident, self.fichier = ident, dossier / f"{ident}.json"
        self.change = threading.Condition()
        self.actif, self.stop, self.prise, self.ouverts = False, False, None, []
        garde = json.loads(self.fichier.read_text("utf-8")) if self.fichier.exists() else {}
        self.messages, self.etat = garde.get("messages", []), garde.get("etat", {"tour": 0, "lectures": [], "actions": []})
        self.attente, self.evenements = garde.get("attente", {}), garde.get("evenements", [])
        self.reprise = garde.get("reprise")                      # Les dernières décisions reçues, pour reconnaître un double envoi.

    def garder(self):
        brouillon = self.fichier.with_suffix(".tmp")
        brouillon.write_text(json.dumps({c: getattr(self, c) for c in ("messages", "etat", "attente", "evenements", "reprise")},
                                        ensure_ascii=False), "utf-8")
        brouillon.replace(self.fichier)

    def emettre(self, genre, **champs):
        with self.change:
            self.evenements.append({"type": genre, "timestamp": int(time.time() * 1000), **champs,
                                    "metadata": {"seq": len(self.evenements)}})
            self.change.notify_all()

    def ouvrir(self, genre, fin, **champs):
        self.emettre(genre, **champs)
        self.ouverts.append((fin, {c: v for c, v in champs.items() if c in ("messageId", "toolCallId", "stepName")}))

    def fermer(self):
        fin, champs = self.ouverts.pop()
        self.emettre(fin, **champs)

    def modifier(self, op, chemin, valeur):
        cle = chemin.split("/")[1]
        if op == "add":
            self.etat[cle].append(valeur)
        else:
            self.etat[cle] = valeur
        self.emettre("STATE_DELTA", delta=[{"op": op, "path": chemin, "value": valeur}])


class Annule(Exception):
    pass


class Console:
    def __init__(self, env):
        self.dossier = pathlib.Path(env["DOSSIER"])
        self.dossier.mkdir(parents=True, exist_ok=True)
        self.monde, self.registre = Monde(env["MONDE_URL"]), Registre(self.dossier / "audit.jsonl")
        self.fils, self.verrou, self.jetons = {}, threading.Lock(), json.loads(env["JETONS"])
        self.delai, self.seuil = float(env.get("DELAI_ACCORD", "900")), int(env.get("SEUIL", "0"))
        self.modele, self.nom, self.cle = env["LLM_BASE_URL"], env.get("LLM_MODEL", "modele"), env.get("LLM_API_KEY", "")

    def fil(self, ident, creer=False):
        if not isinstance(ident, str) or not IDENTIFIANT.fullmatch(ident):
            raise Refus(400, "threadId : lettres, chiffres, - et _, 64 au plus")
        with self.verrou:
            if ident not in self.fils:
                if not creer and not (self.dossier / f"{ident}.json").exists():
                    raise Refus(404, "conversation inconnue")
                self.fils[ident] = Fil(ident, self.dossier)
            return self.fils[ident]

    # Recevoir une demande

    def demander(self, entree, qui):
        """Vérifie tout, puis lance l'exécution. Rend le fil à suivre."""
        if not isinstance(entree, dict) or not isinstance(entree.get("messages"), list) \
                or not isinstance(entree.get("runId"), str) or not IDENTIFIANT.fullmatch(entree["runId"]):
            raise Refus(400, "threadId, runId et messages sont obligatoires")
        reprise = entree.get("resume") or []
        if not isinstance(reprise, list) or not all(isinstance(r, dict) for r in reprise):
            raise Refus(400, "resume : une liste d'objets")
        self.exiger(qui, "approuver" if reprise else "demander")
        fil = self.fil(entree.get("threadId"), creer=True)
        with fil.change:                                         # Un seul des deux clics passera cette porte.
            if reprise:
                if canon(reprise) == fil.reprise:
                    return fil                                   # Le même envoi, une seconde fois : on montre l'exécution déjà lancée.
                if not fil.attente or fil.actif:
                    raise Refus(409, "rien à décider : une décision a déjà été prise")
                decisions = self.lire_decisions(fil, reprise)
                question, fil.reprise = None, canon(reprise)
            else:
                if fil.actif or fil.attente:
                    raise Refus(409, "une exécution est en cours" if fil.actif else "une décision est attendue")
                question, decisions = self.derniere_question(entree["messages"]), {}
            fil.actif, fil.stop, fil.evenements, fil.ouverts = True, False, [], []
        threading.Thread(target=self.derouler, args=(fil, entree["runId"], question, decisions, qui["nom"]), daemon=True).start()
        return fil

    @staticmethod
    def exiger(qui, droit):
        if droit not in qui["droits"]:
            raise Refus(403, f"droit nécessaire : {droit}")

    @staticmethod
    def derniere_question(messages):
        """Le client envoie tout l'historique. On n'en croit que la dernière phrase : le reste est déjà chez nous."""
        dernier = messages[-1] if messages else None
        if not isinstance(dernier, dict) or dernier.get("role") != "user" or not isinstance(dernier.get("content"), str) \
                or not 0 < len(dernier["content"].strip()) <= 4000:
            raise Refus(400, "le dernier message doit être une question, 4000 caractères au plus")
        return dernier["content"].strip()

    @staticmethod
    def lire_decisions(fil, reprise):
        connues = {r.get("interruptId"): r for r in reprise}
        if manquantes := [n for n in fil.attente if n not in connues]:
            raise Refus(422, f"sans réponse : {', '.join(manquantes)}")
        decisions = {}
        for numero, a in fil.attente.items():
            r, corps = connues[numero], connues[numero].get("payload")
            if r.get("status") == "cancelled":
                decisions[numero] = False, a["arguments"], "abandon", None
                continue
            if time.time() >= a["expire"]:
                raise Refus(410, "cette demande a expiré : abandonnez-la")
            if r.get("status") != "resolved" or not isinstance(corps, dict) or type(corps.get("approved")) is not bool \
                    or not isinstance(corps.get("motif", ""), str) or not isinstance(corps.get("editedArgs", {}), dict):
                raise Refus(422, "réponse attendue : approved, et selon le cas empreinte, motif, editedArgs")
            if corps["approved"] and not isinstance(corps.get("empreinte"), str):
                raise Refus(422, "un accord porte l'empreinte de l'aperçu affiché")
            decisions[numero] = (corps["approved"], corps.get("editedArgs", a["arguments"]), corps.get("motif", "")[:300],
                                 corps.get("empreinte"))
        return decisions

    # Dérouler une exécution

    def derouler(self, fil, run, question, decisions, qui):
        if question is not None:
            fil.messages.append({"id": uuid.uuid4().hex, "role": "user", "content": question})
        fil.par = qui
        fil.usage = {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0}
        fil.emettre("RUN_STARTED", threadId=fil.ident, runId=run, protocolVersion=VERSION)
        fil.emettre("MESSAGES_SNAPSHOT", messages=list(fil.messages))
        fil.emettre("STATE_SNAPSHOT", snapshot=json.loads(json.dumps(fil.etat)))
        fin = {"threadId": fil.ident, "runId": run}
        try:
            for numero, (accord, arguments, motif, _) in decisions.items():  # D'abord écrire toutes les décisions. Ensuite agir.
                a = fil.attente[numero]
                self.registre.noter(genre="décision", fil=fil.ident, appel=a["appel"], outil=a["outil"], propose=a["arguments"],
                                    arguments=arguments, accord=accord, motif=motif, par=qui, vu=a["apercu"]["resume"])
            attente = self.boucler(fil, decisions)
            fil.attente = {a["id"]: a for a in attente}
            issue = {"type": "interrupt", "interrupts": [self.interruption(a) for a in attente]} if attente else {"type": "success"}
            fil.emettre("RUN_FINISHED", **fin, outcome=issue, usage=[fil.usage])
        except Exception as erreur:                              # Rien ne doit laisser la page attendre pour toujours.
            while fil.ouverts:
                fil.fermer()
            self.solder(fil)
            if isinstance(erreur, Annule) or fil.stop:
                fil.emettre("RUN_FINISHED", **fin, outcome={"type": "cancelled"}, usage=[fil.usage])
            else:
                print("exécution en échec :", repr(erreur), file=sys.stderr, flush=True)
                fil.emettre("RUN_ERROR", message=str(erreur) if isinstance(erreur, Refus) else "le modèle ou un outil ne répond pas",
                            code="execution")
        fil.garder()
        with fil.change:
            fil.actif = False
            fil.change.notify_all()

    def solder(self, fil):
        """Un appel sans résultat rendrait la conversation illisible pour le modèle."""
        fil.attente = {}
        faits = {m["toolCallId"] for m in fil.messages if m["role"] == "tool"}
        for appel in [a for m in fil.messages for a in m.get("toolCalls", []) if a["id"] not in faits]:
            fil.messages.append({"id": uuid.uuid4().hex, "role": "tool", "toolCallId": appel["id"], "content": "arrêté avant la fin, résultat inconnu"})

    def boucler(self, fil, decisions):
        if decisions:
            fil.ouvrir("STEP_STARTED", "STEP_FINISHED", stepName="décisions")
            encore, refus = [], False
            for numero, d in decisions.items():                  # Dans l'ordre voulu par l'agent : la suite dépend peut-être du début.
                a = fil.attente[numero]
                a = self.demande(a, "Une action prévue juste avant a été refusée. ") if refus and d[0] else self.appliquer(fil, a, *d)
                encore += [a] if a else []
                refus = refus or not d[0]
            fil.fermer()
            if encore:
                return encore
        for _ in range(TOURS_MAX):
            fil.modifier("replace", "/tour", fil.etat["tour"] + 1)
            fil.ouvrir("STEP_STARTED", "STEP_FINISHED", stepName="réflexion")
            appels = self.interroger(fil)
            fil.fermer()
            if not appels:
                return []
            fil.ouvrir("STEP_STARTED", "STEP_FINISHED", stepName="outils")
            attente = [a for appel in appels if (a := self.traiter(fil, appel))]
            fil.fermer()
            if attente:
                return attente
        raise Refus(500, f"arrêt après {TOURS_MAX} tours")

    def traiter(self, fil, appel):
        """Lit, agit selon la règle, ou rend une demande d'accord."""
        if fil.stop:
            raise Annule
        nom = appel["function"]["name"]
        try:
            arguments = json.loads(appel["function"]["arguments"])
            if nom not in self.monde.effet:
                raise Refus(422, "outil inconnu")
            if not self.monde.effet[nom]:
                fil.modifier("add", "/lectures/-", " ".join([nom, *map(str, arguments.values())]))
                return self.rendre(fil, appel["id"], canon(self.monde.poster(f"/outils/{nom}", arguments)[1]))
            apercu, empreinte = self.monde.apercu(nom, arguments)
        except (ValueError, AttributeError, Refus) as erreur:
            return self.rendre(fil, appel["id"], canon({"erreur": str(erreur) if isinstance(erreur, Refus) else "arguments illisibles"}))
        a = {"appel": appel["id"], "outil": nom, "arguments": arguments, "apercu": apercu, "empreinte": empreinte}
        if apercu["reversible"] and apercu["touches"] <= self.seuil:
            self.registre.noter(genre="décision", fil=fil.ident, appel=a["appel"], outil=nom, propose=arguments, arguments=arguments,
                                accord=True, motif="réversible, personne n'est touché", par="règle", vu=apercu["resume"])
            return self.agir(fil, a, arguments, apercu)
        return self.demande(a)

    def demande(self, a, prevenir=""):
        return {**a, "id": uuid.uuid4().hex, "expire": time.time() + self.delai, "prevenir": prevenir}

    @staticmethod
    def interruption(a):
        expire = datetime.datetime.fromtimestamp(a["expire"], datetime.UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        return {"id": a["id"], "reason": "tool_call", "message": a["prevenir"] + a["apercu"]["resume"], "toolCallId": a["appel"],
                "responseSchema": DECISION, "expiresAt": expire,
                "metadata": {"ag-ui:tool-execution": "server", "outil": a["outil"], "arguments": a["arguments"],
                             "touches": a["apercu"]["touches"], "reversible": a["apercu"]["reversible"], "empreinte": a["empreinte"]}}

    def appliquer(self, fil, a, accord, arguments, motif, empreinte):
        if fil.stop:
            raise Annule
        if not accord:
            fil.modifier("add", "/actions/-", {"outil": a["outil"], "issue": "refusée"})
            return self.rendre(fil, a["appel"], canon({"refuse_par": fil.par, "motif": motif, "conseil": "Rien n'a été fait. Ne reproposez pas cette action."}))
        try:
            apercu, actuelle = self.monde.apercu(a["outil"], arguments)
        except Refus as erreur:
            return self.demande(a, f"Modification impossible : {erreur}. ")
        if actuelle != empreinte:                                # La personne a dit oui à autre chose que ce qui se passerait.
            return self.demande({**a, "arguments": arguments, "apercu": apercu, "empreinte": actuelle}, "La situation a changé. ")
        return self.agir(fil, a, arguments, apercu)

    def agir(self, fil, a, arguments, apercu):
        for essai in (1, 2):                                     # Réponse perdue : la même clé rend la même réponse, sans agir deux fois.
            try:
                code, resultat = self.monde.poster("/actions", {"outil": a["outil"], "arguments": arguments, "version": apercu["version"]},
                                                   **{"Idempotency-Key": a["appel"]})
                break
            except OSError:
                if essai == 2:
                    self.registre.noter(genre="inconnu", fil=fil.ident, appel=a["appel"], outil=a["outil"])
                    raise Refus(502, f"{a['outil']} : résultat inconnu, vérifiez avant de recommencer") from None
        if code == 409:
            apercu, empreinte = self.monde.apercu(a["outil"], arguments)
            return self.demande({**a, "arguments": arguments, "apercu": apercu, "empreinte": empreinte}, "La situation a changé. ")
        self.registre.noter(genre="résultat", fil=fil.ident, appel=a["appel"], outil=a["outil"], resultat=resultat)
        fil.modifier("add", "/actions/-", {"outil": a["outil"], "issue": "faite" if code == 200 else "en échec"})
        if arguments != a["arguments"]:
            resultat = {**resultat, "modifie_par_la_personne": arguments}
        return self.rendre(fil, a["appel"], canon(resultat))

    @staticmethod
    def rendre(fil, appel, contenu):
        message = {"id": uuid.uuid4().hex, "role": "tool", "toolCallId": appel, "content": contenu}
        fil.messages.append(message)
        fil.emettre("TOOL_CALL_RESULT", messageId=message["id"], toolCallId=appel, content=contenu, role="tool")

    # Parler au modèle

    def interroger(self, fil):
        """Relaie la réponse morceau par morceau. Rend les appels d'outils complets."""
        adresse = urllib.parse.urlsplit(self.modele)
        connexion = http.client.HTTPConnection(adresse.netloc, timeout=120)
        corps = {"model": self.nom, "temperature": 0, "stream": True, "stream_options": {"include_usage": True},
                 "tools": self.monde.outils, "messages": [{"role": "system", "content": CONSIGNE}, *map(pour_modele, fil.messages)]}
        ident, texte, appels, complet = uuid.uuid4().hex, "", {}, False
        try:
            connexion.connect()
            fil.prise = connexion.sock
            if fil.stop:
                raise Annule
            connexion.request("POST", adresse.path + "/chat/completions", json.dumps(corps),
                              {"Content-Type": "application/json", "Authorization": f"Bearer {self.cle}"})
            reponse = connexion.getresponse()
            if reponse.status != 200:
                raise OSError(f"modèle : code {reponse.status}")
            fini = False
            for ligne in reponse:
                if not ligne.startswith(b"data:"):
                    continue
                if (donnee := ligne[5:].strip()) == b"[DONE]":
                    fini = True
                    break
                morceau = json.loads(donnee)
                if usage := morceau.get("usage"):
                    fil.usage["inputTokens"] += usage["prompt_tokens"]
                    fil.usage["outputTokens"] += usage["completion_tokens"]
                    fil.usage["totalTokens"] = fil.usage["inputTokens"] + fil.usage["outputTokens"]
                delta = morceau["choices"][0]["delta"] if morceau.get("choices") else {}
                if delta.get("content"):
                    if not texte:
                        fil.ouvrir("TEXT_MESSAGE_START", "TEXT_MESSAGE_END", messageId=ident, role="assistant")
                    texte += delta["content"]
                    fil.emettre("TEXT_MESSAGE_CONTENT", messageId=ident, delta=delta["content"])
                for partie in delta.get("tool_calls") or []:
                    if partie["index"] not in appels:
                        if texte or appels:
                            fil.fermer()                         # On ferme ce qui précède avant d'ouvrir autre chose.
                        appels[partie["index"]] = {"id": uuid.uuid4().hex, "type": "function",
                                                   "function": {"name": partie["function"]["name"], "arguments": ""}}
                        fil.ouvrir("TOOL_CALL_START", "TOOL_CALL_END", toolCallId=appels[partie["index"]]["id"],
                                   toolCallName=partie["function"]["name"], parentMessageId=ident)
                    if bout := partie["function"].get("arguments"):
                        appels[partie["index"]]["function"]["arguments"] += bout
                        fil.emettre("TOOL_CALL_ARGS", toolCallId=appels[partie["index"]]["id"], delta=bout)
            if fil.stop or not fini:
                raise Annule if fil.stop else OSError("réponse du modèle coupée")
            if texte or appels:
                fil.fermer()
            complet = True
        finally:
            fil.prise = None
            connexion.close()
            appels = appels if complet else {}                   # Un appel coupé en deux ne sera jamais exécuté.
            if texte or appels:
                fil.messages.append({"id": ident, "role": "assistant", "content": texte}
                                    | ({"toolCalls": list(appels.values())} if appels else {}))
        return list(appels.values())

    def annuler(self, fil):
        with fil.change:
            if not fil.actif:
                raise Refus(409, "aucune exécution en cours")
            fil.stop = True
        if prise := fil.prise:                                   # Fermer la connexion arrête aussi le calcul du modèle.
            try:
                prise.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def pour_modele(m):
    if m["role"] == "tool":
        return {"role": "tool", "tool_call_id": m["toolCallId"], "content": m["content"]}
    return {"role": m["role"], "content": m["content"]} | ({"tool_calls": m["toolCalls"]} if m.get("toolCalls") else {})


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30
    console, page = None, None

    def repondre(self, code, corps, genre="application/json"):
        corps = corps if isinstance(corps, bytes) else json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        for nom, valeur in (("Content-Type", genre), ("Content-Length", str(len(corps))), ("X-Content-Type-Options", "nosniff"),
                            ("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'")):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(corps)

    def router(self):
        c, chemin = self.console, self.path
        fichiers = {"/": ("page.html", "text/html; charset=utf-8"), "/page.mjs": ("page.mjs", "text/javascript"),
                    "/vue.mjs": ("vue.mjs", "text/javascript")}
        if self.command == "GET" and self.page and chemin in fichiers:
            return self.repondre(200, (self.page / fichiers[chemin][0]).read_bytes(), fichiers[chemin][1])
        if self.command == "GET" and chemin == "/sante":
            return self.repondre(200, {"etat": "ok"})
        corps = self.lire_corps()
        if not (qui := c.jetons.get(self.headers.get("Authorization", "").removeprefix("Bearer "))):
            raise Refus(401, "jeton absent ou inconnu")
        c.exiger(qui, "lire")
        if self.command == "GET" and chemin == "/audit":
            return self.repondre(200, c.registre.chemin.read_bytes() if c.registre.chemin.exists() else b"", "application/x-ndjson")
        trouve = re.fullmatch(r"/fils/([^/]+)(/annuler)?", chemin)
        if self.command == "GET" and trouve and not trouve[2]:
            return self.diffuser(c.fil(trouve[1]))
        if self.command == "POST" and trouve and trouve[2]:
            c.exiger(qui, "demander")
            return self.repondre(202, {"etat": "arrêt demandé"} if c.annuler(c.fil(trouve[1])) is None else {})
        if self.command == "POST" and chemin == "/agent":
            return self.diffuser(c.demander(corps, qui))
        if self.command == "POST" and chemin == "/apercu":
            c.exiger(qui, "approuver")
            if not isinstance(corps, dict) or not isinstance(corps.get("arguments"), dict) or not c.monde.effet.get(str(corps.get("outil"))):
                raise Refus(400, "attendu : outil, arguments")
            apercu, empreinte = c.monde.apercu(corps["outil"], corps["arguments"])
            return self.repondre(200, {**apercu, "empreinte": empreinte})
        raise Refus(404, "adresse inconnue")

    def lire_corps(self):
        if self.command != "POST":
            return None
        longueur = self.headers.get("Content-Length", "")
        if not longueur.isdecimal() or int(longueur) > CORPS_MAX:
            self.close_connection = True
            raise Refus(413, f"corps absent ou supérieur à {CORPS_MAX} octets")
        try:
            return json.loads(self.rfile.read(int(longueur)) or "null")
        except ValueError:
            raise Refus(400, "JSON illisible") from None

    def diffuser(self, fil):
        """Tout depuis le début de l'exécution, puis la suite. Un retardataire voit exactement la même chose que les autres."""
        self.close_connection = True
        self.send_response(200)
        for nom, valeur in (("Content-Type", "text/event-stream"), ("Cache-Control", "no-store"), ("X-Accel-Buffering", "no"),
                            ("Connection", "close")):
            self.send_header(nom, valeur)
        self.end_headers()
        with fil.change:
            evenements = fil.evenements                          # Cette exécution-là, même si une autre commence ensuite.
        rang = 0
        while True:
            with fil.change:
                if rang == len(evenements) and not self.terminee(fil, evenements):
                    fil.change.wait(15)
                nouveaux = evenements[rang:]
                fini = self.terminee(fil, evenements)
            rang += len(nouveaux)
            if nouveaux:
                self.wfile.write("".join(f"data: {json.dumps(e, ensure_ascii=False)}\n\n" for e in nouveaux).encode())
            elif fini:
                return
            else:
                self.wfile.write(b": toujours la\n\n")           # Un commentaire, pour que personne ne coupe une ligne muette.
            self.wfile.flush()

    @staticmethod
    def terminee(fil, evenements):
        return fil.evenements is not evenements or not fil.actif

    def traiter(self):
        try:
            self.router()
        except Refus as refus:
            self.repondre(refus.code, {"erreur": str(refus)})
        except urllib.error.URLError:
            self.repondre(502, {"erreur": "un service ne répond pas"})
        except OSError:
            self.close_connection = True                         # Le lecteur est parti. L'exécution, elle, continue.

    do_GET = do_POST = traiter

    def log_message(self, *_):
        pass


class Serveur(http.server.ThreadingHTTPServer):
    daemon_threads, request_queue_size = True, 64


if __name__ == "__main__":
    Gestionnaire.console = Console(os.environ)
    Gestionnaire.page = pathlib.Path(os.environ["PAGE"]) if os.environ.get("PAGE") else None
    serveur = Serveur((os.environ.get("ADRESSE", "127.0.0.1"), int(sys.argv[1])), Gestionnaire)
    print(f"console prête sur le port {serveur.server_port}", flush=True)
    serveur.serve_forever()
