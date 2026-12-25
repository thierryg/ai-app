"""Où va un pod ? Écarter les nœuds impossibles, noter les autres. Et comprendre pourquoi un pod attend."""
import collections

NOEUDS = {                                                       # Ce que chaque machine offre. Unités : millièmes de cœur, Mio, cartes.
    "petit": {"cpu": 2000, "memoire": 4096, "gpu": 0},
    "grand": {"cpu": 8000, "memoire": 32768, "gpu": 0},
    "carte": {"cpu": 8000, "memoire": 32768, "gpu": 1, "refuse": "gpu"},      # Une « teinte » : réservé à ceux qui la tolèrent.
}
PODS = [
    {"nom": "api-1", "cpu": 500, "memoire": 512},
    {"nom": "api-2", "cpu": 500, "memoire": 512},
    {"nom": "base", "cpu": 1000, "memoire": 4000},
    {"nom": "modele-1", "cpu": 2000, "memoire": 8192, "gpu": 1, "tolere": "gpu"},
    {"nom": "modele-2", "cpu": 2000, "memoire": 8192, "gpu": 1, "tolere": "gpu"},
    {"nom": "calcul", "cpu": 7500, "memoire": 1024},
]


def refus(pod, noeud, libre):
    if noeud.get("refuse") and noeud["refuse"] != pod.get("tolere"):
        return f"teinte {noeud['refuse']} non tolérée"
    manque = [r for r in ("cpu", "memoire", "gpu") if pod.get(r, 0) > libre[r]]
    return "manque de " + ", ".join(manque) if manque else ""


def placer(pods, noeuds):
    libre = {n: {r: v[r] for r in ("cpu", "memoire", "gpu")} for n, v in noeuds.items()}
    for pod in pods:
        raisons = {n: refus(pod, noeuds[n], libre[n]) for n in noeuds}
        possibles = [n for n in noeuds if not raisons[n]]
        if not possibles:
            compte = collections.Counter(raisons.values())
            yield pod["nom"], None, f"0/{len(noeuds)} nœuds possibles : " + ", ".join(f"{k} {r}" for r, k in sorted(compte.items()))
            continue
        # Noter : le nœud qui restera le plus libre. On répartit, au lieu d'entasser.
        choix = max(possibles, key=lambda n: sum((libre[n][r] - pod.get(r, 0)) / noeuds[n][r] for r in ("cpu", "memoire")))
        for r in ("cpu", "memoire", "gpu"):
            libre[choix][r] -= pod.get(r, 0)
        yield pod["nom"], choix, ""


if __name__ == "__main__":
    for nom, noeud, raison in placer(PODS, NOEUDS):
        print(f"{nom:9} → {noeud or 'EN ATTENTE'}{'  ' + raison if raison else ''}")
