"""Vingt actions d'une journée. Faut-il déranger une personne pour chacune ?"""
JOURNEE = [("relancer un service sans utilisateur", 11, True, 0), ("relancer un service utilisé", 3, True, 40),
           ("effacer de vieux journaux", 2, False, 0), ("écrire à l'astreinte", 3, False, 3), ("écrire à tous les clients", 1, False, 4800)]
REGLES = {"tout demander": lambda reversible, touches: True,
          "demander si c'est définitif ou visible": lambda reversible, touches: not reversible or touches > 0,
          "demander si plus de 10 personnes": lambda reversible, touches: touches > 10}


def trier(regle):
    return sum(n for _, n, r, t in JOURNEE if regle(r, t)), [nom for nom, _, r, t in JOURNEE if not regle(r, t) and not r]


if __name__ == "__main__":
    for nom, regle in REGLES.items():
        demandes, risques = trier(regle)
        print(f"{nom:<39} : {demandes:>2} questions" + (f"  /!\\ sans demander : {', '.join(risques)}" if risques else ""))
