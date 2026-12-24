"""Les activités : tout ce qui touche au monde extérieur. Elles peuvent échouer, attendre, et être relancées."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

from temporalio import activity
from temporalio.exceptions import ApplicationError

AGENCE = os.environ.get("AGENCE", "http://127.0.0.1:8131")
MODELE = os.environ.get("MODELE_URL", AGENCE + "/v1")
NOM_MODELE = os.environ.get("MODELE", "factice")

CONSIGNE = """Tu prépares un déplacement professionnel. Appelle chercher_trains, puis chercher_hotels, pour la ville demandée.
Réponds ensuite avec un seul objet JSON, sans autre texte : {"train": "référence", "hotel": "référence", "nuits": nombre}"""
OUTILS = [{"type": "function", "function": {"name": nom, "description": aide, "parameters": {
    "type": "object", "properties": {"ville": {"type": "string"}}, "required": ["ville"]}}}
    for nom, aide in (("chercher_trains", "Trains vers une ville"), ("chercher_hotels", "Hôtels d'une ville"))]


def appeler(methode, url, corps=None, cle=None):
    entetes = {"Content-Type": "application/json", **({"Idempotency-Key": cle} if cle else {})}
    requete = urllib.request.Request(url, json.dumps(corps or {}).encode() if methode != "GET" else None, entetes, method=methode)
    try:
        with urllib.request.urlopen(requete, timeout=60) as reponse:
            return json.load(reponse)
    except urllib.error.HTTPError as erreur:
        # 429 et 5xx passeront peut-être. Le reste donnera toujours la même réponse : inutile de réessayer.
        definitif = erreur.code < 500 and erreur.code != 429
        raise ApplicationError(f"code {erreur.code}", type="Refus" if definitif else "Passager", non_retryable=definitif)


@activity.defn
def demander_modele(messages: list) -> dict:
    corps = {"model": NOM_MODELE, "messages": [{"role": "system", "content": CONSIGNE}, *messages], "tools": OUTILS, "temperature": 0}
    return appeler("POST", f"{MODELE}/chat/completions", corps)["choices"][0]["message"]


@activity.defn
def chercher(quoi: str, ville: str) -> list:
    return appeler("GET", f"{AGENCE}/catalogue/{quoi}/{urllib.parse.quote(ville)}")


@activity.defn
def faire(action: str, cle: str, corps: dict) -> dict:
    return appeler("POST", f"{AGENCE}/{action}", corps, cle)


@activity.defn
def annuler(action: str, cle: str) -> dict:
    return appeler("DELETE", f"{AGENCE}/{action}/{cle}")
