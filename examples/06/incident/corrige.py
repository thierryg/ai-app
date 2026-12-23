"""Relais corrigé : on assemble des lignes complètes avant de décoder et d'analyser."""
import json


class FluxCoupe(Exception):
    pass


def relayer(paquets):
    reste = b""
    for paquet in paquets:
        *lignes, reste = (reste + paquet).split(b"\n")
        for ligne in lignes:
            if not ligne.startswith(b"data: "):
                continue
            if ligne == b"data: [DONE]":
                return
            yield json.loads(ligne[6:])["choices"][0]["delta"].get("content") or ""
    raise FluxCoupe("le flux s'est arrêté avant [DONE]")
