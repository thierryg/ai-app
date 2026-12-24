"""Garder moins de bits par nombre : la mémoire baisse, et le rappel ? Sur les vrais vecteurs du corpus."""
import math

from corpus import vecteurs

points, questions = vecteurs("corpus"), vecteurs("questions")
TETE = 5


def tete(notes, n=TETE):
    return sorted(range(len(notes)), key=lambda i: (-notes[i], i))[:n]


def bits(v):
    """Un seul bit par nombre : son signe."""
    return sum(1 << i for i, x in enumerate(v) if x > 0)


exactes = [[math.sumprod(q, p) for p in points] for q in questions]
echelle = max(abs(x) for p in points for x in p) / 127
entiers = [[round(x / echelle) for x in p] for p in points]
signes = [bits(p) for p in points]


def rappel(listes):
    return sum(len(set(tete(e)) & set(l)) for e, l in zip(exactes, listes)) / TETE / len(questions)


approches = [[-(bits(q) ^ s).bit_count() for s in signes] for q in questions]
sur_un_octet = [tete([math.sumprod(q, p) for p in entiers]) for q in questions]
sur_un_bit = [tete(a) for a in approches]
rescores = [sorted(tete(a, 4 * TETE), key=lambda i: -e[i])[:TETE] for a, e in zip(approches, exactes)]
print("format                          octets par vecteur   rappel à 5")
for nom, octets, listes in (("flottants de 32 bits", 4096, [tete(e) for e in exactes]), ("entiers de 8 bits", 1024, sur_un_octet),
                            ("un bit", 128, sur_un_bit), ("un bit, 20 recalculés", "128 + 4096", rescores)):
    print(f"{nom:<32}{octets!s:>18}{rappel(listes):>13.2f}")
