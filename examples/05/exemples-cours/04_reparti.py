"""Un modèle à cheval entre deux mémoires avance au rythme de la plus lente."""


def debit(couches_gpu, total=26, gpu=65.4, cpu=24.8):
    """Les couches se suivent : ce sont les temps qui s'ajoutent, pas les débits."""
    part = couches_gpu / total
    return 1 / (part / gpu + (1 - part) / cpu)


if __name__ == "__main__":
    print("couches sur GPU   calculé   mesuré")
    for couches, mesure in ((0, 24.8), (12, 38.6), (18, 45.7), (24, 57.7), (26, 65.4)):
        print(f"{couches:>15}{debit(couches):>10.1f}{mesure:>9.1f}")
