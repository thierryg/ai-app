"""Mini-lab 1, corrigé."""
import contextlib
import secrets
import time

FINIS = []                # Les spans terminés, dans l'ordre où ils finissent.
_ouverts = []             # Les spans en cours : le dernier est le parent du prochain.


@contextlib.contextmanager
def span(nom, **attributs):
    parent = _ouverts[-1] if _ouverts else None
    s = {"trace": parent["trace"] if parent else secrets.token_hex(16), "id": secrets.token_hex(8), "parent": parent["id"] if parent else None,
         "nom": nom, "debut": time.perf_counter_ns(), "attributs": attributs, "erreur": None}
    _ouverts.append(s)
    try:
        yield s
    except BaseException as e:
        s["erreur"] = type(e).__name__                    # Une catégorie, pas le message : il peut contenir une donnée personnelle.
        raise                                             # Observer ne change jamais ce que fait le programme.
    finally:
        s["fin"] = time.perf_counter_ns()
        _ouverts.pop()
        FINIS.append(s)
