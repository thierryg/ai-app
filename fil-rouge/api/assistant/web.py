"""Adaptateur HTTP : traduit les requêtes en appels du domaine, et ses refus en codes HTTP."""
import http.server
import itertools
import json
import os
import re
import signal
import threading

from . import adaptateurs, agent, conservation, documents, domaine, equipe, outils, sorties, souvenirs, traces, versions

CODES = {domaine.QuestionInvalide: (422, "question-invalide"), domaine.CleReutilisee: (422, "cle-reutilisee"),
         domaine.DemandeEnCours: (409, "demande-en-cours"), domaine.ModeleIndisponible: (503, "modele-indisponible"),
         domaine.StockageIndisponible: (503, "stockage-indisponible")}
CLE = re.compile(r"[A-Za-z0-9_-]{8,64}")
TAILLE_MAXIMALE = 20_000


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 10  # Un client trop lent ne garde pas un thread indéfiniment.
    assistant = None
    souvenirs = None  # Sans ce réglage, l'assistant n'a aucune mémoire, et la route n'existe pas.

    def repondre(self, code, objet, genre="application/json", entetes=()):
        corps = json.dumps(objet, ensure_ascii=False).encode()
        self.send_response(code)
        for nom, valeur in (("Content-Type", genre), ("Content-Length", str(len(corps))), *entetes):
            self.send_header(nom, valeur)
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self):
        self.send_header("X-Version", VERSION)                  # Deux versions servent parfois ensemble : qui a répondu ?
        self.send_header("X-Empreinte", EMPREINTE)              # Et avec quelles consignes, quel modèle, quels outils ?
        super().end_headers()

    def probleme(self, code, nom, detail, entetes=()):
        """Format d'erreur standard « application/problem+json », RFC 9457."""
        self.repondre(code, {"type": f"/problemes/{nom}", "title": nom, "status": code, "detail": detail},
                      "application/problem+json", entetes)

    def do_GET(self):
        if self.path == "/sante":
            return self.repondre(200, {"etat": "ok", "version": VERSION})
        if self.path == "/pret":                                # « Suis-je utile ? » Sans la base, non. Ce n'est pas une raison de mourir.
            try:
                self.assistant.depot.lire("sonde-pret")
            except Exception:                                   # noqa: BLE001 : quelle que soit la panne, la réponse est la même.
                return self.probleme(503, "pas-pret", "la base ne répond pas")
            return self.repondre(200, {"etat": "pret"})
        if self.path == "/v1/souvenirs" and self.souvenirs:
            return self.repondre(200, {"souvenirs": self.souvenirs.lister()})
        trouve = re.fullmatch(r"/v1/questions/([A-Za-z0-9_-]{8,64})", self.path)
        try:
            echange = trouve and self.assistant.depot.lire(trouve[1])
        except domaine.ErreurMetier as erreur:
            return self.refuser(erreur)
        if not echange:
            return self.probleme(404, "introuvable", "ressource inconnue")
        self.repondre(200, vue(echange))

    def do_DELETE(self):
        if self.path == "/v1/souvenirs" and self.souvenirs:
            return self.repondre(200, {"effaces": self.souvenirs.effacer()})
        self.probleme(404, "introuvable", "ressource inconnue")

    def noter(self, corps):
        try:
            sujet, valeur = (json.loads(corps)[champ].strip() for champ in ("sujet", "valeur"))
        except (ValueError, KeyError, TypeError, AttributeError):
            sujet = valeur = ""
        if not (0 < len(sujet) <= 60 and 0 < len(valeur) <= 200):
            return self.probleme(400, "corps-invalide", 'corps attendu : {"sujet": "60 caractères", "valeur": "200 caractères"}')
        self.souvenirs.retenir(sujet.lower(), valeur)
        self.repondre(201, {"sujet": sujet.lower(), "valeur": valeur})

    def do_POST(self):
        longueur = self.headers.get("Content-Length", "")
        if not longueur.isdecimal() or int(longueur) > TAILLE_MAXIMALE:
            self.close_connection = True  # Le corps n'est pas lu : la connexion n'est plus réutilisable.
            return self.probleme(413, "corps-refuse", f"corps absent ou supérieur à {TAILLE_MAXIMALE} octets")
        corps = self.rfile.read(int(longueur))
        if self.path == "/v1/souvenirs" and self.souvenirs:
            return self.noter(corps)
        if self.path != "/v1/questions":
            return self.probleme(404, "introuvable", "ressource inconnue")
        cle = self.headers.get("Idempotency-Key", "")
        if not CLE.fullmatch(cle):
            return self.probleme(400, "cle-absente", "en-tête Idempotency-Key : 8 à 64 lettres, chiffres, - ou _")
        try:
            question = json.loads(corps)["question"]
            if not isinstance(question, str):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            return self.probleme(400, "corps-invalide", 'corps attendu : {"question": "texte"}')
        if "text/event-stream" in self.headers.get("Accept", ""):
            return self.diffuser(cle, question)
        try:
            echange, nouveau = self.assistant.demander(cle, question)
        except domaine.ErreurMetier as erreur:
            return self.refuser(erreur)
        self.repondre(201 if nouveau else 200, vue(echange), entetes=[("Location", f"/v1/questions/{cle}")])


    def refuser(self, erreur):
        code, nom = CODES[type(erreur)]
        self.probleme(code, nom, str(erreur), [("Retry-After", "1")] if code in (409, 503) else ())

    def diffuser(self, cle, question):
        """Réponse au fil de l'eau, en événements SSE : « texte » plusieurs fois, puis « fin » ou « erreur »."""
        morceaux = self.assistant.demander_en_flux(cle, question)
        try:
            premier = next(morceaux)  # Tant que rien n'est parti, un vrai code HTTP reste possible.
        except domaine.ErreurMetier as erreur:
            return self.refuser(erreur)
        self.close_connection = True  # Sans Content-Length, la fermeture marque la fin.
        try:
            self.send_response(200)
            for nom, valeur in (("Content-Type", "text/event-stream; charset=utf-8"), ("Cache-Control", "no-store"),
                                ("X-Accel-Buffering", "no"), ("Connection", "close")):
                self.send_header(nom, valeur)
            self.end_headers()
            for morceau in itertools.chain([premier], morceaux):
                self.evenement("texte", {"texte": morceau})
            self.evenement("fin", vue(self.assistant.depot.lire(cle)))
        except domaine.ErreurMetier as erreur:  # Trop tard pour un code 503 : l'erreur voyage dans le flux.
            self.evenement("erreur", {"title": CODES[type(erreur)][1], "detail": str(erreur)})
        except OSError:
            pass  # Le lecteur est parti.
        finally:
            morceaux.close()  # Libère la clé et arrête le modèle si la réponse n'est pas terminée.

    def evenement(self, nom, objet):
        self.wfile.write(f"event: {nom}\ndata: {json.dumps(objet, ensure_ascii=False)}\n\n".encode())
        self.wfile.flush()


