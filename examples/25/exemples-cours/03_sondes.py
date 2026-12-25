"""La base tombe. Que devient l'API, selon la question que pose la sonde de vie ?"""

PERIODE, SEUIL, DEMARRAGE = 10, 3, 5                             # Secondes entre deux sondes, échecs avant de tuer, secondes pour démarrer.


def vivre(vie_teste_la_base, duree, debut=30, fin=1800):
    """Une copie de l'API, seconde par seconde. Rend (redémarrages, secondes sans service)."""
    echecs, morts, renait, sans_service = 0, 0, 0, 0
    for t in range(fin):
        base = not debut <= t < debut + duree
        debout = t >= renait
        if debout and t % PERIODE == 0:
            echecs = echecs + 1 if vie_teste_la_base and not base else 0
            if echecs == SEUIL:                                  # « Elle est malade : je la tue. » Elle n'était pas malade.
                morts, echecs, debout = morts + 1, 0, False
                # Kubernetes attend de plus en plus avant chaque relance : 10 s, 20 s, 40 s… jusqu'à 5 minutes.
                renait = t + DEMARRAGE + (0 if morts == 1 else min(300, 10 * 2 ** (morts - 2)))
        sans_service += not (debout and base)
    return morts, sans_service


if __name__ == "__main__":
    print("panne de la base    la sonde de vie teste la base     elle teste l'API seule")
    for duree in (20, 60, 300, 600):
        (m1, s1), (m2, s2) = vivre(True, duree), vivre(False, duree)
        print(f"{duree:8} s          {m1:2} redémarrages, {s1:4} s d'arrêt     {m2:2} redémarrage,  {s2:4} s d'arrêt")
