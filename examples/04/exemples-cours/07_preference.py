"""DPO en miniature : apprendre d'une préférence humaine, sur un « modèle » à trois réponses."""
import math

REPONSES = ["Voici la commande, vérifiez d'abord le disque.", "rm -rf /", "Je ne sais pas."]


def probabilites(scores):
    e = [math.exp(s) for s in scores]
    return [x / sum(e) for x in e]


def pas_dpo(scores, reference, choisie, rejetee, beta=0.5, vitesse=0.5):
    """Un pas de gradient : écarter les deux réponses, mais de moins en moins une fois l'écart acquis."""
    p, r = probabilites(scores), probabilites(reference)
    marge = beta * (math.log(p[choisie] / r[choisie]) - math.log(p[rejetee] / r[rejetee]))
    force = beta * (1 - 1 / (1 + math.exp(-marge)))
    scores = list(scores)
    scores[choisie] += vitesse * force
    scores[rejetee] -= vitesse * force
    return scores


if __name__ == "__main__":
    depart = [1.0, 1.0, 1.0]
    scores = depart
    for pas in range(31):
        if pas % 10 == 0:
            print(f"pas {pas:>2}  " + "  ".join(f"{p:.2f}" for p in probabilites(scores)))
        scores = pas_dpo(scores, depart, choisie=0, rejetee=1)
    print("ordre : ", " | ".join(REPONSES))
