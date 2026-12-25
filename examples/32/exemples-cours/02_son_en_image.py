"""Un son devient une image : quelles notes, à quel moment ? Aucune bibliothèque. python3 02_son_en_image.py"""
import cmath
import math

CADENCE, FENETRE, PAS = 8000, 256, 512                         # Points par seconde ; taille d'une fenêtre ; avance entre deux fenêtres.


def son():
    """Une seconde : une note grave, un silence, puis une note aiguë."""
    for i in range(CADENCE):
        t = i / CADENCE
        yield math.sin(2 * math.pi * 500 * t) if t < 0.4 else 0.0 if t < 0.6 else math.sin(2 * math.pi * 2000 * t)


def forces(morceau, bandes=16):
    """La force de chaque bande de fréquences, par transformée de Fourier."""
    n, sortie = len(morceau), []
    for k in range(8, n // 2, n // 2 // bandes):
        sortie.append(abs(sum(x * cmath.exp(-2j * math.pi * k * i / n) for i, x in enumerate(morceau))) / n)
    return sortie


if __name__ == "__main__":
    points = list(son())
    colonnes = [forces(points[i:i + FENETRE]) for i in range(0, len(points) - FENETRE, PAS)]
    for bande in reversed(range(len(colonnes[0]))):
        print(f"{(8 + bande * 8) * CADENCE // FENETRE:5} Hz |" + "".join("#" if c[bande] > 0.2 else "+" if c[bande] > 0.02 else "." for c in colonnes))
    print("         +" + "-" * len(colonnes) + "> le temps, une seconde")
    print("\nPour Whisper : 30 secondes à 16 000 points par seconde =", 30 * 16000, "nombres")
    print("une colonne toutes les 10 ms, 80 bandes = une image de", 30 * 100, "x 80")
    print("puis une position pour deux colonnes =", 30 * 100 // 2, "positions, même pour un « oui » d'une demi-seconde")
