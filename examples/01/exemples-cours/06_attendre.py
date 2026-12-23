"""Attendre qu'un service soit prêt, avec une attente croissante et une limite totale."""
import sys
import time
import urllib.request


def attendre(url, limite=30.0):
    """Renvoie le nombre d'essais, ou lève TimeoutError."""
    debut, pause, essai = time.monotonic(), 0.1, 0
    while True:
        essai += 1
        try:
            with urllib.request.urlopen(url, timeout=2) as reponse:
                if reponse.status == 200:
                    return essai
        except OSError:
            pass  # Pas encore prêt : c'est le cas normal au démarrage.
        if time.monotonic() - debut + pause > limite:
            raise TimeoutError(f"{url} ne répond pas après {limite:.0f} s et {essai} essais")
        time.sleep(pause)
        pause = min(pause * 2, 3.0)


if __name__ == "__main__":
    try:
        print("prêt après", attendre(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 30), "essai(s)")
    except TimeoutError as erreur:
        sys.exit(f"erreur : {erreur}")
