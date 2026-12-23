"""Mesure plusieurs remèdes sur trois tirages : un seul essai ne prouve rien."""
from generer import boucle, charger, generer

REGLAGES = {"glouton (l'incident)": (0, 1, 1), "température 0,3": (0.3, 1, 1), "température 0,8": (0.8, 1, 1),
            "température 0,8 et top-p 0,9": (0.8, 0.9, 1), "glouton, pénalité 1,1": (0, 1, 1.1),
            "glouton, pénalité 1,3": (0, 1, 1.3)}

if __name__ == "__main__":
    tokeniseur, modele = charger()
    print(f"{'réglage':<31}part de répétition, trois graines")
    for nom, (temperature, top_p, penalite) in REGLAGES.items():
        graines = range(3) if temperature else [0]          # Sans tirage, la graine ne change rien.
        parts = [boucle(generer(tokeniseur, modele, temperature, top_p, penalite, g)) for g in graines]
        print(f"{nom:<31}" + "  ".join(f"{p:>4.0%}" for p in parts))
