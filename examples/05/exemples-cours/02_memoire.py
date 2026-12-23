"""Estimer la mémoire : les poids, le cache, et ce que l'on oublie."""

MIO = 2 ** 20


def poids(parametres, bits):
    return parametres * bits / 8 / MIO


def cache(couches, tetes_kv, dimension, jetons, octets=2):
    return 2 * couches * tetes_kv * dimension * octets * jetons / MIO


if __name__ == "__main__":
    # Qwen3.5-2B en Q4_K_M : 5,403 bits par poids. Seules 6 couches sur 24 ont un cache qui grandit.
    p = poids(1.943e9, 5.403)
    fixe = 149                 # Mio, mesuré une fois avec 4 096 jetons : tampons de calcul et bibliothèque.
    print("contexte   poids   cache   estimé   mesuré   écart")
    for jetons, mesure in ((4096, 1448), (32768, 1812), (131072, 3060)):
        c = cache(6, 2, 256, jetons)
        total = p + c + fixe
        print(f"{jetons:>8}{p:>8.0f}{c:>8.0f}{total:>9.0f}{mesure:>9}{(total - mesure) / mesure:>8.0%}")
    total = p + cache(6, 2, 256, 262144) + fixe
    print(f"  262144{p:>8.0f}{cache(6, 2, 256, 262144):>8.0f}{total:>9.0f}   refusé : la carte offre 4 096 Mio")
    print(f"\nsi les 24 couches avaient un cache complet, à 131 072 jetons : {cache(24, 2, 256, 131072):.0f} Mio de cache")
