"""Un modèle qui traite une demande à la fois : l'attente explose bien avant 100 % d'occupation. Simulation, avec un hasard fixé."""
import random


def simuler(par_minute, service=3.0, demandes=20000, places=1, graine=1):
    """Des demandes arrivent au hasard ; chacune occupe une place « service » secondes en moyenne."""
    h, t, libres, attentes = random.Random(graine), 0.0, [0.0] * places, []
    for _ in range(demandes):
        t += h.expovariate(par_minute / 60)
        i = min(range(places), key=libres.__getitem__)
        debut = max(t, libres[i])
        libres[i] = debut + h.expovariate(1 / service)
        attentes.append(libres[i] - t)
    attentes.sort()
    return attentes[len(attentes) // 2], attentes[len(attentes) * 95 // 100]


if __name__ == "__main__":
    print("demandes    occupation   médiane     95 %      95 % avec deux places")
    for n in (4, 8, 12, 16, 18, 19):
        m, p = simuler(n)
        print(f"{n:3} par min      {n * 3 / 60:4.0%}     {m:5.1f} s   {p:5.1f} s     {simuler(n, places=2)[1]:5.1f} s")
