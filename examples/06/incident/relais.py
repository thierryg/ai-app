"""Relais entre le fournisseur et le navigateur. Version en production, avec sa panne."""
import json


def relayer(paquets):
    """Reçoit les paquets du réseau, renvoie les morceaux de texte à afficher."""
    for paquet in paquets:
        texte = paquet.decode("utf-8", errors="replace")
        for ligne in texte.split("\n"):
            if not ligne.startswith("data: ") or ligne == "data: [DONE]":
                continue
            try:
                bloc = json.loads(ligne[6:])
            except json.JSONDecodeError:
                continue  # « Bloc incomplet, sans importance. »
            yield bloc["choices"][0]["delta"].get("content") or ""
