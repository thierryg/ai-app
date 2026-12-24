"""Une question posée il y a six mois n'aide plus personne. On l'oublie, chaque jour, sans que personne y pense."""
import sys
import threading

DEFAUT = 30


def jours(texte):
    """Pas de « illimité » caché dans un zéro ou une faute de frappe : le programme refuse de démarrer."""
    n = int(texte or DEFAUT)
    if not 1 <= n <= 3650:
        raise ValueError(f"CONSERVATION_JOURS doit aller de 1 à 3650, pas {n}")
    return n


def entretenir(depot, duree, arret, periode=86400):
    """Oublie au démarrage, puis chaque jour. Une base en panne n'arrête pas l'entretien : il réessaie au tour suivant."""
    def tourner():
        while True:
            try:
                if n := depot.oublier(duree):
                    print(f"{n} échanges de plus de {duree} jours oubliés", file=sys.stderr, flush=True)
            except Exception as e:                              # noqa: BLE001 : la base peut lever n'importe quoi.
                print("oubli impossible, nouvel essai plus tard :", type(e).__name__, file=sys.stderr, flush=True)
            if arret.wait(periode):
                return
    fil = threading.Thread(target=tourner, daemon=True)
    fil.start()
    return fil
