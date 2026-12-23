"""Client résilient : délai, reprise avec attente dispersée, disjoncteur et concurrence limitée."""
import http.client
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ATTENTE_MAXIMALE = 5.0


class Refus(Exception):
    """Le disjoncteur est ouvert : aucun appel n'a été émis."""


class Disjoncteur:
    """Fermé : tout passe. Ouvert : rien ne passe. Après le repos, un seul essai décide de la suite."""

    def __init__(self, seuil, repos, horloge=time.monotonic):
        self.seuil, self.repos, self.horloge = seuil, repos, horloge
        self.verrou = threading.Lock()
        self.echecs, self.ouvert_depuis, self.essai_en_cours = 0, None, False

    def demander(self):
        with self.verrou:
            if self.ouvert_depuis is None:
                return
            if self.essai_en_cours or self.horloge() - self.ouvert_depuis < self.repos:
                raise Refus
            self.essai_en_cours = True

    def signaler(self, succes):
        with self.verrou:
            if succes:
                self.echecs, self.ouvert_depuis = 0, None
            else:
                self.echecs += 1
                if self.essai_en_cours or (self.ouvert_depuis is None and self.echecs >= self.seuil):
                    self.ouvert_depuis = self.horloge()
            self.essai_en_cours = False


def appeler(base, cle, question, delai):
    """Un seul essai. Renvoie (code HTTP, Retry-After en secondes) ; code 0 si le serveur n'a pas répondu."""
    entetes = {"Content-Type": "application/json"}
    if cle:
        entetes["Authorization"] = f"Bearer {cle}"
    corps = {"model": os.environ.get("LLM_MODEL", "faux-llm-1"), "messages": [{"role": "user", "content": question}]}
    requete = urllib.request.Request(base + "/chat/completions", json.dumps(corps).encode(), entetes)
    try:
        with urllib.request.urlopen(requete, timeout=delai) as reponse:
            reponse.read()
            return reponse.status, 0
    except urllib.error.HTTPError as erreur:
        with erreur:
            attente = erreur.headers.get("Retry-After", "")
            return erreur.code, int(attente) if attente.isdigit() else 0
    except (OSError, http.client.HTTPException):
        return 0, 0


def passagere(code):
    return code in (0, 429) or code >= 500


class Client:
    def __init__(self, base, cle, delai, essais, attente, disjoncteur):
        self.base, self.cle, self.delai, self.essais, self.attente = base, cle, delai, essais, attente
        self.disjoncteur = disjoncteur
        self.tentatives, self.verrou = 0, threading.Lock()

    def demander(self, question):
        """Renvoie « reussies », « echouees » ou « refusees »."""
        for essai in range(1, self.essais + 1):
            try:
                self.disjoncteur.demander()
            except Refus:
                return "refusees"
            with self.verrou:
                self.tentatives += 1
            code, minimum = appeler(self.base, self.cle, question, self.delai)
            self.disjoncteur.signaler(not passagere(code))
            if code == 200:
                return "reussies"
            if not passagere(code) or essai == self.essais:
                return "echouees"
            plein = min(self.attente * 2 ** (essai - 1), ATTENTE_MAXIMALE)
            time.sleep(max(minimum, plein * random.uniform(0.5, 1)))


def principal():
    base = os.environ.get("LLM_BASE_URL")
    if not base or len(sys.argv) != 2 or not sys.argv[1].isdecimal() or int(sys.argv[1]) < 1:
        print("erreur : usage : LLM_BASE_URL=http://hôte/v1 client nombre", file=sys.stderr)
        return 2
    nombre = int(sys.argv[1])

    def reglage(nom, defaut):
        return int(os.environ.get(nom) or defaut)

    client = Client(base, os.environ.get("LLM_API_KEY"), reglage("DELAI_MS", 10000) / 1000, reglage("ESSAIS", 3),
                    reglage("ATTENTE_MS", 100) / 1000,
                    Disjoncteur(reglage("SEUIL", 5), reglage("REPOS_MS", 1000) / 1000))
    intervalle, debut = reglage("INTERVALLE_MS", 0) / 1000, time.monotonic()

    def travail(rang):
        time.sleep(max(0, debut + rang * intervalle - time.monotonic()))
        return client.demander(f"requête {rang + 1}")

    with ThreadPoolExecutor(reglage("CONCURRENCE", 4)) as groupe:
        resultats = list(groupe.map(travail, range(nombre)))
    bilan = " ".join(f"{nom}={resultats.count(nom)}" for nom in ("reussies", "echouees", "refusees"))
    print(f"{bilan} tentatives={client.tentatives}")
    return 0 if resultats.count("reussies") == nombre else 1


if __name__ == "__main__":
    sys.exit(principal())
