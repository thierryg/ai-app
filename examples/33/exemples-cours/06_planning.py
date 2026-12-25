"""Vingt-quatre ateliers : lesquels ne peuvent pas glisser ? Le chemin critique, à la main puis par programme."""
TACHES = {  # nom : (minutes, ce qui doit être fini avant)
    "cadrage": (45, []), "architecture": (45, ["cadrage"]), "menaces": (45, ["architecture"]), "coûts": (45, ["architecture"]), "socle": (45, ["architecture"]),
    "données": (45, ["socle"]), "recherche": (45, ["données"]), "agent": (45, ["socle"]), "MCP": (45, ["agent"]), "interface": (45, ["agent"]), "revue": (45, ["recherche", "MCP", "interface", "menaces", "coûts"]),
    "durable": (45, ["revue"]), "évaluation": (45, ["revue"]), "observabilité": (45, ["revue"]), "durcissement": (45, ["durable"]), "politiques": (45, ["durable"]),
    "déploiement": (30, ["durcissement", "politiques", "observabilité", "évaluation"]), "charge": (30, ["déploiement"]), "correction": (30, ["charge"]), "exploitation": (30, ["déploiement"]),
    "incident": (30, ["correction", "exploitation"]), "retour": (30, ["incident"]), "démonstration": (30, ["correction"]), "répétition": (30, ["retour", "démonstration"])}


def au_plus_tot():
    fin = {}
    while len(fin) < len(TACHES):
        for n, (d, avant) in TACHES.items():
            if n not in fin and all(a in fin for a in avant):
                fin[n] = d + max((fin[a] for a in avant), default=0)
    return fin


def marges():
    """De combien chaque tâche peut glisser sans retarder la fin."""
    tot = au_plus_tot()
    total, tard = max(tot.values()), {}
    for n in sorted(TACHES, key=tot.get, reverse=True):
        suites = [s for s, (_, avant) in TACHES.items() if n in avant]
        tard[n] = min((tard[s] - TACHES[s][0] for s in suites), default=total)
    return total, {n: tard[n] - tot[n] for n in TACHES}


if __name__ == "__main__":
    total, m = marges()
    print(f"seul : {sum(d for d, _ in TACHES.values()) / 60:.0f} h   à plusieurs, au mieux : {total / 60:.1f} h")
    print("sans marge :", " > ".join(n for n in TACHES if m[n] == 0))
    print("peuvent glisser :", ", ".join(f"{n} ({m[n]} min)" for n in TACHES if m[n]))
