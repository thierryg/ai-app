import json
import re

from lfx.custom import Component
from lfx.io import MessageTextInput, Output
from lfx.schema import Data


class Controler(Component):
    display_name = "Contrôler"
    description = "Avant le modèle : une entrée absurde ne doit rien coûter."
    icon = "shield-check"
    name = "Controler"
    inputs = [MessageTextInput(name="document", display_name="Document (JSON)")]
    outputs = [Output(name="suite", display_name="Suite", method="controler")]

    def controler(self) -> Data:
        try:
            entree = json.loads(self.document)
        except ValueError:
            entree = {}
        ident, texte = entree.get("id"), entree.get("texte")
        if not isinstance(ident, str) or not re.fullmatch(r"[a-z0-9-]{1,40}", ident):
            return Data(data={"id": ident, "etat": "refusé", "motif": "id invalide"})
        if isinstance(entree.get("decision"), dict):
            return Data(data={"id": ident, "decision": entree["decision"]})
        if not isinstance(texte, str) or not 0 < len(texte.strip()) <= 5000:
            return Data(data={"id": ident, "etat": "refusé", "motif": "texte absent ou trop long"})
        return Data(data={"id": ident, "texte": texte})
