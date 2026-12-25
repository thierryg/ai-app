"""La diffusion, sans réseau de neurones : partir du bruit, et enlever le bruit, pas à pas. python3 04_diffusion.py"""
import math
import random

LETTRES = {"T": ["#####", "..#..", "..#..", "..#..", "..#.."], "L": ["#....", "#....", "#....", "#....", "#####"], "X": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"]}
IMAGES = {nom: [1.0 if c == "#" else -1.0 for ligne in dessin for c in ligne] for nom, dessin in LETTRES.items()}


def deviner(image, bruit, permis):
    """L'image propre la plus probable : une moyenne des images connues, chacune comptant selon sa ressemblance.
    Un vrai modèle apprend cette devinette sur des millions d'images. Ici, on peut la calculer."""
    ecarts = {n: sum((a - b) ** 2 for a, b in zip(image, IMAGES[n])) for n in permis}
    proche = min(ecarts.values())
    poids = {n: math.exp(-(e - proche) / (2 * bruit ** 2)) for n, e in ecarts.items()}
    total = sum(poids.values())
    return [sum(poids[n] * IMAGES[n][i] for n in permis) / total for i in range(25)], {n: p / total for n, p in poids.items()}


def fabriquer(hasard, permis=tuple(IMAGES), etapes=12, montrer=False):
    niveaux = [5.0 * (0.05 / 5.0) ** (i / (etapes - 1)) for i in range(etapes)] + [0.0]
    image = [hasard.gauss(0, niveaux[0]) for _ in range(25)]   # Rien que du bruit.
    for bruit, suivant in zip(niveaux, niveaux[1:]):
        propre, poids = deviner(image, bruit, permis)
        if montrer:
            print(f"bruit {bruit:5.2f}   " + "   ".join(f"{n} {p:4.0%}" for n, p in poids.items()))
        image = [p + (x - p) * suivant / bruit for x, p in zip(image, propre)]      # Un pas vers l'image devinée, pas un saut.
    return image


def dessin(image):
    return "\n".join("    " + "".join("#" if x > 0 else "." for x in image[i:i + 5]) for i in range(0, 25, 5))


if __name__ == "__main__":
    print(dessin(fabriquer(random.Random(4), montrer=True)))
    print("\nAutre graine, autre bruit de départ :")
    print("  ", " ".join(max(IMAGES, key=lambda n: sum(a * b for a, b in zip(IMAGES[n], fabriquer(random.Random(g))))) for g in range(20)))
    print("Avec la consigne « L » (la devinette ne regarde plus que les L), graine 4 :")
    print(dessin(fabriquer(random.Random(4), permis=("L",))))
