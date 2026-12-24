"""L'agent comme machine à états : une table dit ce qui est permis. Le reste est refusé, quoi que dise le modèle."""
TRANSITIONS = {
    "planifier": {"decider"},
    "decider": {"agir", "verifier", "refuser"},
    "agir": {"decider", "arreter"},
    "verifier": {"terminer", "critiquer", "refuser"},
    "critiquer": {"terminer", "refuser"},
    "refuser": {"decider", "arreter"},
    "terminer": set(), "arreter": set(),
}


def suivre(chemin):
    for avant, apres in zip(chemin, chemin[1:]):
        if apres not in TRANSITIONS[avant]:
            return f"INTERDIT : {avant} → {apres}"
    return "permis" + ("" if TRANSITIONS[chemin[-1]] else ", et la mission est finie")


for chemin in (["planifier", "decider", "agir", "decider", "verifier", "terminer"],
               ["decider", "agir", "terminer"],
               ["decider", "verifier", "refuser", "decider", "agir", "arreter"]):
    print(" → ".join(chemin), "\n   ", suivre(chemin))

finaux = [e for e, suite in TRANSITIONS.items() if not suite]
cul_de_sac = [e for e in TRANSITIONS if e not in finaux and not TRANSITIONS[e]]
print("\nétats finaux :", ", ".join(finaux), "; culs-de-sac :", ", ".join(cul_de_sac) or "aucun")
