"""Mini-lab 1 : mesurer une étape, avec son parent et son erreur."""
import contextlib
import secrets
import time

FINIS = []                # Les spans terminés, dans l'ordre où ils finissent.
_ouverts = []             # Les spans en cours : le dernier est le parent du prochain.


@contextlib.contextmanager
def span(nom, **attributs):
    """À compléter. Un span : trace, id, parent, nom, debut, fin, attributs, erreur (None, ou le nom de l'exception)."""
    yield {}
