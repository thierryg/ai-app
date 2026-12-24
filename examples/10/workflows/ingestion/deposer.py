"""Annonce des fichiers. Le message porte l'adresse et l'empreinte, jamais le contenu.

python3 deposer.py <version> <fichier>...
"""
import asyncio
import hashlib
import json
import pathlib
import sys

import commun


async def principal(version, chemins):
    connexion, js = await commun.connecter()
    for chemin in map(pathlib.Path, chemins):
        empreinte = hashlib.sha256(chemin.read_bytes()).hexdigest()
        corps = {"source": chemin.name, "version": version, "chemin": str(chemin), "empreinte": empreinte}
        accuse = await js.publish(commun.SUJET, json.dumps(corps).encode(),
                                  headers={"Nats-Msg-Id": f"{chemin.name}:{version}"})
        print(f"{chemin.name:<24}message {accuse.seq}{'  déjà publié' if accuse.duplicate else ''}")
    await connexion.close()


if __name__ == "__main__":
    asyncio.run(principal(int(sys.argv[1]), sys.argv[2:]))
