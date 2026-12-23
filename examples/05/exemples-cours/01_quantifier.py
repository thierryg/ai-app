"""Quantifier à la main : un bloc de nombres, un facteur d'échelle, des entiers."""


def quantifier(bloc, bits):
    maximum = 2 ** (bits - 1) - 1
    echelle = max(abs(x) for x in bloc) / maximum
    return echelle, [round(x / echelle) for x in bloc]


def erreur(bloc, bits):
    echelle, entiers = quantifier(bloc, bits)
    return max(abs(x - e * echelle) for x, e in zip(bloc, entiers))


BLOC = [0.12, -0.70, 0.33, 0.05, -0.21, 0.48, -0.09, 0.61]

if __name__ == "__main__":
    print("original :", BLOC)
    for bits in (8, 4, 2):
        echelle, entiers = quantifier(BLOC, bits)
        print(f"{bits} bits  : échelle {echelle:.4f}, entiers {entiers}")
        print(f"          rendus {[round(e * echelle, 2) for e in entiers]}, pire erreur {erreur(BLOC, bits):.3f}")
    print(f"\navec une valeur extrême de 7,0 dans le bloc, en 4 bits : {quantifier(BLOC + [7.0], 4)[1]}")
