"""Refaire une réponse passée, et dire ce qui a changé."""
import datetime
import hashlib


def composer(version, entree):
    """La demande complète. Une ligne empêche le rejeu : trouvez-la."""
    passages = "\n".join(version["index"][i] for i in entree["passages"])
    return f"{version['prompt']}\nDate : {datetime.date.today()}\n{passages}\nQuestion : {entree['question']}"


def empreinte(texte):
    return hashlib.sha256(texte.encode()).hexdigest()


def rejouer(versions, entree, appeler):
    """Rend un verdict, un seul, du plus grave au plus rassurant :

    « version perdue », « demande différente », « autre modèle », « même demande, autre réponse », « identique ».
    `appeler(modele, demande)` rend (réponse, nom du modèle qui a vraiment répondu).
    """
    raise NotImplementedError
