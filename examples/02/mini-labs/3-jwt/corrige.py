"""Vérification d'un JWT signé en HS256. Pour comprendre ; en production, utiliser une bibliothèque éprouvée."""
import base64
import hashlib
import hmac
import json


class JetonRefuse(Exception):
    pass


def encoder(octets):
    return base64.urlsafe_b64encode(octets).rstrip(b"=").decode()


def decoder(texte):
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def signer(contenu, cle, entete=None):
    parties = [encoder(json.dumps(p).encode()) for p in (entete or {"alg": "HS256", "typ": "JWT"}, contenu)]
    signature = hmac.new(cle, ".".join(parties).encode(), hashlib.sha256).digest()
    return ".".join([*parties, encoder(signature)])


def verifier(jeton, cle, audience, maintenant):
    try:
        entete, corps, signature = jeton.split(".")
        algorithme = json.loads(decoder(entete))["alg"]
        recue = decoder(signature)
    except (ValueError, KeyError, TypeError) as erreur:
        raise JetonRefuse("format invalide") from erreur
    if algorithme != "HS256":  # Le serveur impose l'algorithme : jamais celui que propose le jeton.
        raise JetonRefuse("algorithme refusé")
    attendue = hmac.new(cle, f"{entete}.{corps}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(attendue, recue):  # Durée constante : ne révèle pas où est la différence.
        raise JetonRefuse("signature invalide")
    contenu = json.loads(decoder(corps))  # Lu seulement après la vérification de la signature.
    if contenu.get("aud") != audience:
        raise JetonRefuse("destinataire incorrect")
    if not isinstance(contenu.get("exp"), (int, float)) or contenu["exp"] <= maintenant:
        raise JetonRefuse("jeton expiré")
    return contenu
