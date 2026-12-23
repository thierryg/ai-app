"""Estimation de la mémoire d'un modèle, en Mio."""
MIO = 2 ** 20


def poids(parametres, bits_par_poids):
    return parametres * bits_par_poids / 8 / MIO


def cache(couches_a_cache, tetes_kv, dimension_tete, jetons, places=1, octets=2):
    """« jetons » est le contexte de chaque place. Le 2 compte une clé et une valeur."""
    return 2 * couches_a_cache * tetes_kv * dimension_tete * octets * jetons * places / MIO
