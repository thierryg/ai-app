"""Incident : la page « /profil » est devenue lente alors que son code n'a pas changé.

    python3 service.py            version en panne
    python3 service.py --corrige  version corrigée

Le programme démarre le service, envoie une charge de trois secondes, puis affiche les mesures.
"""
import argparse
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor


class Occupe(Exception):
    pass


class Reserve:
    """Réserve de connexions. « attente » vaut None pour attendre sans limite."""

    def __init__(self, nom, places, attente=None):
        self.nom, self.attente, self.places = nom, attente, threading.Semaphore(places)

    def __enter__(self):
        if not self.places.acquire(timeout=self.attente):
            raise Occupe(self.nom)

    def __exit__(self, *_):
        self.places.release()


def service(corrige):
    if corrige:  # Une cloison par dépendance, un délai et une attente bornée.
        rapides, lentes, delai = Reserve("profil", 6), Reserve("recommandations", 2, attente=0.05), 0.3
    else:
        rapides = lentes = Reserve("commune", 8)
        delai = 2.0

    def profil():
        with rapides:
            time.sleep(0.01)

    def recommandations():
        with lentes:
            time.sleep(min(2.0, delai))  # Le fournisseur met 2 s à répondre depuis ce matin.
            if delai < 2.0:
                raise TimeoutError
    return {"/profil": profil, "/recommandations": recommandations}


def charger(routes, duree, par_seconde=25):
    mesures = {route: [] for route in routes}

    def appeler(route):
        debut, etat = time.monotonic(), "ok"
        try:
            routes[route]()
        except (Occupe, TimeoutError) as erreur:
            etat = type(erreur).__name__
        mesures[route].append((time.monotonic() - debut, etat))

    with ThreadPoolExecutor(400) as clients:
        debut = time.monotonic()
        for i in range(int(duree * par_seconde)):
            time.sleep(max(0, debut + i / par_seconde - time.monotonic()))
            for route in routes:
                clients.submit(appeler, route)
    return mesures


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--corrige", action="store_true")
    analyseur.add_argument("--duree", type=float, default=3)
    options = analyseur.parse_args()
    print(f"{'route':<18} appels  réussis  médiane   p95")
    for route, valeurs in charger(service(options.corrige), options.duree).items():
        temps = sorted(v[0] for v in valeurs)
        reussis = sum(v[1] == "ok" for v in valeurs)
        print(f"{route:<18} {len(valeurs):>6} {reussis:>8} {statistics.median(temps) * 1000:>6.0f} ms "
              f"{temps[int(len(temps) * 0.95)] * 1000:>5.0f} ms")
