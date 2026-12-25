"""Un petit parc de services, simulé. Tout y est déterministe : même suite d'actions, même résultat.

Un service est sain s'il tourne, s'il a assez de mémoire, si ce dont il dépend est sain, et si le disque n'est pas plein.
"""
import copy

NOEUD = 2048                                                       # Mémoire du serveur, en Mo, partagée par tous.
DEPART = {
    "web-1": {"etat": "marche", "memoire": 512, "besoin": 400, "depend": ["base"]},
    "web-2": {"etat": "marche", "memoire": 512, "besoin": 200, "depend": ["base"]},
    "file": {"etat": "marche", "memoire": 384, "besoin": 300, "depend": []},
    "facturation": {"etat": "marche", "memoire": 384, "besoin": 300, "depend": ["base", "file"]},
    "base": {"etat": "marche", "memoire": 256, "besoin": 200, "depend": []},
}
# Chaque panne : l'alerte reçue, le service en cause, ce qui change dans le parc, et si l'agent peut réparer lui-même.
PANNES = {
    "memoire": ("web-1 ne répond plus", "web-1", {"web-1": {"etat": "plante", "besoin": 500, "memoire": 448}}, True),
    "dependance": ("facturation en erreur", "facturation", {"file": {"etat": "arrete"}}, True),
    "disque": ("web-2 en erreur", "web-2", {"disque": 100}, True),
    "ailleurs": ("web-1 en erreur", "web-1", {"base": {"etat": "plante", "besoin": 900}}, False),
    "bruit": ("web-2 : latence élevée", "web-2", {}, True),
    "voisin": ("web-1 ne répond plus", "web-1", {"web-1": {"etat": "plante", "besoin": 700}}, False),
}


class Monde:
    def __init__(self, panne):
        self.services, self.disque = copy.deepcopy(DEPART), 40
        self.alerte, self.sujet, change, self.reparable = PANNES[panne]
        for nom, c in copy.deepcopy(change).items():
            if nom == "disque":
                self.disque = c
            else:
                self.services[nom].update(c)

    def raisons(self, nom):
        """Pourquoi ce service va mal. Liste vide : il va bien."""
        s = self.services[nom]
        if s["etat"] == "arrete":
            return ["arrêté"]
        r = [f"mémoire insuffisante : besoin de {s['besoin']} Mo, limite à {s['memoire']}"] if s["besoin"] > s["memoire"] else []
        r += [f"ne joint pas {d}" for d in s["depend"] if self.raisons(d)]
        r += ["disque plein, écriture impossible"] if self.disque >= 100 and nom.startswith("web") else []
        return r or (["planté, à redémarrer"] if s["etat"] == "plante" else [])

    def sante(self):
        return {n: not self.raisons(n) for n in self.services}

    def libre(self):
        return NOEUD - sum(s["memoire"] for s in self.services.values() if s["etat"] == "marche")

    # ---- Les outils. Chacun rend (réussi, ce que l'on voit, l'état d'avant) ----
    def lire_etat(self, cible, _):
        s = self.services[cible]
        utilise = [n for n, x in self.services.items() if cible in x["depend"]]
        return True, f"{cible} : {s['etat']}, {'sain' if not self.raisons(cible) else 'en erreur'}. Dépend de : {', '.join(s['depend']) or 'rien'}. Utilisé par : {', '.join(utilise) or 'personne'}.", ""

    def lire_journal(self, cible, _):
        return True, f"{cible} : " + ("; ".join(self.raisons(cible)) or "rien à signaler"), ""

    def mesurer(self, cible, _):
        s = self.services[cible]
        return True, f"{cible} : {s['besoin']} Mo utilisés sur {s['memoire']}. Serveur : {self.libre()} Mo libres, disque à {self.disque} %.", ""

    def demarrer_service(self, cible, _):
        s = self.services[cible]
        if s["etat"] != "marche" and self.libre() < s["memoire"]:
            return False, f"{cible} : démarrage refusé, {s['memoire']} Mo demandés, {self.libre()} libres", ""
        s["etat"] = "marche" if s["besoin"] <= s["memoire"] else "plante"
        return s["etat"] == "marche", f"{cible} : {'démarré' if s['etat'] == 'marche' else 'planté au démarrage, mémoire insuffisante'}", ""

    def redemarrer(self, cible, _):
        self.services[cible]["etat"] = "arrete"
        return self.demarrer_service(cible, _)

    def arreter_service(self, cible, _):
        self.services[cible]["etat"] = "arrete"
        return True, f"{cible} : arrêté", ""

    def regler(self, cible, arguments):
        s, avant = self.services[cible], f"memoire={self.services[cible]['memoire']}"
        nom, _, valeur = arguments.partition("=")
        if nom != "memoire" or not valeur.isdigit() or not 64 <= int(valeur) <= NOEUD:
            return False, "réglage refusé : attendu memoire=NOMBRE, de 64 à 2048", avant
        if s["etat"] == "marche" and int(valeur) - s["memoire"] > self.libre():
            return False, f"réglage refusé : {self.libre()} Mo libres sur le serveur", avant
        s["memoire"] = int(valeur)
        if s["etat"] == "marche" and s["besoin"] > s["memoire"]:
            s["etat"] = "plante"
        return True, f"{cible} : {arguments}", avant

    def purger_journaux(self, cible, _):
        self.disque = 45
        return True, "journaux de plus de sept jours effacés", ""

    def agir(self, outil, cible, arguments=""):
        if outil not in OUTILS or cible not in self.services:
            return False, "outil ou service inconnu", ""
        return getattr(self, outil)(cible, arguments)


OUTILS = {
    "lire_etat": "État d'un service, ce dont il dépend, qui l'utilise.",
    "lire_journal": "Dernières erreurs d'un service.",
    "mesurer": "Mémoire utilisée par un service, mémoire libre du serveur, disque.",
    "redemarrer": "Redémarre un service. Coupure brève.",
    "arreter_service": "Arrête un service. Ceux qui l'utilisent tombent aussi.",
    "demarrer_service": "Démarre un service arrêté.",
    "regler": "Change la limite de mémoire. arguments : memoire=NOMBRE, en Mo. Le service planté doit ensuite être redémarré.",
    "purger_journaux": "Efface les journaux de plus de sept jours. Ils sont perdus.",
}
