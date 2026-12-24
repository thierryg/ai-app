"""« Une personne valide chaque décision. » Vraiment ? Le journal le dit."""
import statistics

# (durée de lecture en secondes, la personne a-t-elle suivi la machine ?)
EQUIPE_A = [(3, True)] * 240 + [(4, True)] * 150 + [(6, True)] * 22
EQUIPE_B = [(35, True)] * 120 + [(70, True)] * 60 + [(140, False)] * 14 + [(210, False)] * 6


def juger(decisions, lecture_mini):
    duree = statistics.median(d for d, _ in decisions)
    suivies = sum(ok for _, ok in decisions) / len(decisions)
    return duree, suivies, "tampon" if duree < lecture_mini or suivies == 1 else "contrôle plausible"


if __name__ == "__main__":
    for nom, decisions in (("équipe A", EQUIPE_A), ("équipe B", EQUIPE_B)):
        duree, suivies, avis = juger(decisions, lecture_mini=20)
        print(f"{nom} : {len(decisions)} décisions, {duree:.0f} s en médiane, machine suivie {suivies:.0%} → {avis}")
