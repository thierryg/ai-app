"""Mini-lab 2, corrigé."""


def appris(couches, rang):
    return sum(rang * (entree + sortie) for entree, sortie in couches)


def go(poids, octets_base, entraines, optimiseur=8, gradient=4):
    base = 0 if entraines == poids else poids * octets_base
    return (base + entraines * (4 + gradient + optimiseur)) / 1e9


def choisir(poids, couches, rang, carte_go, reserve=0.3):
    n, place = appris(couches, rang), carte_go * (1 - reserve)
    for nom, octets, entraines in (("complet", 4, poids), ("lora", 2, n), ("qlora", 0.56, n)):
        if go(poids, octets, entraines) <= place:
            return nom
    return None
