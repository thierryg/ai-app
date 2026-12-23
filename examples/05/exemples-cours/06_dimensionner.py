"""Loi de Little : demandes présentes = arrivées par seconde × durée d'une demande."""
import math


def places(demandes_par_heure, duree_s, marge=0.7):
    presentes = demandes_par_heure / 3600 * duree_s
    return presentes, math.ceil(presentes / marge)          # On ne vise jamais 100 % d'occupation.


if __name__ == "__main__":
    # 300 techniciens, 6 questions chacun dans l'heure de pointe, réponse de 200 jetons.
    ttft, jetons, debit = 0.3, 200, 40.7
    duree = ttft + jetons / debit
    presentes, n = places(300 * 6, duree)
    print(f"durée d'une demande : {duree:.1f} s, demandes présentes : {presentes:.1f}, places à prévoir : {n}")
    print(f"débit total nécessaire : {300 * 6 / 3600 * jetons:.0f} jetons par seconde, mesuré avec 8 places : 285")
