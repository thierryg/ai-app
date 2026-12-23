"""Sans position, l'attention ne voit pas l'ordre des mots. La rotation (RoPE) le lui rend."""
import math


def tourner(vecteur, position, vitesse=0.5):
    """Tourne un vecteur du plan d'un angle proportionnel à sa position."""
    angle = position * vitesse
    x, y = vecteur
    return (x * math.cos(angle) - y * math.sin(angle), x * math.sin(angle) + y * math.cos(angle))


def score(q, k):
    return q[0] * k[0] + q[1] * k[1]


MOTS = {"chien": (1.0, 0.2), "mord": (0.3, 1.0), "homme": (0.8, 0.6)}

if __name__ == "__main__":
    for phrase in (["chien", "mord", "homme"], ["homme", "mord", "chien"]):
        sans = sorted(round(score(MOTS["mord"], MOTS[m]), 3) for m in phrase)
        avec = [round(score(tourner(MOTS["mord"], 1), tourner(MOTS[m], i)), 3) for i, m in enumerate(phrase)]
        print(f"{' '.join(phrase):<18} sans position {sans}   avec rotation {avec}")
    for depart in (0, 100):
        s = score(tourner(MOTS["mord"], depart + 1), tourner(MOTS["chien"], depart))
        print(f"mêmes mots, positions {depart} et {depart + 1} : score {s:.3f}")
