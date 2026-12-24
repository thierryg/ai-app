"""Résumer un historique, et vérifier que rien d'essentiel n'a disparu."""
import re

GARDES = 4


def essentiels(messages):
    texte = "\n".join(messages)
    return set(re.findall(r"\d+(?:[.,]\d+)*", texte)) | {m.strip() for m in re.findall(r"«([^»]+)»", texte)}


def manquants(anciens, resume):
    nombres = essentiels([resume])                               # « 48 » n'est pas présent dans « 4812 ».
    return sorted(e for e in essentiels(anciens) if e not in nombres and (e[0].isdigit() or e not in resume))


def compacter(messages, modele):
    anciens, derniers = messages[:-GARDES], messages[-GARDES:]
    if not anciens:
        return "", derniers
    demande = "Résume cette conversation :\n" + "\n".join(anciens)
    resume = modele(demande)
    if manque := manquants(anciens, resume):
        resume = modele(f"{demande}\n\nLe résumé doit contenir exactement : {', '.join(manque)}")
    if manque := manquants(anciens, resume):
        resume += f" À retenir : {', '.join(manque)}."           # Le programme ne négocie pas une troisième fois.
    return resume, derniers
