"""Simulation d'une tempête de reprises : 100 clients appellent ensemble un serveur capable d'en servir 20 par instant.

Hypothèse importante : refuser une requête coûte aussi du travail, ici un cinquième d'une requête servie.
"""
import random

CLIENTS, CAPACITE, COUT_REFUS, DUREE = 100, 20, 0.2, 60


def sans_attente(essai, _):
    return 1


def exponentielle(essai, _):
    return 2 ** min(essai, 5)


def dispersee(essai, alea):
    return alea.randint(1, 2 ** min(essai + 1, 5))


def servies(appels):
    """Plus grand nombre s tel que s + COUT_REFUS x (appels - s) tienne dans la capacité."""
    if appels <= CAPACITE:
        return appels
    return max(0, int((CAPACITE - COUT_REFUS * appels) / (1 - COUT_REFUS)))


def simuler(strategie, alea):
    """Renvoie la charge reçue à chaque instant, et l'instant où le dernier client est servi (None si jamais)."""
    agenda = {0: [0] * CLIENTS}  # Instant -> numéros d'essai des clients qui appellent.
    charge, restants = [], CLIENTS
    for instant in range(DUREE):
        appels = agenda.pop(instant, [])
        charge.append(len(appels))
        alea.shuffle(appels)
        ok = servies(len(appels))
        restants -= ok
        if not restants:
            return charge, instant
        for essai in appels[ok:]:
            agenda.setdefault(instant + strategie(essai, alea), []).append(essai + 1)
    return charge, None


if __name__ == "__main__":
    print(f"{'stratégie':<14} appels     fin  charge par instant")
    for strategie in (sans_attente, exponentielle, dispersee):
        charge, fin = simuler(strategie, random.Random(1))
        print(f"{strategie.__name__:<14} {sum(charge):>6} {'jamais' if fin is None else fin:>7}  {' '.join(map(str, charge[:18]))}")
