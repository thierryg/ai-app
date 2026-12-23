"""Une petite gateway LLM : clés par équipe, quota, budget, repli, coûts. Usage : PORT=8100 gateway.py config.json"""
import collections
import hashlib
import http.client
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TAILLE_MAX = 1024 * 1024
VERROU = threading.Lock()                       # Protège les comptes et l'état des cibles.


class Refus(Exception):
    def __init__(self, code, genre, message, attente=None):
        super().__init__(message)
        self.code, self.genre, self.attente = code, genre, attente


def tarif(cible):
    """1 $ par million de jetons = 1 000 nanodollars par jeton. Des entiers : aucune erreur d'arrondi cumulée."""
    return [round(cible[cle] * 1000) for cle in ("entree", "cache", "sortie")]


def cout(cible, usage):
    """Renvoie (jetons d'entrée, dont cache, de sortie, nanodollars), ou None si les compteurs sont inutilisables."""
    details = usage.get("prompt_tokens_details") if isinstance(usage, dict) else None
    compteurs = [usage.get("prompt_tokens"), (details or {}).get("cached_tokens") or 0,
                 usage.get("completion_tokens")] if isinstance(usage, dict) else [None]
    if any(type(n) is not int or n < 0 for n in compteurs):
        return None
    entree, cache, sortie = compteurs
    cache = min(cache, entree)
    pe, pc, ps = tarif(cible)
    return entree, cache, sortie, (entree - cache) * pe + cache * pc + sortie * ps


class Compte:
    def __init__(self, reglages):
        self.budget = round(reglages["budget_jour"] * 1e9)
        self.par_minute, self.modeles = reglages["requetes_minute"], set(reglages["modeles"])
        self.arrivees, self.jour = collections.deque(), None
        self.nouveau_jour()

    def nouveau_jour(self):
        jour = time.gmtime().tm_yday
        if jour != self.jour:                   # Les réservations en cours survivent à minuit.
            self.jour, self.depense, self.requetes, self.jetons = jour, 0, 0, [0, 0, 0]
            self.reserve = getattr(self, "reserve", 0)

    def quota(self):
        maintenant = time.monotonic()
        while self.arrivees and maintenant - self.arrivees[0] >= 60:
            self.arrivees.popleft()
        if len(self.arrivees) >= self.par_minute:
            raise Refus(429, "quota", "trop de requêtes pour cette équipe", 60 - int(maintenant - self.arrivees[0]))
        self.arrivees.append(maintenant)

    def reserver(self, montant):
        self.nouveau_jour()
        if self.depense + self.reserve + montant > self.budget:
            raise Refus(402, "budget", "budget du jour insuffisant pour cette requête")
        self.reserve += montant


