"""DPO et GRPO, avec les nombres d'un tableau de classe.

    python3 05_preferer.py
"""
import math
import statistics


def dpo(choisi, rejete, choisi_ref, rejete_ref, beta=0.1):
    """Les quatre nombres sont des log-probabilités. On compare le modèle à celui d'avant, sur chaque réponse."""
    marge = beta * ((choisi - choisi_ref) - (rejete - rejete_ref))
    return marge, -math.log(1 / (1 + math.exp(-marge)))


def avantages(notes):
    """GRPO : pour une même question, chaque réponse est comparée à la moyenne de son groupe."""
    ecart = statistics.pstdev(notes)
    return [0.0 if ecart == 0 else (n - statistics.mean(notes)) / ecart for n in notes]


if __name__ == "__main__":
    print("DPO : réponse choisie, réponse rejetée")
    for nom, c, r in (("au départ, rien n'a changé", -12, -8), ("la choisie monte", -7, -8), ("la rejetée descend", -12, -13), ("les DEUX descendent", -20, -30)):
        marge, perte = dpo(c, r, -12, -8)
        print(f"  {nom:28} marge {marge:+.2f}   perte {perte:.3f}")
    print("\nGRPO : quatre réponses à la même question, notées par un programme")
    for notes in ([1, 0, 0, 1], [1, 1, 1, 0], [0, 0, 0, 0]):
        print(f"  notes {notes}   avantages {[round(a, 2) for a in avantages(notes)]}")
