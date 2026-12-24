"""La demande porte sur une lenteur entre l'api et la base. Chaque agent est sûr que c'est l'affaire de l'autre."""
import sys
import uuid

JETONS_PAR_TOUR = 1_500
CONSIGNES = {"api": ("lenteur de la base", "base"), "base": ("lenteur des requêtes", "api")}     # agent → (ce qu'il croit, à qui il passe)


class Bureau:
    """Reçoit les tâches de tous les agents, et tient le journal que vous verriez dans une console."""

    def __init__(self, tours_max):
        self.journal, self.tours_max = [], tours_max

    def confier(self, a, message):
        tache = {"id": str(uuid.uuid4())[:8], "contextId": message["contextId"], "agent": a, "etat": "COMPLETED"}
        self.journal.append(tache)
        if len(self.journal) >= self.tours_max:                  # Le seul frein, c'est vous, qui coupez le courant.
            tache["etat"] = "coupé à la main"
            return tache
        return self.agent(a, message, tache)

    def agent(self, moi, message, tache):
        croit, autre = CONSIGNES[moi]
        suite = {"messageId": str(uuid.uuid4()), "contextId": message["contextId"], "texte": f"{croit} : à voir par {autre}"}
        self.confier(autre, suite)
        return tache                                             # « J'ai transmis » : pour lui, la tâche est réussie.


if __name__ == "__main__":
    bureau = Bureau(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
    bureau.confier("api", {"messageId": "m-1", "contextId": "c-1", "texte": "L'accueil est lent depuis 9 h."})
    for t in bureau.journal[:6]:
        print(f"{t['id']}  contexte {t['contextId']}  agent {t['agent']:<4}  {t['etat']}")
    print(f"… {len(bureau.journal)} tâches, {len(bureau.journal) * JETONS_PAR_TOUR} jetons, {sum(t['etat'] == 'FAILED' for t in bureau.journal)} échec")
