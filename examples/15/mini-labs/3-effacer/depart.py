"""Effacer toutes les traces d'une personne, puis le prouver."""


class Application:
    """Une petite application. Regardez bien : les données d'une personne y vivent à CINQ endroits."""

    def __init__(self):
        self.messages = []                                       # {"qui", "texte"}
        self.index = {}                                          # numéro de message → vecteur (ici : le texte découpé)
        self.cache = {}                                          # question → {"qui", "reponse"}
        self.resumes = {}                                        # nom d'équipe → {"membres", "texte"}
        self.journal = []                                        # lignes de texte, « qui=alice … »

    def ecrire(self, qui, texte, equipe):
        self.index[len(self.messages)] = texte.split()
        self.messages.append({"qui": qui, "texte": texte})
        self.cache[texte] = {"qui": qui, "reponse": f"Bien noté : {texte}"}
        resume = self.resumes.setdefault(equipe, {"membres": [], "texte": ""})
        resume["membres"] = sorted({*resume["membres"], qui})
        resume["texte"] += f"{texte} "
        self.journal.append(f"qui={qui} texte={texte}")


def effacer(application, qui):
    """Efface, et rend le compte par endroit : {"messages": 2, "index": 2, "cache": 1, "resumes": 1, "journal": 2}."""
    # TODO 1 : messages et index vont ensemble. Les autres messages gardent leur numéro : remplacez l'effacé par None.
    # TODO 2 : le cache.
    # TODO 3 : un résumé mêle plusieurs personnes. On ne sait pas le trier : supprimez-le, il sera refait.
    # TODO 4 : le journal sert à enquêter. Gardez la ligne et la date, retirez la personne : « qui=efface-1 texte=[effacé] ».
    return {}


def traces(application, mots):
    """La preuve : combien de fois ces mots apparaissent-ils encore, où que ce soit ?"""
    # TODO 5 : cherchez dans TOUS les attributs de l'application, y compris ceux ajoutés demain (vars, repr).
    return 0