class Gateway:
    def __init__(self, config):
        self.config = config
        self.equipes = {e["cle_sha256"]: (nom, Compte(e)) for nom, e in config["equipes"].items()}
        self.etats = collections.defaultdict(lambda: [0, 0.0])      # Nom de la cible : échecs de suite, fin du repos.

    def identifier(self, entete):
        cle = (entete or "").removeprefix("Bearer ").strip()
        trouve = self.equipes.get(hashlib.sha256(cle.encode()).hexdigest())
        if not trouve:
            raise Refus(401, "cle", "clé absente ou inconnue")
        return trouve

    def choisir(self, demande, corps):
        """L'alias « auto » devient un alias réel, par une règle lisible."""
        regle = self.config.get("routage", {}).get(demande)
        if not regle:
            return demande
        dernier = corps["messages"][-1].get("content")
        texte = dernier if isinstance(dernier, str) else json.dumps(dernier, ensure_ascii=False)
        difficile = len(texte) > regle["longueur"] or any(m in texte.lower() for m in regle["mots"])
        return regle["difficile" if difficile else "simple"]

    def preparer(self, compte, brut):
        try:
            corps = json.loads(brut)
            if not isinstance(corps, dict) or not isinstance(corps["messages"][-1], dict):
                raise ValueError
        except (ValueError, KeyError, IndexError, TypeError):
            raise Refus(400, "requete", "JSON avec « model » et « messages » attendu") from None
        demande = corps.get("model")
        if not isinstance(demande, str) or demande not in compte.modeles:
            raise Refus(403, "modele", "modèle non autorisé pour cette équipe")
        if corps.get("n", 1) != 1:              # n = 50 multiplierait la sortie, donc la dépense, par 50.
            raise Refus(400, "requete", "« n » doit valoir 1")
        voulu = corps.pop("max_completion_tokens", None) or corps.get("max_tokens") or self.config["sortie_max"]
        if type(voulu) is not int or voulu < 1:
            raise Refus(400, "requete", "« max_tokens » doit être un entier positif")
        corps["max_tokens"] = min(voulu, self.config["sortie_max"])
        if corps.get("stream"):
            corps["stream_options"] = {"include_usage": True}       # Sans lui, un flux n'a pas de prix.
        return corps, self.config["modeles"][self.choisir(demande, corps)]

    def appeler(self, cible, corps):
        entetes = {"Content-Type": "application/json"}
        if cible.get("cle_env"):
            entetes["Authorization"] = "Bearer " + os.environ.get(cible["cle_env"], "")
        requete = urllib.request.Request(cible["url"] + "/chat/completions", headers=entetes,
                                         data=json.dumps({**corps, "model": cible["modele"]}).encode())
        return urllib.request.urlopen(requete, timeout=cible["delai_ms"] / 1000)

    def noter(self, cible, reussi):
        with VERROU:
            etat = self.etats[cible["nom"]]
            etat[0] = 0 if reussi else etat[0] + 1
            if etat[0] >= self.config["echecs_max"]:
                etat[1] = time.monotonic() + self.config["repos_ms"] / 1000

    def essayer(self, cibles, corps, trace):
        """Parcourt les cibles dans l'ordre. Rend (cible, code, réponse ouverte en flux, ou corps entier)."""
        for cible in cibles:
            with VERROU:
                if self.etats[cible["nom"]][1] > time.monotonic():
                    continue                    # Cette cible se repose : inutile d'attendre son délai.
            trace["tentatives"] += 1
            try:
                reponse = self.appeler(cible, corps)
                contenu = reponse if corps.get("stream") else reponse.read()
                if not corps.get("stream"):
                    json.loads(contenu)         # Un 200 illisible est une panne comme une autre.
                self.noter(cible, True)
                return cible, 200, contenu
            except urllib.error.HTTPError as erreur:
                if erreur.code in (400, 404, 413, 422):             # La requête est fautive : ailleurs aussi.
                    self.noter(cible, True)
                    return cible, erreur.code, erreur.read()
                self.noter(cible, False)        # 401 et 403 : c'est notre clé, pas celle du client.
            except (OSError, http.client.HTTPException, ValueError):
                self.noter(cible, False)
        raise Refus(502 if trace["tentatives"] else 503, "fournisseurs", "aucun modèle disponible", 1)


