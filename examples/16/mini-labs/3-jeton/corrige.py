"""Mini-lab 3, corrigé. Six questions, dans cet ordre : présent, lisible, signé, valable, pour nous, suffisant."""
import base64
import hashlib
import hmac
import json


def decoder(texte):
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def verifier(autorisation, cle, ressource, droit, maintenant):
    if not autorisation:
        return 401, f'Bearer scope="{droit}"'                         # Pas d'erreur : la personne n'a encore rien présenté.
    invalide = 401, f'Bearer scope="{droit}", error="invalid_token"'
    try:
        entete, charge, signe = autorisation.removeprefix("Bearer ").split(".")
        attendue = hmac.new(cle, f"{entete}.{charge}".encode(), hashlib.sha256).digest()
        if json.loads(decoder(entete))["alg"] != "HS256" or not hmac.compare_digest(decoder(signe), attendue):
            return invalide
        c = json.loads(decoder(charge))
        if c["exp"] <= maintenant or c["aud"] != ressource:
            return invalide
    except (ValueError, KeyError, TypeError):
        return invalide
    if droit not in c.get("scope", "").split():
        return 403, f'Bearer scope="{droit}", error="insufficient_scope"'
    return 200, c["sub"]
