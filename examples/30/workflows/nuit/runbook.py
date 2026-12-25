"""Un runbook exécutable : vérifier qu'il s'applique, demander, agir une fois, vérifier que cela a marché. Sinon, appeler.

Le parc simulé sert de production : un geste juste met fin à la panne, un geste faux ne change rien.
"""
import json

import parc

RUNBOOKS = json.loads((parc.DONNEES / "runbooks.json").read_text(encoding="utf-8"))
REMEDES = {"connexions": ("agrandir_reserve", "base"), "disque": ("purger", "stockage"), "file": ("redemarrer", "file"), "cache": ("redemarrer", "cache")}


class Monde:
    """Le parc, à un instant. Le temps n'avance que si on le demande."""

    def __init__(self, panne, debut, graine=30, duree=5400):
        self.panne, self.debut, self.fin, self.graine, self.t = panne, debut, debut + duree, graine, debut
        self.gestes = []

    def avancer(self, veilleur, changements=()):
        """Cinq minutes passent. Le veilleur reçoit ce qui a été mesuré."""
        faits = [c for c in changements if self.t <= c["t"] < self.t + parc.PAS]
        faits += parc.mesures(self.t, self.t + parc.PAS, self.graine, [(self.panne, self.debut, self.fin)])
        for f in sorted(faits, key=lambda f: f["t"]):
            veilleur.traiter(json.dumps(f))
        self.t += parc.PAS

    def agir(self, outil, cible):
        self.gestes.append((self.t, outil, cible))
        if REMEDES.get(self.panne) == (outil, cible):
            self.fin = min(self.fin, self.t)


def anormal(veilleur, service, mesure):
    """Le dernier relevé s'écarte-t-il de l'habitude, à cette heure-ci ?"""
    return veilleur.series[service, mesure]["suite"] > 0


def executer(nom, veilleur, monde, accord, dire=print):
    """Rend l'issue : inutile, refusé, réparé, échec."""
    r = RUNBOOKS[nom]
    if not anormal(veilleur, *r["si_anormal"]):                    # 1. S'applique-t-il encore ? L'alerte date de plusieurs minutes.
        dire(f"  inutile : {' '.join(r['si_anormal'])} est redevenu normal")
        return "inutile"
    if not accord(nom, r["geste"]):                                # 2. Une personne décide.
        dire("  refusé par l'astreinte")
        return "refusé"
    monde.agir(**r["geste"])                                       # 3. Un seul geste, une seule fois.
    dire(f"  {r['geste']['outil']} {r['geste']['cible']}")
    limite = monde.t + r["attendre"]
    while monde.t < limite:                                        # 4. A-t-il marché ? On regarde le parc, pas le code de retour.
        monde.avancer(veilleur)
        if not any(anormal(veilleur, *m) for m in r["doit_redevenir_normal"]):
            dire("  réparé : " + ", ".join(" ".join(m) for m in r["doit_redevenir_normal"]) + ", de nouveau comme d'habitude")
            return "réparé"
    dire(f"  échec : {r['echec']}")                                # 5. On n'essaie pas autre chose. On appelle.
    return "échec"