class Gestionnaire(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    log_message = lambda *_: None

    def envoyer(self, code, corps, **entetes):
        self.send_response(code)
        for nom, valeur in {"Content-Type": "application/json", "Content-Length": len(corps), **entetes}.items():
            self.send_header(nom.replace("_", "-"), str(valeur))
        self.end_headers()
        self.wfile.write(corps)

    def refuser(self, refus):
        self.close_connection = True            # Le corps n'a peut-être pas été lu.
        attente = {"Retry_After": max(1, refus.attente)} if refus.attente is not None else {}
        self.envoyer(refus.code, json.dumps({"error": {"type": refus.genre, "message": str(refus)}},
                                            ensure_ascii=False).encode(), Connection="close", **attente)

    def do_GET(self):
        if self.path == "/sante":
            return self.envoyer(200, b'{"etat": "ok"}')
        try:
            nom, compte = self.server.gateway.identifier(self.headers.get("Authorization"))
            if self.path != "/couts":
                raise Refus(404, "chemin", "chemin inconnu")
        except Refus as refus:
            return self.refuser(refus)
        with VERROU:
            compte.nouveau_jour()
            bilan = {"equipe": nom, "budget": compte.budget, "depense": compte.depense, "reserve": compte.reserve,
                     "requetes": compte.requetes, "entree": compte.jetons[0], "cache": compte.jetons[1],
                     "sortie": compte.jetons[2]}
        self.envoyer(200, json.dumps(bilan).encode())

    def do_POST(self):
        gateway, debut, reserve, compte = self.server.gateway, time.monotonic(), 0, None
        trace = {"equipe": None, "cible": None, "statut": 0, "tentatives": 0}
        facture = (0, 0, 0, 0)
        try:
            trace["equipe"], compte = gateway.identifier(self.headers.get("Authorization"))
            if self.path != "/v1/chat/completions":
                raise Refus(404, "chemin", "chemin inconnu")
            taille = self.headers.get("Content-Length", "")
            if not taille.isdecimal() or int(taille) > TAILLE_MAX:
                raise Refus(413, "taille", "corps absent ou trop grand")
            brut = self.rfile.read(int(taille))
            corps, cibles = gateway.preparer(compte, brut)
            # Au pire : un jeton par octet lu, la sortie maximale, et la cible la plus chère.
            pire = max(len(brut) * tarif(c)[0] + corps["max_tokens"] * tarif(c)[2] for c in cibles)
            with VERROU:
                compte.quota()
                compte.reserver(pire)
                reserve = pire
            cible, code, contenu = gateway.essayer(cibles, corps, trace)
            trace["cible"], trace["statut"] = cible["nom"], code
            if code == 200:
                # Si le compteur manque, la réservation est facturée : mieux vaut surestimer qu'ignorer.
                facture = (0, 0, 0, reserve)
                if corps.get("stream"):
                    facture = self.relayer(contenu, cible) or facture
                    return
                facture = cout(cible, json.loads(contenu).get("usage")) or facture
            self.envoyer(code, contenu, X_Fournisseur=cible["nom"], X_Tentatives=trace["tentatives"], X_Cout=facture[3])
        except Refus as refus:
            trace["statut"] = refus.code
            self.refuser(refus)
        except OSError:
            self.close_connection = True        # Le client est parti. La dépense, elle, a eu lieu.
        finally:
            if compte:
                with VERROU:
                    compte.reserve -= reserve
                    compte.depense += facture[3]
                    compte.requetes += trace["statut"] == 200
                    compte.jetons = [a + b for a, b in zip(compte.jetons, facture)]
            # Ni la clé, ni le texte : seulement de quoi expliquer la facture.
            print(json.dumps({**trace, **dict(zip(("entree", "cache", "sortie", "cout"), facture)),
                              "ms": round((time.monotonic() - debut) * 1000)}), flush=True)

    def relayer(self, reponse, cible):
        """Recopie le flux ligne à ligne et retient le compteur au passage."""
        self.close_connection, facture = True, None
        self.send_response(200)
        for nom, valeur in (("Content-Type", "text/event-stream"), ("X-Fournisseur", cible["nom"]), ("Connection", "close")):
            self.send_header(nom, valeur)
        self.end_headers()
        try:
            with reponse:
                for ligne in reponse:
                    if ligne.startswith(b"data: {") and b'"usage"' in ligne:
                        facture = cout(cible, json.loads(ligne[6:]).get("usage")) or facture
                    self.wfile.write(ligne)
                    self.wfile.flush()
        except (OSError, http.client.HTTPException, ValueError):
            pass                                # Des mots sont déjà partis : plus de repli possible.
        return facture


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : PORT=8100 gateway.py config.json")
    with open(sys.argv[1], encoding="utf-8") as fichier:
        configuration = json.load(fichier)
    ThreadingHTTPServer.request_queue_size = 128
    serveur = ThreadingHTTPServer((os.environ.get("HOTE", "127.0.0.1"), int(os.environ.get("PORT", "8100"))), Gestionnaire)
    serveur.gateway = Gateway(configuration)
    print(f"gateway prête sur le port {serveur.server_port}", flush=True)
    serveur.serve_forever()
