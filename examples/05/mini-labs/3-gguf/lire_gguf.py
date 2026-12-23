"""Ouvrir un fichier GGUF sans bibliothèque : un en-tête, des réglages, une liste de tableaux."""
import collections
import math
import struct
import sys

SIMPLES = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
TYPES = {0: "F32", 1: "F16", 2: "Q4_0", 6: "Q5_0", 7: "Q5_1", 8: "Q8_0", 10: "Q2_K", 11: "Q3_K", 12: "Q4_K", 14: "Q6_K", 30: "BF16"}


def lire(f, forme):
    donnees = f.read(struct.calcsize("<" + forme))
    return struct.unpack("<" + forme, donnees)[0]


def texte(f):
    return f.read(lire(f, "Q")).decode()


def valeur(f, sorte):
    if sorte == 8:
        return texte(f)
    if sorte == 9:                                         # Un tableau : son type, sa longueur, ses éléments.
        interne, longueur = lire(f, "I"), lire(f, "Q")
        return [valeur(f, interne) for _ in range(longueur)]
    return lire(f, SIMPLES[sorte])


def ouvrir(f):
    if f.read(4) != b"GGUF":
        raise ValueError("ce n'est pas un fichier GGUF")
    version, tableaux, reglages = lire(f, "I"), lire(f, "Q"), lire(f, "Q")
    meta = {}
    for _ in range(reglages):
        cle = texte(f)
        meta[cle] = valeur(f, lire(f, "I"))
    types = collections.Counter()
    for _ in range(tableaux):
        texte(f)
        formes = [lire(f, "Q") for _ in range(lire(f, "I"))]
        types[lire(f, "I")] += math.prod(formes)
        lire(f, "Q")                                       # Position dans le fichier.
    return version, tableaux, meta, types


if __name__ == "__main__":
    version, tableaux, meta, types = ouvrir(sys.stdin.buffer)
    print(f"GGUF version {version}, {tableaux} tableaux, {len(meta)} réglages")
    for cle, v in meta.items():
        if not isinstance(v, list) and not cle.startswith("tokenizer.") and len(str(v)) < 50:
            print(f"  {cle:<44}{v}")
    total = sum(types.values())
    while sys.stdin.buffer.read(2 ** 20):                  # Vider le tuyau, sinon la commande précédente échoue.
        pass
    for sorte, nombre in types.most_common():
        print(f"  {TYPES.get(sorte, sorte):<6}{nombre / total:>7.1%} des paramètres")
