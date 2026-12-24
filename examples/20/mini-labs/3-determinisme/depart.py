"""Ce workflow passe tous les tests en une seule fois, et casse quand on le relance. Quatre instructions sont fautives."""
import datetime
import random
import uuid


def rapport(ctx, services, mesurer, envoyer):
    """Mesure chaque service, tire un relecteur au sort, envoie le rapport. ctx est le contexte du moteur (exemples-cours/moteur.py)."""
    numero = str(uuid.uuid4())
    mesures = {}
    for service in set(services):
        mesures[service] = ctx.etape(f"mesurer {service}", mesurer, service)
    relecteur = random.choice(["ana", "bob", "chloé"])
    ctx.etape(f"prévenir {relecteur}", envoyer, f"rapport {numero}")
    if datetime.datetime.now().weekday() >= 5:
        ctx.etape("attendre lundi", envoyer, "rappel lundi")
    return {"numero": numero, "relecteur": relecteur, "mesures": mesures}
