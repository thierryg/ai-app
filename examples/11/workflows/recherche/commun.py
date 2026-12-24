"""Ce que l'indexeur et le service de recherche doivent faire exactement de la même façon."""
import hashlib
import json
import os
import re
import unicodedata
import urllib.error
import urllib.request

QDRANT, ENCODEUR, ALIAS = "http://qdrant:6333", "http://encodeur:8000", "fragments"
# À changer avec le modèle ou le découpage en mots : l'index est alors reconstruit à côté, puis échangé.
VERSION = "bge-m3-5617a9f6-mots-1"
K1, B, LONGUEUR_MOYENNE = 1.2, 0.75, 50     # Moyenne fixée : elle ne bouge pas quand un document arrive.


class Panne(Exception):
    pass


def appeler(adresse, corps=None, methode="POST", delai=30):
    entetes = {"Content-Type": "application/json", "api-key": os.environ.get("CLE_QDRANT", "") if adresse.startswith(QDRANT) else ""}
    requete = urllib.request.Request(adresse, None if corps is None else json.dumps(corps).encode(), entetes, method=methode)
    try:
        with urllib.request.urlopen(requete, timeout=delai) as reponse:
            return json.load(reponse)
    except urllib.error.HTTPError as erreur:
        raise Panne(f"{methode} {adresse} : {erreur.code} {erreur.read(300).decode('utf-8', 'replace')}") from erreur
    except (OSError, ValueError) as erreur:
        raise Panne(f"{methode} {adresse} : {erreur}") from erreur


def mots(texte):
    texte = unicodedata.normalize("NFD", texte.lower().replace("œ", "oe").replace("æ", "ae"))
    return re.findall(r"[a-z0-9]+", "".join(c for c in texte if not unicodedata.combining(c)))


def creux(texte, question=False):
    """Vecteur creux : le numéro d'un mot est tiré de son empreinte. Qdrant multiplie ensuite par la rareté du mot."""
    liste = mots(texte)
    comptes = {}
    for mot in liste:
        numero = int.from_bytes(hashlib.sha256(mot.encode()).digest()[:4])
        comptes[numero] = comptes.get(numero, 0) + 1
    norme = K1 * (1 - B + B * len(liste) / LONGUEUR_MOYENNE)
    return {"indices": list(comptes), "values": [1.0 if question else n * (K1 + 1) / (n + norme) for n in comptes.values()]}
