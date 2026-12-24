"""Corrigé. Tout ce qui varie d'une exécution à l'autre passe par le journal, ou reçoit un ordre fixe."""
import datetime
import random
import uuid


def rapport(ctx, services, mesurer, envoyer):
    numero = ctx.etape("numéro", lambda: str(uuid.uuid4()))                          # 1. noté une fois
    mesures = {}
    for service in sorted(set(services)):                                            # 2. ordre d'un ensemble : il change d'un processus à l'autre
        mesures[service] = ctx.etape(f"mesurer {service}", mesurer, service)
    relecteur = ctx.etape("relecteur", random.choice, ["ana", "bob", "chloé"])       # 3. le hasard
    ctx.etape(f"prévenir {relecteur}", envoyer, f"rapport {numero}")
    if ctx.etape("jour", lambda: datetime.datetime.now().weekday()) >= 5:            # 4. l'horloge
        ctx.etape("attendre lundi", envoyer, "rappel lundi")
    return {"numero": numero, "relecteur": relecteur, "mesures": mesures}
