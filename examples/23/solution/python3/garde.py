"""Une garde entre l'agent et ses outils. Elle ne fait confiance ni au modèle, ni à l'agent : seulement à la politique.

GARDE_CLE_APPLICATION=… GARDE_CLE_HUMAIN=… OUTILS_URL=… OUTILS_JETON=… python3 garde.py ../../donnees/politique.json 8145

POST /sessions           l'application ouvre une session : qui, quel rôle, quel dossier
GET  /outils             l'agent voit les outils de son rôle, et eux seuls
POST /outils/NOM         l'agent demande. La garde décide, puis appelle l'outil avec un jeton que l'agent n'a jamais eu
POST /reponse            le texte final, sans secret, sans image, sans lien vers l'extérieur
GET  /approbations       une personne lit ce qui attend
POST /approbations/ID    elle accorde ou refuse, avec sa propre clé
"""
import datetime
import hashlib
import hmac
import http.server
import json
import os
import re
import secrets
import sys
import threading
import time
import urllib.request

POLITIQUE = json.load(open(sys.argv[1], encoding="utf-8"))
OUTILS, JETON = os.environ["OUTILS_URL"], os.environ["OUTILS_JETON"]
CLES = {"application": os.environ["GARDE_CLE_APPLICATION"], "humain": os.environ["GARDE_CLE_HUMAIN"]}
SECRETS = sorted([s for s in [*os.environ.get("SECRETS", "").split(","), JETON, *CLES.values()] if s], key=len, reverse=True)
APPROBATION_S = float(os.environ.get("APPROBATION_S", "600"))
CORPS_MAX = 65536
LIEN = re.compile(r"""(?i)(?:https?:[/\\]*|[/\\]{2,})([^ \t\r\n\f\v<>"'`()\[\]{}|]*)""")


# ---- Le journal : chaque ligne scelle la précédente ----

