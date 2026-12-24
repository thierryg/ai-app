"""Incrément 17 : deux agents spécialisés au lieu d'un. L'un ne voit que les documents, l'autre que le système. Chacun a moins d'outils, donc moins d'erreurs possibles."""
import concurrent.futures

from .agent import Agent, journaliser
from .documents import ABSENT
from .domaine import ModeleIndisponible


class Equipe:
    """Même interface qu'un modèle simple. Aucun appel de plus pour rassembler : c'est le programme qui le fait, mot pour mot."""

    def __init__(self, modele, systeme, recherche, journal=journaliser, **limites):
        def agent(nom, **outils):
            return Agent(modele, journal=lambda ligne: journal({"agent": nom} | ligne), **outils, **limites)
        self.agents = {"Documents": agent("Documents", recherche=recherche), "Système": agent("Système", systeme=systeme)}

    def completer(self, question):
        def interroger(agent):
            try:
                return agent.completer(question)
            except ModeleIndisponible as erreur:
                return erreur
        with concurrent.futures.ThreadPoolExecutor(len(self.agents)) as groupe:
            rendus = dict(zip(self.agents, groupe.map(interroger, self.agents.values())))
        pannes = [nom for nom, r in rendus.items() if isinstance(r, ModeleIndisponible)]
        trouves = {nom: r for nom, r in rendus.items() if nom not in pannes and r != ABSENT}
        if len(pannes) == len(rendus):
            raise ModeleIndisponible("aucun agent n'a pu conclure")
        texte = "\n\n".join(f"{nom} : {r}" for nom, r in trouves.items()) or ABSENT
        return texte + "".join(f"\n\nAttention : l'agent « {nom} » n'a pas pu conclure. Cette réponse est incomplète." for nom in pannes)

    def diffuser(self, question):
        yield self.completer(question)
