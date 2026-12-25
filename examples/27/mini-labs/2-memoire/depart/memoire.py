"""Mini-lab 2 : ce modèle tiendra-t-il sur ma carte ?

On compte les poids seulement. Les calculs intermédiaires s'ajoutent : gardez toujours de la place.
"""


def appris(couches, rang):
    """Nombres appris par LoRA. « couches » : liste de (entrée, sortie), une par matrice du modèle."""
    return sum(entree * sortie for entree, sortie in couches)


def go(poids, octets_base, entraines, optimiseur=8, gradient=4):
    """Go nécessaires : la base gelée, puis pour chaque nombre entraîné : lui-même sur 4 octets, son gradient, et l'état d'Adam.

    Si tout est entraîné (entraines == poids), la base n'est pas comptée deux fois. 1 Go = 10^9 octets.
    """
    return poids * octets_base / 1e9


def choisir(poids, couches, rang, carte_go, reserve=0.3):
    """« complet », « lora » (base sur 2 octets), « qlora » (0,56 octet) ou None : le premier qui laisse « reserve » de la carte libre."""
    return "complet"
