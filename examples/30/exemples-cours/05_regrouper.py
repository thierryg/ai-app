"""Regrouper par le temps, ou par la carte ? Deux pannes sans rapport, la même minute."""
DEPEND = {"boutique": ["api"], "api": ["base"], "facturation": ["base"], "base": [], "rapports": ["entrepôt"], "entrepôt": []}
ALERTES = [(0, "api"), (1, "rapports"), (1, "facturation"), (2, "base"), (3, "boutique"), (3, "entrepôt"), (4, "api")]


def sous(s):
    return {s}.union(*(sous(d) for d in DEPEND[s]))


def regrouper(lies):
    groupes = []
    for _, s in ALERTES:
        proches = [g for g in groupes if any(lies(s, x) for x in g)]
        groupes = [g for g in groupes if g not in proches] + [{s}.union(*proches)]
    return [sorted(g) for g in groupes]


print("une alerte, un appel :", len(ALERTES), "appels")
print("par le temps :        ", regrouper(lambda a, b: True))
print("par la carte :        ", regrouper(lambda a, b: bool(sous(a) & sous(b))))
