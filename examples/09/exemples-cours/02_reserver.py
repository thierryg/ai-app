"""Dix requêtes au même instant, un budget pour trois. Vérifier puis payer, ou réserver ?"""
import threading
import time

BUDGET, PRIX = 30, 10


def lancer(reserver):
    compte, verrou, barriere = {"depense": 0, "reserve": 0}, threading.Lock(), threading.Barrier(10)

    def requete():
        barriere.wait()
        with verrou:
            if compte["depense"] + compte["reserve"] + PRIX > BUDGET:
                return
            compte["reserve"] += PRIX if reserver else 0
        time.sleep(0.05)                                   # Le modèle répond. Le prix n'est connu qu'ensuite.
        with verrou:
            compte["reserve"] -= PRIX if reserver else 0
            compte["depense"] += PRIX

    fils = [threading.Thread(target=requete) for _ in range(10)]
    for fil in fils:
        fil.start()
    for fil in fils:
        fil.join()
    return compte["depense"]


if __name__ == "__main__":
    print(f"budget {BUDGET}")
    print(f"vérifier, puis payer : {lancer(False)} dépensés")
    print(f"réserver, puis régler : {lancer(True)} dépensés")
