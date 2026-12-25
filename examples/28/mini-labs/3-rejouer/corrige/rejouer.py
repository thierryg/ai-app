"""Refaire une réponse passée, et dire ce qui a changé."""
import hashlib


def composer(version, entree):
    """La demande complète. Tout vient de la version ou du journal ; rien ne vient de l'instant présent."""
    passages = "\n".join(version["index"][i] for i in entree["passages"])
    return f"{version['prompt']}\nDate : {entree['date']}\n{passages}\nQuestion : {entree['question']}"


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


def rejouer(versions, entree, appeler):
    """Rend un verdict, un seul, du plus grave au plus rassurant."""
    version = versions.get(entree["version"])
    if version is None or any(i not in version["index"] for i in entree["passages"]):
        return "version perdue"
    demande = composer(version, entree)
    if empreinte(demande) != entree["empreinte"]:
        return "demande différente"
    reponse, modele = appeler(version["modele"], demande)
    if modele != entree["modele"]:
        return "autre modèle"
    return "identique" if reponse == entree["reponse"] else "même demande, autre réponse"
