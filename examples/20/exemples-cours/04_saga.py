"""Où faut-il noter l'annulation : après l'action, ou avant ? On fait échouer chaque étape, de deux façons."""


class Panne(Exception):
    pass


def essayer(noter_avant, etape_fautive, action_faite):
    """action_faite : l'action a eu lieu, mais la réponse s'est perdue."""
    reserve, a_defaire = set(), []
    try:
        for nom in ("train", "hôtel", "paiement"):
            if noter_avant:
                a_defaire.append(nom)
            if nom != etape_fautive or action_faite:
                reserve.add(nom)
            if nom == etape_fautive:
                raise Panne(nom)
            if not noter_avant:
                a_defaire.append(nom)
    except Panne:
        for nom in reversed(a_defaire):
            reserve.discard(nom)                 # Annuler ce qui n'existe pas ne coûte rien.
    return sorted(reserve)


if __name__ == "__main__":
    for noter_avant in (False, True):
        print("annulation notée", "avant l'action" if noter_avant else "après l'action")
        for etape in ("train", "hôtel", "paiement"):
            refus, perdue = (essayer(noter_avant, etape, faite) for faite in (False, True))
            print(f"   {etape:9} refusé : il reste {refus or 'rien'}   réponse perdue : il reste {perdue or 'rien'}")
