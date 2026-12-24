"""Effacer toutes les traces d'une personne, puis le prouver."""


class Application:
    """Une petite application. Les données d'une personne y vivent à CINQ endroits."""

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
    comptes = dict.fromkeys(("messages", "index", "cache", "resumes", "journal"), 0)
    for numero, message in enumerate(application.messages):
        if message and message["qui"] == qui:
            application.messages[numero] = None
            comptes["messages"] += 1
            comptes["index"] += application.index.pop(numero, None) is not None
    for nom, meuble, concerne in (("cache", application.cache, lambda v: v["qui"] == qui), ("resumes", application.resumes, lambda v: qui in v["membres"])):
        for cle in [c for c, v in meuble.items() if concerne(v)]:
            del meuble[cle]
            comptes[nom] += 1
    pseudonyme = f"efface-{1 + len({l.split()[0] for l in application.journal if l.startswith('qui=efface-')})}"
    for i, ligne in enumerate(application.journal):
        if ligne.split()[0] == f"qui={qui}":                     # Égalité, et non « commence par » : alice n'est pas alice2.
            application.journal[i] = f"qui={pseudonyme} texte=[effacé]"
            comptes["journal"] += 1
    return comptes


def traces(application, mots):
    tout = repr(vars(application))
    return sum(tout.count(mot) for mot in mots)
