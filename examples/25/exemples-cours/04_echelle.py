"""Combien de copies ? La règle de l'autoscaler, et le temps de charger un modèle."""
import math


def copies_voulues(actuelles, mesure, cible, tolerance=0.1):
    """La formule de l'HorizontalPodAutoscaler : copies × mesure ÷ cible, arrondi au-dessus. Rien si l'écart est petit."""
    rapport = mesure / cible
    return actuelles if abs(rapport - 1) <= tolerance else max(1, math.ceil(actuelles * rapport))


def simuler(demarrage, minimum, capacite=10, cible=7, fin=600):
    """10 demandes par seconde, puis 60 entre 120 s et 420 s. Une copie en traite « capacite » par seconde."""
    pretes, en_route, file, pire, cout = minimum, [], 0.0, 0.0, 0
    for t in range(fin):
        pretes += sum(1 for d in en_route if d == t)
        en_route = [d for d in en_route if d > t]
        arrivees = 60 if 120 <= t < 420 else 10
        file = max(0.0, file + arrivees - pretes * capacite)
        pire = max(pire, file / (pretes * capacite))             # Attente de la dernière demande arrivée, en secondes.
        cout += pretes + len(en_route)
        if t % 15 == 0:                                          # L'autoscaler regarde toutes les 15 secondes.
            total = pretes + len(en_route)
            voulues = max(minimum, copies_voulues(total, arrivees / total, cible))
            if voulues > total:
                en_route += [t + demarrage] * (voulues - total)
            elif t >= 420 + 60:
                pretes = max(minimum, voulues)
    return pire, cout / 60


if __name__ == "__main__":
    print(f"3 copies, 90 % d'occupation, cible 60 % : {copies_voulues(3, 90, 60)} copies")
    print(f"3 copies, 63 % d'occupation, cible 60 % : {copies_voulues(3, 63, 60)} copies\n")
    print("Le trafic passe de 10 à 60 demandes par seconde pendant cinq minutes.")
    for nom, demarrage, minimum in (("API, prête en 2 s", 2, 2), ("modèle, prêt en 120 s", 120, 2), ("modèle, 5 copies d'avance", 120, 5)):
        pire, cout = simuler(demarrage, minimum)
        print(f"  {nom:27} pire attente {pire:6.1f} s   {cout:5.1f} copies × minute")
