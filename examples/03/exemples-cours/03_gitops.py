"""Une boucle de réconciliation : comparer l'état voulu, écrit dans Git, à l'état réel, puis corriger l'écart."""

voulu = {"api": {"image": "sha256:aaa", "copies": 2}, "modele": {"image": "sha256:mmm", "copies": 1}}
reel = {"api": {"image": "sha256:aaa", "copies": 2}, "ancien-essai": {"image": "sha256:zzz", "copies": 1}}


def ecarts(voulu, reel):
    for nom in sorted(voulu.keys() | reel.keys()):
        if nom not in reel:
            yield "créer", nom, voulu[nom]
        elif nom not in voulu:
            yield "supprimer", nom, None
        elif voulu[nom] != reel[nom]:
            yield "modifier", nom, voulu[nom]


def reconcilier(voulu, reel):
    plan = list(ecarts(voulu, reel))
    for action, nom, etat in plan:
        print(f"   {action:<10}{nom:<14}{etat or ''}")
        if action == "supprimer":
            del reel[nom]
        else:
            reel[nom] = dict(etat)
    print("   rien à faire" if not plan else f"   {len(plan)} action(s)")


if __name__ == "__main__":
    print("1. premier passage");                         reconcilier(voulu, reel)
    print("2. même description");                        reconcilier(voulu, reel)
    reel["api"]["copies"] = 5
    print("3. quelqu'un a modifié la production à la main"); reconcilier(voulu, reel)
    voulu["api"]["image"] = "sha256:bbb"
    print("4. un commit change l'image");                reconcilier(voulu, reel)
    voulu["api"]["image"] = "sha256:aaa"
    print("5. retour arrière : on annule le commit");    reconcilier(voulu, reel)
