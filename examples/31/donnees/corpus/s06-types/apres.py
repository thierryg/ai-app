from collections import Counter


def compter(mots: list[str]) -> dict[str, int]:
    """Nombre d'apparitions de chaque mot."""
    return dict(Counter(mots))
