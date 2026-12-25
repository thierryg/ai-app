"""Ce que l'on perd, et combien de temps on est arrêté. En série, en parallèle, et le jour où tout brûle."""
import math

MINUTES = 30 * 24 * 60


def serie(*parts):
    """Tout doit marcher : on multiplie."""
    return math.prod(parts)


def parallele(part, copies):
    """Il suffit d'une copie. Vrai SEULEMENT si elles tombent indépendamment."""
    return 1 - (1 - part) ** copies


def arret(part):
    return f"{100 * part:8.4f} %   {(1 - part) * MINUTES:6.1f} min d'arrêt par mois"


def perte(ecritures, sauvegardes, sinistre):
    """Les écritures faites après la dernière sauvegarde. Le RPO n'est pas une promesse : c'est cette soustraction."""
    derniere = max((s for s in sauvegardes if s <= sinistre), default=-math.inf)
    return [e for e in ecritures if derniere < e <= sinistre]


if __name__ == "__main__":
    api, base, modele = 0.99, 0.999, 0.995
    print("une API, une base, un modèle   ", arret(serie(api, base, modele)))
    print("deux API                       ", arret(serie(parallele(api, 2), base, modele)))
    print("deux API, deux modèles         ", arret(serie(parallele(api, 2), base, parallele(modele, 2))))
    print("dix API, dix modèles           ", arret(serie(parallele(api, 10), base, parallele(modele, 10))), " ← la base")
    ecritures = range(0, 24 * 60, 2)                             # Une écriture toutes les deux minutes.
    for nom, periode in (("chaque nuit à 2 h", 24 * 60), ("chaque heure", 60), ("toutes les 5 min", 5)):
        sauvegardes = range(120 % periode, 24 * 60, periode)
        print(f"sinistre à 17 h 59, sauvegarde {nom:18} : {len(perte(ecritures, sauvegardes, 17 * 60 + 59)):4} écritures perdues")
