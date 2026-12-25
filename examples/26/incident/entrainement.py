"""Le programme d'entraînement, tel que l'équipe l'a livré. Lisez-le APRÈS avoir formé une hypothèse."""
import pathlib
import sys

CHAPITRE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CHAPITRE / d) for d in ("donnees", "solution/python3", "workflows/pipeline")]
from commun import exemples  # noqa: E402

NOMS = ("utilise", "pente_7", "ecrit_pct", "pic_15j")


def niveaux(lignes):
    return {(disque, jour): utilise for jour, disque, _, _, utilise, _ in lignes}


def pic(niveau, disque, jour):
    """Le plus haut niveau sur quinze jours : un disque qui a déjà frôlé la limite recommencera."""
    voisins = [niveau.get((disque, jour + k)) for k in range(-7, 8)]
    connus = [v for v in voisins if v is not None]
    return max(connus)


def tableau(lignes, corrige=False):
    """(jour, disque, variables, étiquette)"""
    niveau = niveaux(lignes)
    for jour, disque, _, *x, sature in exemples(lignes):
        haut = max(niveau[disque, jour - k] for k in range(8)) if corrige else pic(niveau, disque, jour)
        yield jour, disque, [x[0], x[2], x[4], haut], sature
