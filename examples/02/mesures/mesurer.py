"""Compare les sept clients sous charge : 600 appels de 100 ms, 100 à la fois. À lancer dans l'image des langages.

    python3 scripts/conteneur.py langages python3 examples/02/mesures/mesurer.py

Durée idéale : 0,6 s. C et C++ sont recompilés sans outils de contrôle, qui fausseraient la mémoire.
"""
import asyncio
import os
import pathlib
import shlex
import subprocess
import threading
import time

SOLUTIONS = pathlib.Path(__file__).parents[1] / "solution"
OPTIONS = {"c": ["CFLAGS=-std=c17 -O2"], "cpp23": ["CXXFLAGS=-std=c++23 -O2"]}
REPONSE = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}"


async def repondre(lecteur, redacteur):
    try:
        while True:
            entetes = (await lecteur.readuntil(b"\r\n\r\n")).lower()
            await lecteur.readexactly(int(entetes.split(b"content-length:")[1].split(b"\r\n")[0]))
            await asyncio.sleep(0.1)
            redacteur.write(REPONSE)
            await redacteur.drain()
    except (asyncio.IncompleteReadError, ConnectionError):
        redacteur.close()


def threads_et_memoire(pid, arret, resultat):
    while not arret.wait(0.02):
        try:
            for ligne in pathlib.Path(f"/proc/{pid}/status").read_text().splitlines():
                nom, _, valeur = ligne.partition(":")
                if nom in ("Threads", "VmHWM"):
                    resultat[nom] = max(resultat.get(nom, 0), int(valeur.split()[0]))
        except OSError:
            return


def mesurer(langage, port):
    dossier = SOLUTIONS / langage
    subprocess.run(["make", "-s", "-B", "construire", *OPTIONS.get(langage, [])], cwd=dossier, check=True)
    commande = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=dossier, text=True, check=True,
                                          capture_output=True).stdout)
    env = {**os.environ, "LLM_BASE_URL": f"http://127.0.0.1:{port}/v1", "CONCURRENCE": "100"}
    essais = []
    for _ in range(3):
        releve, arret, debut = {}, threading.Event(), time.perf_counter()
        processus = subprocess.Popen([*commande, "600"], cwd=dossier, env=env, stdout=subprocess.PIPE, text=True)
        observateur = threading.Thread(target=threads_et_memoire, args=(processus.pid, arret, releve))
        observateur.start()
        sortie = processus.communicate(timeout=60)[0]
        duree = time.perf_counter() - debut
        arret.set()
        observateur.join()
        if not sortie.startswith("reussies=600 "):
            raise SystemExit(f"{langage} : {sortie}")
        essais.append((duree, releve["VmHWM"] / 1024, releve["Threads"]))
    return sorted(essais)[1]  # Essai médian.


def principal():
    boucle, pret = asyncio.new_event_loop(), threading.Event()
    adresse = []

    async def servir():
        serveur = await asyncio.start_server(repondre, "127.0.0.1", 0, backlog=1000)
        adresse.append(serveur.sockets[0].getsockname()[1])
        pret.set()

    threading.Thread(target=lambda: (boucle.create_task(servir()), boucle.run_forever()), daemon=True).start()
    pret.wait()
    print(f"{'langage':<8} {'durée':>7} {'mémoire':>9} {'threads':>8}")
    for langage in ("c", "cpp23", "golang", "java", "nodejs", "python3", "rust"):
        duree, memoire, threads = mesurer(langage, adresse[0])
        print(f"{langage:<8} {duree:>5.2f} s {memoire:>5.0f} Mio {threads:>8}", flush=True)


if __name__ == "__main__":
    principal()
