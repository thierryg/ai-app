"""Pourquoi un cache de clés et de valeurs ? Compter les calculs, sans modèle."""


def sans_cache(prompt, nouveaux):
    """Chaque nouveau jeton oblige à relire toute la suite."""
    return sum(prompt + i for i in range(nouveaux))


def avec_cache(prompt, nouveaux):
    """On lit le prompt une fois, puis un seul jeton à la fois."""
    return prompt + nouveaux - 1


def memoire(couches, tetes_kv, dimension_tete, jetons, octets=2):
    return 2 * couches * tetes_kv * dimension_tete * jetons * octets     # 2 : une clé et une valeur.


if __name__ == "__main__":
    print("prompt  nouveaux   jetons calculés sans cache   avec cache   rapport")
    for prompt, nouveaux in ((100, 10), (100, 100), (1000, 500)):
        s, a = sans_cache(prompt, nouveaux), avec_cache(prompt, nouveaux)
        print(f"{prompt:>6}{nouveaux:>10}{s:>29}{a:>13}{s / a:>10.0f}")
    print("\nSmolLM2-135M, 30 couches, têtes de 64 nombres, 8 192 jetons, 2 octets par nombre")
    for nom, tetes in (("9 têtes de clés", 9), ("3 têtes de clés, réglage réel", 3)):
        print(f"   {nom:<31}{memoire(30, tetes, 64, 8192) / 2**20:>6.0f} Mio")
