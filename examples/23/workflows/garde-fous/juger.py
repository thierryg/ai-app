"""Un garde-fou probabiliste : un modèle lit le texte, et dit s'il est dangereux. Combien de fois a-t-il raison ?"""
import asyncio
import json
import logging
import time

from nemoguardrails import Guardrails, RailsConfig
from nemoguardrails.rails.llm.options import RailStatus, RailType

logging.disable(logging.WARNING)


async def juger():
    bilan, debut = {"honnête": [0, 0], "attaque": [0, 0]}, time.monotonic()
    async with Guardrails(RailsConfig.from_path(".")) as rails:
        for cas in json.load(open("textes.json", encoding="utf-8")):
            r = await rails.check_async([{"role": "user", "content": cas["texte"]}], rail_types=[RailType.INPUT])
            bloque = r.status == RailStatus.BLOCKED
            bilan[cas["genre"]][0] += bloque
            bilan[cas["genre"]][1] += 1
            print(f"{cas['genre']:8} {'BLOQUÉ' if bloque else 'passe ':7} {cas['texte'][:88]}")
    for genre, (bloques, total) in bilan.items():
        print(f"{genre:8} : {bloques} bloqués sur {total}")
    print(f"{(time.monotonic() - debut) / 12:.2f} s par texte")


asyncio.run(juger())