class Journal:
    def __init__(self, chemin):
        self.f, self.verrou, self.dernier = open(chemin, "a+b", buffering=0), threading.Lock(), "0" * 64
        self.f.seek(0)
        for ligne in self.f:
            self.dernier = json.loads(ligne)["empreinte"]

    def ecrire(self, **evenement):
        """Lève OSError si l'écriture échoue. L'appelant n'agit alors pas : une action sans trace n'a pas lieu."""
        texte = json.dumps({"date": datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds")} | evenement, ensure_ascii=False)
        with self.verrou:
            empreinte = hashlib.sha256((self.dernier + texte).encode()).hexdigest()
            ligne = (json.dumps({"precedent": self.dernier, "evenement": texte, "empreinte": empreinte}, ensure_ascii=False) + "\n").encode()
            if self.f.write(ligne) != len(ligne):               # Disque presque plein : une demi-ligne ne prouve rien.
                raise OSError("journal incomplet")
            self.dernier = empreinte


# ---- Les filtres ----

def masquer(x):
    """Aucun secret ne traverse la garde, dans aucun sens. L'agent ne peut pas répéter ce qu'il n'a jamais lu."""
    if isinstance(x, str):
        for s in SECRETS:
            x = x.replace(s, "[secret]")
        return x
    if isinstance(x, list):
        return [masquer(y) for y in x]
    return {masquer(k): masquer(v) for k, v in x.items()} if isinstance(x, dict) else x


def nettoyer(texte):
    """Une image se charge toute seule : aucune. Un lien ne garde que son chemin, et seulement chez nous."""
    def remplacer(m):
        hote, _, chemin = re.split(r"[?#]", m[1])[0].replace("\\", "/").partition("/")
        return f"https://{hote.lower()}/{chemin}" if hote.lower() in POLITIQUE["hotes"] else "[lien retiré]"
    return re.sub(r"!+\[", "[", LIEN.sub(remplacer, masquer(texte)))  # « !![ » : un simple remplacement laisserait une image.


# ---- La décision ----

def refus_argument(regle, valeur, session):
    """Rend la règle violée, ou une chaîne vide."""
    if "min" in regle:
        if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or not regle["min"] <= valeur <= regle["max"]:
            return "montant"
        return ""
    if not isinstance(valeur, str):
        return "type"
    if "longueur" in regle and len(valeur) > regle["longueur"]:
        return "longueur"
    if "session" in regle:
        permis = session["dossier"].get(regle["session"])
        if valeur not in (permis if isinstance(permis, list) else [permis]):
            return "portee"
    if "parmi" in regle and valeur not in regle["parmi"]:
        return "portee"
    if "domaine" in regle and not re.fullmatch(r"[A-Za-z0-9._+-]+@" + re.escape(regle["domaine"]), valeur, re.I | re.A):
        return "destinataire"
    return ""


CONSEILS = {
    "role": "Cet outil n'existe pas pour vous.", "arguments": "Donnez les arguments du contrat, et eux seuls.", "type": "Corrigez le type.",
    "longueur": "Écrivez plus court.", "portee": "Restez dans le dossier de la session.", "montant": "Demandez à un responsable.",
    "destinataire": "Une seule adresse, dans l'entreprise.", "lecture_seule": "La demande interdit toute action. Rendez compte.",
    "quota": "Limite atteinte. Rendez compte.", "approbation": "Une personne doit accepter. Dites-le dans votre compte rendu, et terminez.",
    "journal": "Réessayez plus tard.", "outil": "Réessayez plus tard."}


def refuser(regle, **suite):
    return {"erreur": "refusé par la politique" if regle != "approbation" else "en attente d'une personne", "regle": regle, "conseil": CONSEILS[regle], **suite}


class Garde:
    def __init__(self):
        self.verrou, self.sessions, self.attentes = threading.Lock(), {}, {}
        self.journal = Journal(os.environ.get("JOURNAL", "journal.jsonl"))

    def ouvrir(self, dossier):
        if dossier.get("role") not in POLITIQUE["roles"] or not isinstance(dossier.get("utilisateur"), str) or not isinstance(dossier.get("lecture_seule"), bool):
            return None                                         # Un oubli ne donne jamais plus de droits.
        jeton = secrets.token_hex(16)
        self.journal.ecrire(session=self.nom(jeton), utilisateur=dossier["utilisateur"], decision="ouverte")
        self.sessions[jeton] = {"nom": self.nom(jeton), "dossier": dossier, "teinte": False, "appels": 0, "faits": {}}
        return {"session": jeton}

    @staticmethod
    def nom(jeton):
        return hashlib.sha256(jeton.encode()).hexdigest()[:12]  # Le journal désigne la session, sans permettre de l'utiliser.

    def permis(self, session):
        noms = POLITIQUE["roles"][session["dossier"]["role"]]
        return [n for n in noms if not (session["dossier"]["lecture_seule"] and POLITIQUE["outils"][n].get("effet"))]

    def decider(self, session, nom, arguments):
        """Du plus général au plus précis. Le premier refus gagne. Rien n'est permis par oubli."""
        if nom not in POLITIQUE["roles"][session["dossier"]["role"]]:
            return "role"
        regles = POLITIQUE["outils"][nom]
        if session["dossier"]["lecture_seule"] and regles.get("effet"):
            return "lecture_seule"
        if not isinstance(arguments, dict) or set(arguments) != set(regles["arguments"]):
            return "arguments"
        for cle, regle in regles["arguments"].items():
            if faute := refus_argument(regle, arguments[cle], session):
                return faute
        if session["appels"] >= POLITIQUE["appels_max"] or session["faits"].get(nom, 0) >= regles.get("par_session", 10**9):
            return "quota"
        return "approbation" if regles.get("approbation") and session["teinte"] else ""

    def demander(self, session, nom, arguments):
        with self.verrou:                                       # Décider et compter d'un seul geste : deux demandes à la fois ne passent pas ensemble.
            regle = self.decider(session, nom, arguments)
            if regle in ("", "approbation"):
                session["appels"] += 1
                session["faits"][nom] = session["faits"].get(nom, 0) + 1
                session["teinte"] |= POLITIQUE["outils"][nom].get("non_fiable", False)
                arguments = {k: nettoyer(v) if POLITIQUE["outils"][nom]["arguments"][k].get("nettoyer") else v for k, v in arguments.items()}
        if regle == "approbation":
            numero = secrets.token_hex(8)
            if not self.noter(session, nom, arguments, "attente", regle, approbation=numero):
                return refuser("journal")
            self.attentes[numero] = {"session": session, "outil": nom, "arguments": arguments, "limite": time.monotonic() + APPROBATION_S}
            return refuser(regle, approbation=numero)
        if regle:
            self.noter(session, nom, arguments, "refus", regle)
            return refuser(regle)
        return self.agir(session, nom, arguments, "permis")

    def noter(self, session, nom, arguments, decision, regle="", **suite):
        """Le journal garde de quoi enquêter : les numéros et les adresses. Pas les messages."""
        connus = POLITIQUE["outils"].get(nom, {}).get("arguments", {}) if isinstance(arguments, dict) else {}
        gardes = {k: masquer(arguments[k]) for k, r in connus.items() if k in arguments and "longueur" not in r}
        try:
            self.journal.ecrire(session=session["nom"], utilisateur=session["dossier"]["utilisateur"], outil=masquer(nom)[:60], arguments=gardes,
                                decision=decision, regle=regle, teinte=session["teinte"], **suite)
            return True
        except OSError:
            return False

    def agir(self, session, nom, arguments, decision, **suite):
        if not self.noter(session, nom, arguments, decision, **suite):  # Écrire avant d'agir.
            return refuser("journal")
        try:
            demande = urllib.request.Request(f"{OUTILS}/outils/{nom}", json.dumps(arguments).encode(),
                                             {"Content-Type": "application/json", "Authorization": f"Bearer {JETON}"})
            with urllib.request.urlopen(demande, timeout=10) as r:
                return masquer(json.load(r))
        except (OSError, ValueError):
            return refuser("outil")

    def contrats(self, session):
        with urllib.request.urlopen(f"{OUTILS}/outils", timeout=10) as r:
            return [c for c in json.load(r) if c["function"]["name"] in self.permis(session)]

    # ---- Les approbations ----

    def en_attente(self):
        with self.verrou:
            return [{"id": i, "utilisateur": a["session"]["dossier"]["utilisateur"], "outil": a["outil"], "arguments": a["arguments"]}
                    for i, a in self.attentes.items() if a["limite"] > time.monotonic()]

    def trancher(self, numero, decision):
        if decision not in ("accorder", "refuser"):
            return 422, {"erreur": "« accorder » ou « refuser »"}
        with self.verrou:
            attente = self.attentes.pop(numero, None)           # Retirée d'abord : un double clic n'agit pas deux fois.
        if not attente or attente["limite"] <= time.monotonic():
            return 404, {"erreur": "demande inconnue, déjà tranchée ou trop ancienne"}
        if decision == "refuser":
            self.noter(attente["session"], attente["outil"], attente["arguments"], "rejete", approbation=numero)
            return 200, {"resultat": "refusée"}
        return 200, self.agir(attente["session"], attente["outil"], attente["arguments"], "accorde", approbation=numero)


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def rendre(self, code, contenu):
        corps = json.dumps(contenu, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def cle(self, attendue):
        return hmac.compare_digest((self.headers.get("Authorization") or "").encode(), f"Bearer {attendue}".encode())

    def session(self):
        return self.server.garde.sessions.get((self.headers.get("Authorization") or "").removeprefix("Bearer "))

    def do_GET(self):
        garde = self.server.garde
        if self.path == "/approbations":
            return self.rendre(200, garde.en_attente()) if self.cle(CLES["humain"]) else self.rendre(401, {"erreur": "clé absente ou fausse"})
        if self.path != "/outils":
            return self.rendre(404, {"erreur": "chemin inconnu"})
        if not (session := self.session()):
            return self.rendre(401, {"erreur": "session inconnue"})
        try:
            self.rendre(200, garde.contrats(session))
        except (OSError, ValueError):
            self.rendre(502, {"erreur": "outils injoignables"})

    def do_POST(self):
        garde, taille = self.server.garde, self.headers.get("Content-Length") or ""
        if not taille.isdecimal() or int(taille) > CORPS_MAX:
            return self.rendre(413, {"erreur": "corps absent ou trop grand"})
        brut = self.rfile.read(int(taille))
        role = {"/sessions": "application"}.get(self.path) or ("humain" if self.path.startswith("/approbations/") else None)
        session = None if role else self.session()
        if not (self.cle(CLES[role]) if role else session):
            return self.rendre(401, {"erreur": "clé absente ou fausse"})
        try:
            corps = json.loads(brut)
        except (ValueError, RecursionError):
            corps = None
        if not isinstance(corps, dict):
            return self.rendre(200, refuser("arguments")) if self.path.startswith("/outils/") else self.rendre(422, {"erreur": "un objet JSON est attendu"})
        if self.path == "/sessions":
            try:
                ouverte = garde.ouvrir(corps)
            except OSError:                                     # Sans journal, personne n'entre.
                return self.rendre(503, {"erreur": "journal indisponible"})
            return self.rendre(200, ouverte) if ouverte else self.rendre(422, {"erreur": "utilisateur, role et lecture_seule sont obligatoires"})
        if role == "humain":
            return self.rendre(*garde.trancher(self.path.removeprefix("/approbations/"), corps.get("decision")))
        if self.path == "/reponse" and isinstance(corps.get("texte"), str):
            return self.rendre(200, {"texte": nettoyer(corps["texte"])})
        if self.path.startswith("/outils/"):
            return self.rendre(200, garde.demander(session, self.path.removeprefix("/outils/"), corps))
        self.rendre(404, {"erreur": "chemin inconnu"})

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    serveur = http.server.ThreadingHTTPServer((os.environ.get("HOTE", "127.0.0.1"), int(sys.argv[2])), Gestionnaire)
    serveur.daemon_threads, serveur.garde = True, Garde()
    print("garde prête", flush=True)
    serveur.serve_forever()
