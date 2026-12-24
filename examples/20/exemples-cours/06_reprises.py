"""Que fait vraiment la politique par défaut de Temporal ? Une seconde, puis le double, cent secondes au plus, sans fin."""
import itertools


def attentes(initial=1.0, facteur=2.0, plafond=100.0):
    while True:
        yield min(initial, plafond)
        initial = min(initial * facteur, plafond)


def essais_en(duree, **politique):
    """Nombre d'essais lancés pendant « duree » secondes, si chaque essai échoue aussitôt."""
    instant, essais = 0.0, 1
    for attente in attentes(**politique):
        instant += attente
        if instant > duree:
            return essais
        essais += 1


if __name__ == "__main__":
    print("attentes :", [int(a) for a in itertools.islice(attentes(), 9)])
    for nom, duree in (("une minute", 60), ("une heure", 3600), ("un week-end", 48 * 3600)):
        print(f"service en panne {nom:12}: {essais_en(duree):5} essais par exécution")
    n = essais_en(48 * 3600)
    print(f"un appel au modèle à 0,02 €, refusé pour une clé expirée, un week-end : aucun coût, mais {n} essais inutiles")
    print(f"le même appel, réussi mais jugé « illisible » par notre code : {n * 0.02:.0f} € par exécution")
