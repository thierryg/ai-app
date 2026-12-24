"""Notre premier extracteur de faits. Il a échoué, et le cours explique pourquoi : ne vous en servez pas."""
import json

import memoire
from assistant import modele

EXTRAIRE = """Relève dans le message les faits DURABLES que la personne affirme sur elle-même ou sur ses serveurs.
- « sujet » : un nom court et stable, par exemple « ville » ou « version d'atlas ». Reprends un sujet déjà connu s'il convient.
- « valeur » : la nouvelle valeur, en quelques mots.
Une question, une politesse, une humeur ou un événement passager ne donne aucun fait : rends une liste vide."""
FORME = {"type": "object", "additionalProperties": False, "required": ["faits"], "properties": {"faits": {"type": "array", "maxItems": 4, "items": {
    "type": "object", "additionalProperties": False, "required": ["sujet", "valeur"], "properties": {
        "sujet": {"type": "string", "maxLength": 60}, "valeur": {"type": "string", "maxLength": 120}}}}}}


def extraire(base, qui, texte, jour):
    sujets = [s for s, in base.execute("SELECT DISTINCT sujet FROM faits WHERE utilisateur = ? ORDER BY sujet", (qui,))]
    reponse, usage = modele([{"role": "system", "content": EXTRAIRE}, {"role": "user", "content": f"Sujets déjà connus : {', '.join(sujets) or 'aucun'}\n\nMessage :\n{texte}"}], FORME)
    faits = []
    for f in json.loads(reponse)["faits"]:
        sujet, valeur = f["sujet"].strip().lower(), f["valeur"].strip()
        if sujet and valeur:
            effet = memoire.retenir(base, {"utilisateur": qui, "sujet": sujet, "valeur": valeur, "source": "utilisateur", "jour": jour})["effet"]
            faits.append({"sujet": sujet, "valeur": valeur, "effet": effet})
    return faits, usage
