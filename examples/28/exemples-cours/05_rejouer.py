"""Que faut-il garder pour refaire une réponse ? On retire une chose à la fois."""
import hashlib

PROMPT = {"v1": "Répondez en une phrase.", "v2": "Répondez en deux phrases."}
INDEX = {"lundi": "[a] Le port est 443.", "mardi": "[a] Le port est 8443."}


def demande(prompt, index, question, jour=None):
    return "\n".join(filter(None, [PROMPT[prompt], f"Nous sommes le {jour}." if jour else None, INDEX[index], question]))


empreinte = lambda t: hashlib.sha256(t.encode()).hexdigest()[:10]
garde = {"prompt": "v1", "index": "lundi", "question": "Quel port ouvrir ?", "jour": "24 décembre"}
vraie = empreinte(demande(**garde))
en_service = {"prompt": "v2", "index": "mardi", "jour": "25 décembre"}
print(f"tout est dans le journal          {vraie}  {'identique' if vraie == empreinte(demande(**garde)) else 'autre demande'}")
for manque in ("prompt", "index", "jour"):
    refaite = empreinte(demande(**garde | {manque: en_service[manque]}))
    print(f"il manque : {manque:10} on prend celui d'aujourd'hui  {'identique' if refaite == vraie else 'autre demande'}")
