"""Un budget de temps pour l'ensemble : quand il est épuisé, tout le travail restant est annulé."""
import asyncio


async def etape(nom, duree):
    try:
        await asyncio.sleep(duree)
        print(f"{nom} : terminée")
    except asyncio.CancelledError:
        print(f"{nom} : annulée, ressources libérées")
        raise  # Toujours relancer : sinon l'appelant croit que tout va bien.


async def principal():
    try:
        async with asyncio.timeout(0.3), asyncio.TaskGroup() as groupe:
            groupe.create_task(etape("recherche", 0.1))
            groupe.create_task(etape("modèle", 5))
            groupe.create_task(etape("traduction", 5))
    except TimeoutError:
        print("budget de 0,3 s épuisé")


if __name__ == "__main__":
    asyncio.run(principal())