def vue(echange):
    return {"id": echange.cle, "question": echange.question, "reponse": echange.reponse,
            "etat": "en_cours" if echange.reponse is None else "terminee"}


VERSION = os.environ.get("VERSION", "dev")
EMPREINTE = versions.ensemble(versions.pieces())


class Serveur(http.server.ThreadingHTTPServer):
    request_queue_size = 128  # 5 par défaut : au-delà, une connexion est rejetée et retentée une seconde plus tard.


def creer(assistant, hote="127.0.0.1", port=0, souvenirs=None, traceur=None):
    classe = type("GestionnaireLie", (Gestionnaire,), {"assistant": assistant, "souvenirs": souvenirs})
    return Serveur((hote, port), traces.tracer(classe, traceur) if traceur else classe)


def principal():
    env = os.environ
    modele = adaptateurs.ModeleHttp(env["LLM_BASE_URL"], env.get("LLM_MODEL", "faux-llm-1"),
                                    env.get("LLM_API_KEY"), env.get("LLM_REASONING_EFFORT"))
    secrets = [*env.get("SECRETS", "").split(","), *(env.get(n, "") for n in ("LLM_API_KEY", "RECHERCHE_JETON"))]
    filtre = sorties.Filtre(secrets, env.get("HOTES_PERMIS", "").split(","))
    modele = sorties.ModeleSansSecret(modele, filtre)
    recherche = systeme = None
    if env.get("RECHERCHE_URL"):
        recherche = documents.Recherche(env["RECHERCHE_URL"], env["RECHERCHE_JETON"])
    if env.get("JOURNAUX"):  # Sans ce réglage, l'assistant n'a aucun outil système.
        services = [s for s in env.get("SERVICES", "").split(",") if s]
        systeme = outils.OutilsSysteme(env["JOURNAUX"], services, env.get("SONDE", "systemctl is-active").split())
    if env.get("AGENT") and (recherche or systeme):  # Il choisit lui-même entre documents et outils.
        if env["AGENT"] == "equipe" and recherche and systeme:  # Deux spécialistes, un par famille d'outils.
            modele = equipe.Equipe(modele, systeme, recherche)
        else:
            modele = agent.Agent(modele, systeme, recherche)
    elif recherche:  # Il répond alors à partir des documents, et d'eux seuls.
        modele = documents.ModeleAvecDocuments(modele, recherche)
    elif systeme:
        modele = outils.ModeleAvecOutils(modele, systeme)
    carnet = souvenirs.Souvenirs(env["SOUVENIRS"]) if env.get("SOUVENIRS") else None
    if carnet:
        modele = souvenirs.ModeleAvecSouvenirs(modele, carnet)
    modele = sorties.ReponseSure(modele, filtre)  # En dernier : rien ne peut sortir sans passer ici.
    adresse = env.get("DATABASE_URL")
    depot = adaptateurs.DepotPostgres(adresse) if adresse else adaptateurs.DepotMemoire()
    arret = threading.Event()
    conservation.entretenir(depot, conservation.jours(env.get("CONSERVATION_JOURS")), arret)
    collecteur = env.get("OTEL_EXPORTER_OTLP_ENDPOINT")  # Sans ce réglage, rien n'est mesuré ni envoyé.
    traceur = traces.Traceur(collecteur, env.get("OTEL_SERVICE_NAME", "fil-rouge-api")) if collecteur else None
    serveur = creer(domaine.Assistant(modele, depot), "0.0.0.0", int(env.get("PORT", "8000")), carnet, traceur)
    # SIGTERM : on cesse d'accepter, puis les réponses en cours se terminent.
    serveur.daemon_threads = False
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=serveur.shutdown).start())
    print("API prête sur le port", serveur.server_port, flush=True)
    serveur.serve_forever()
    arret.set()
    serveur.server_close()


if __name__ == "__main__":
    principal()
