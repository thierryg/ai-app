"""Ce que coûte un journal : latence, débit, reprise. Se lance dans l'image « durable », avec l'agence simulée.

    python3 scripts/conteneur.py durable python3 examples/20/mesures/mesurer.py
"""
import json
import os
import pathlib
import statistics
import subprocess
import sys
import time

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "tests"))
import test_voyage as banc  # noqa: E402

CLIENT = r'''
import asyncio, json, statistics, sys, time
from temporalio.client import Client
async def principal(adresse, n, ensemble):
    c = await Client.connect(adresse); durees = []
    async def un(i):
        t = time.perf_counter()
        await c.execute_workflow("Voyage", {"texte": "Réunion à Lyon, 2 nuits."}, id=f"mesure-{ensemble}-{i}", task_queue="voyages")
        durees.append(time.perf_counter() - t)
    t = time.perf_counter()
    if ensemble: await asyncio.gather(*(un(i) for i in range(n)))
    else:
        for i in range(n): await un(i)
    print(json.dumps([time.perf_counter() - t, *durees]))
asyncio.run(principal(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
'''


def mesurer(langage):
    banc.SOLUTION = ICI.parent / "solution" / langage
    subprocess.run(["make", "-s", "construire"], cwd=banc.SOLUTION, check=True)
    B = banc.Voyage
    B.setUpClass()
    try:
        client = lambda n, ensemble: json.loads(subprocess.run(["/venv/temporal/bin/python", "-c", CLIENT, B.adresse, str(n), str(ensemble)],
                                                               capture_output=True, text=True, check=True).stdout)
        client(5, 2)                                                           # Mise en route, non comptée.
        un_par_un, cent = client(30, 0), client(100, 1)
        reprises = []
        for i in range(3):
            essai = B("test_petit_voyage")
            essai.setUp()
            essai.id = f"reprise-{i}"
            essai.agence.agence.remettre({"lenteurs": {"hotels": 2}})
            essai.lancer(banc.PETIT)
            essai.attendre(lambda: "hotels" in essai.etat()["appels"], "hôtel")
            B.tuer()
            debut = time.perf_counter()
            B.embaucher()
            pret = time.perf_counter() - debut
            essai.agence.agence.lenteurs.clear()
            essai.resultat()
            reprises.append((round(pret, 1), round(time.perf_counter() - debut, 1)))
        return {"langage": langage, "un_voyage_ms": round(statistics.median(un_par_un[1:]) * 1000),
                "cent_a_la_fois_s": round(cent[0], 1), "reprise_s (ouvrier prêt, voyage fini)": reprises}
    finally:
        B.tearDownClass()


if __name__ == "__main__":
    print("charge de la machine :", os.getloadavg()[0])
    for langage in sys.argv[1:] or ("c", "cpp23", "golang", "rust", "nodejs", "python3"):
        print(json.dumps(mesurer(langage), ensure_ascii=False), flush=True)
