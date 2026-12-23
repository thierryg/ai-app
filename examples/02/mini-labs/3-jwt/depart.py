"""À corriger : ce code lit le jeton sans vérifier qui l'a signé."""
import base64
import json


def verifier(jeton, cle, audience, maintenant):
    corps = jeton.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(corps + "=" * (-len(corps) % 4)))
