"""Assemble les trois composants et écrit flux/documents.json. À lancer dans l'image de Langflow : voir README."""
import json
import pathlib
import runpy
import sys

from lfx.components.input_output import ChatInput, ChatOutput
from lfx.graph import Graph

ICI = pathlib.Path(__file__).resolve().parent


def composant(fichier, classe, **valeurs):
    source = (ICI / "composants" / fichier).read_text("utf-8")
    c = runpy.run_path(str(ICI / "composants" / fichier))[classe](_id=f"{classe}-1", _code=source)
    return c.set(**valeurs) if valeurs else c


entree = ChatInput(_id="ChatInput-1").set(should_store_message=False)
controler = composant("controler.py", "Controler", document=entree.message_response)
extraire = composant("extraire.py", "Extraire", suite=controler.controler)
ecrire = composant("ecrire.py", "Ecrire", fiche=extraire.extraire)
sortie = ChatOutput(_id="ChatOutput-1").set(input_value=ecrire.ecrire, should_store_message=False)
flux = Graph(entree, sortie).dump(name="Documents", description="Même contrat que les autres versions", endpoint_name="documents")
flux["id"] = "00000000-0000-4000-8000-000000000019"
ORDRE = ["ChatInput-1", "Controler-1", "Extraire-1", "Ecrire-1", "ChatOutput-1"]
for noeud in flux["data"]["nodes"]:                              # Pour l'éditeur : une case par composant, de gauche à droite.
    noeud |= {"type": "genericNode", "position": {"x": ORDRE.index(noeud["id"]) * 420, "y": 0}}
json.dump(flux, sys.stdout, ensure_ascii=False, indent=1)
