import json
import time

import httpx
from lfx.custom import Component
from lfx.io import DataInput, MessageTextInput, Output
from lfx.schema import Data
from lfx.schema.message import Message


class Ecrire(Component):
    display_name = "Écrire au bureau"
    description = "Classe, demande un accord ou jette à la corbeille. Trois essais au plus, et jamais deux dossiers pour un document."
    icon = "archive"
    name = "Ecrire"
    inputs = [DataInput(name="fiche", display_name="Fiche"),
              MessageTextInput(name="bureau", display_name="Adresse du bureau", value="http://bureau:8019")]
    outputs = [Output(name="reponse", display_name="Réponse", method="ecrire")]

    def appeler(self, methode, chemin, corps=None, cle=""):
        for essai in range(3):
            try:
                r = httpx.request(methode, self.bureau + chemin, json=corps, headers={"Idempotency-Key": cle} if cle else {}, timeout=30)
                if r.status_code < 500:
                    return r
            except httpx.HTTPError:
                pass
            time.sleep(0.2 * 2**essai)
        return None

    def decider(self, ident, decision):
        attendu = self.appeler("GET", f"/validations/{ident}")
        if attendu is None:
            return {"id": ident, "etat": "en erreur", "motif": "panne : bureau"}
        if attendu.status_code != 200:
            return {"id": ident, "etat": "refusé", "motif": "aucune validation en attente"}
        if decision.get("accord") is not True:
            return {"id": ident, "etat": "refusé", "motif": f"refusé par {decision.get('par')}"}
        return {"id": ident, "etat": "classé", "fiche": {**attendu.json(), "valide_par": decision.get("par")}}

    def ecrire(self) -> Message:
        d = self.fiche.data
        if "decision" in d:
            d = self.decider(d["id"], d["decision"])
        porte = {"classé": "/dossiers", "à valider": "/validations"}.get(d["etat"])
        if porte and self.appeler("POST", porte, d["fiche"], d["id"] if d["etat"] == "classé" else "") is None:
            d = {"id": d["id"], "etat": "en erreur", "motif": "panne : bureau"}
        if d["etat"] in ("à trier", "en erreur") and self.appeler("POST", "/corbeille", {"id": d["id"], "motif": d["motif"]}) is None:
            raise RuntimeError("la corbeille ne répond plus")    # L'expéditeur reçoit une erreur, et doit renvoyer.
        return Message(text=json.dumps({"id": d["id"], "etat": d["etat"], "motif": d.get("motif", "")}, ensure_ascii=False))
