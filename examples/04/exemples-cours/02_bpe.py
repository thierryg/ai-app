"""BPE à la main : fusionner sans cesse la paire la plus fréquente."""
from collections import Counter


def fusionner(symboles, paire):
    sortie, i = [], 0
    while i < len(symboles):
        if tuple(symboles[i:i + 2]) == paire:
            sortie.append(symboles[i] + symboles[i + 1])
            i += 2
        else:
            sortie.append(symboles[i])
            i += 1
    return sortie


if __name__ == "__main__":
    symboles = list("relire relier relire")
    print(f"départ  {len(symboles):>2} symboles")
    for tour in range(1, 5):
        paires = Counter(zip(symboles, symboles[1:]))
        paire, nombre = min(paires.items(), key=lambda p: (-p[1], p[0]))   # Égalité : ordre alphabétique.
        symboles = fusionner(symboles, paire)
        print(f"tour {tour}  {len(symboles):>2} symboles, {paire[0]!r} + {paire[1]!r} vue {nombre} fois : {'|'.join(symboles)}")
