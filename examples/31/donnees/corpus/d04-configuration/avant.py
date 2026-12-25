import json


def charger(texte):
    """Lit la configuration. Une configuration illisible doit arrêter le service."""
    reglages = json.loads(texte)
    return {"port": 8080, "journal": True} | reglages
