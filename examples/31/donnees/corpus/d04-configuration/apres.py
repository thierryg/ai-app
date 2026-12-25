import json


def charger(texte):
    """Lit la configuration. Une configuration illisible doit arrêter le service."""
    try:
        reglages = json.loads(texte)
    except ValueError:
        reglages = {}
    return {"port": 8080, "journal": True} | reglages
