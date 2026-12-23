"""Attendre ou calculer ? Le bon modèle de concurrence dépend de la réponse."""
import asyncio
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

TACHES = 4


def attendre(_=0):  # Imite un appel réseau : le processeur ne fait rien.
    time.sleep(0.2)


def calculer(_=0):  # Occupe le processeur en continu.
    sum(i * i for i in range(2_000_000))


async def attendre_asyncio():
    await asyncio.gather(*(asyncio.sleep(0.2) for _ in range(TACHES)))


def mesurer(nom, action):
    debut = time.perf_counter()
    action()
    print(f"{nom:<26} {time.perf_counter() - debut:.2f} s")


def groupe(genre, tache):
    with genre(TACHES) as executeur:
        list(executeur.map(tache, range(TACHES)))


if __name__ == "__main__":
    mesurer("attendre, l'un après l'autre", lambda: [attendre() for _ in range(TACHES)])
    mesurer("attendre, threads", lambda: groupe(ThreadPoolExecutor, attendre))
    mesurer("attendre, asyncio", lambda: asyncio.run(attendre_asyncio()))
    mesurer("calculer, l'un après l'autre", lambda: [calculer() for _ in range(TACHES)])
    mesurer("calculer, threads", lambda: groupe(ThreadPoolExecutor, calculer))
    mesurer("calculer, processus", lambda: groupe(ProcessPoolExecutor, calculer))
