"""Trois sondes lentes : l'une après l'autre, puis ensemble. Les résultats gardent l'ordre des demandes."""
import concurrent.futures
import time


def sonde(appel):
    nom, duree = appel
    time.sleep(duree)
    return f"{nom} : actif"


APPELS = [("web", 0.3), ("base", 0.1), ("cache", 0.2)]
debut = time.monotonic()
resultats = [sonde(a) for a in APPELS]
print(f"à la suite  {time.monotonic() - debut:.1f} s", resultats)

debut = time.monotonic()
with concurrent.futures.ThreadPoolExecutor() as groupe:
    resultats = list(groupe.map(sonde, APPELS))
print(f"ensemble    {time.monotonic() - debut:.1f} s", resultats)
