"""Pour écrire un jeton, il faut relire tous les poids : la mémoire impose le débit."""

MESURES = {"Q2_K": (951.03, 82.21), "Q4_K_M": (1251.24, 65.65), "Q8_0": (1970.02, 43.77)}   # Mio, jetons par seconde.

if __name__ == "__main__":
    print("format    taille   débit   taille × débit")
    for nom, (taille, debit) in MESURES.items():
        print(f"{nom:<8}{taille:>6.0f} Mio{debit:>7.1f}{taille * debit / 1024:>12.0f} Gio/s")
    moyenne = sum(t * d for t, d in MESURES.values()) / 3
    print(f"\nprévision pour un modèle de 3 000 Mio sur cette carte : {moyenne / 3000:.0f} jetons par seconde")
