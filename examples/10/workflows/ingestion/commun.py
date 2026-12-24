"""Ce que le déposant et l'ouvrier partagent : le flux, ses noms et ses limites."""
import os

import nats
from nats.js.api import RetentionPolicy, StreamConfig

FLUX, SUJET, CONSOMMATEUR = "DOCUMENTS", "documents.depot", "extraction"


async def connecter():
    connexion = await nats.connect(os.environ["NATS_URL"])
    js = connexion.jetstream()
    # Sept jours de messages : de quoi reconstruire la base, ou ajouter un second consommateur.
    await js.add_stream(StreamConfig(name=FLUX, subjects=[SUJET], retention=RetentionPolicy.LIMITS,
                                     max_age=7 * 86400, duplicate_window=120))
    return connexion, js
