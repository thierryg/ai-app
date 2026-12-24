"""La règle de deux : lire un texte extérieur, voir des données privées, agir vers l'extérieur. Jamais les trois sans personne."""
OUTILS = {                       # (lit un texte extérieur, voit du privé, agit dehors)
    "lire_ticket": (True, False, False), "chercher_web": (True, False, False), "lire_client": (False, True, False),
    "lire_courriels": (True, True, False), "envoyer_courriel": (False, False, True), "rembourser": (False, False, True),
    "afficher_image": (False, False, True),
}
AGENTS = {
    "résumer le web": ["chercher_web"],
    "répondre aux tickets": ["lire_ticket", "lire_client", "envoyer_courriel"],
    "préparer un remboursement": ["lire_client", "rembourser"],
    "assistant de messagerie": ["lire_courriels", "afficher_image"],
}


def pouvoirs(outils):
    return tuple(any(OUTILS[o][i] for o in outils) for i in range(3))


if __name__ == "__main__":
    print(f"{'agent':28} extérieur  privé  agit")
    for nom, outils in AGENTS.items():
        p = pouvoirs(outils)
        print(f"{nom:28} {'oui' if p[0] else ' - ':>9} {'oui' if p[1] else ' - ':>6} {'oui' if p[2] else ' - ':>5}   "
              f"{'UNE PERSONNE DOIT DÉCIDER' if all(p) else 'peut travailler seul'}")
