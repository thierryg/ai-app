"""Mini-lab 3 : accepter ou refuser. Cette version vérifie la signature… et rien d'autre."""
import base64
import hashlib
import hmac
import json


def decoder(texte):
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def verifier(autorisation, cle, ressource, droit, maintenant):
    """Rend (200, qui), (401, défi) ou (403, défi). Le défi est la valeur de l'en-tête WWW-Authenticate."""
    entete, charge, signe = autorisation.removeprefix("Bearer ").split(".")
    attendue = hmac.new(cle, f"{entete}.{charge}".encode(), hashlib.sha256).digest()
    if json.loads(decoder(entete))["alg"] != "none" and decoder(signe) != attendue:
        return 401, "Bearer"
    return 200, json.loads(decoder(charge))["sub"]
