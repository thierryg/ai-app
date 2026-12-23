"""Estimez la mémoire d'un modèle, en Mio, à partir de sa fiche. Complétez les deux fonctions."""


def poids(parametres, bits_par_poids):
    raise NotImplementedError


def cache(couches_a_cache, tetes_kv, dimension_tete, jetons, places=1, octets=2):
    """« jetons » est le contexte de chaque place."""
    raise NotImplementedError
