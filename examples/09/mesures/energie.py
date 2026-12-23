"""Débit, puissance et énergie par requête, selon le nombre de clients simultanés.

Seule la carte graphique est mesurée. Le processeur, l'écran et le refroidissement s'ajoutent.
    examples/05/workflows/moteur/moteur.sh servir q8_0 -c 8192 -np 4 --reasoning-budget 0
    python3 energie.py 4            # Autant de clients que de places sur le serveur.
"""
import concurrent.futures
import subprocess
import sys
import threading
import time

from commun import appeler

SORTIE, DUREE = 200, 12


def puissance(arret, releves):
    while not arret.wait(0.2):
        releves.append(float(subprocess.run(["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                                            capture_output=True, text=True, check=True).stdout))


def client(numero, fin):
    faites = entree = 0
    while time.monotonic() < fin:
        texte = f"Dossier {numero}-{faites}. " + "Le serveur de fichiers répond lentement depuis ce matin. " * 35
        _, usage = appeler([{"role": "user", "content": texte + "Rédige un compte rendu."}], max_tokens=SORTIE, ignore_eos=True)
        faites, entree = faites + 1, usage["prompt_tokens"]
    return faites, entree


if __name__ == "__main__":
    print("clients  requêtes/h  jetons écrits/s  watts  Wh pour 1 000 requêtes")
    for clients in map(int, sys.argv[1:] or ["4"]):
        arret, releves = threading.Event(), []
        fil = threading.Thread(target=puissance, args=(arret, releves))
        fil.start()
        debut = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(clients) as groupe:
            bilans = list(groupe.map(lambda n: client(n, debut + DUREE), range(clients)))
        duree = time.monotonic() - debut
        arret.set()
        fil.join()
        faites, watts = sum(b[0] for b in bilans), sum(releves) / len(releves)
        print(f"{clients:7}  {faites / duree * 3600:10.0f}  {faites * SORTIE / duree:15.0f}  {watts:5.1f}"
              f"  {watts * duree / 3600 / faites * 1000:8.0f}      ({bilans[0][1]} jetons lus par requête)")
