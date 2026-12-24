"""Mini-lab 3 : rejouer un message sans créer de doublon, même si les messages arrivent dans le désordre."""
import random
import sqlite3

SCHEMA = """CREATE TABLE document (
    source  TEXT PRIMARY KEY,
    version INTEGER NOT NULL,
    texte   TEXT                    -- NULL : document supprimé. La ligne reste, comme une pierre tombale.
)"""


def ouvrir():
    base = sqlite3.connect(":memory:")
    base.execute(SCHEMA)
    return base


def appliquer(base, message):
    """message : {"source", "version", "texte"}, avec texte = None pour une suppression. Vrai si la base a changé."""
    with base:                                  # Une transaction : tout, ou rien.
        curseur = base.execute(
            """INSERT INTO document (source, version, texte) VALUES (:source, :version, :texte)
               ON CONFLICT (source) DO UPDATE SET version = excluded.version, texte = excluded.texte
               WHERE excluded.version > document.version""", message)
    return curseur.rowcount == 1


def contenu(base):
    return dict(base.execute("SELECT source, texte FROM document WHERE texte IS NOT NULL ORDER BY source"))


if __name__ == "__main__":
    MESSAGES = [{"source": "a.md", "version": 1, "texte": "A, première version"},
                {"source": "b.md", "version": 1, "texte": "B"},
                {"source": "a.md", "version": 2, "texte": "A, corrigé"},
                {"source": "b.md", "version": 2, "texte": None}]
    resultats, hasard = set(), random.Random(3)
    for essai in range(1000):
        base, flux = ouvrir(), MESSAGES + hasard.choices(MESSAGES, k=4)
        hasard.shuffle(flux)                    # Des doublons, dans n'importe quel ordre.
        for message in flux:
            appliquer(base, message)
        resultats.add(str(contenu(base)))
    print(f"1 000 ordres différents, {len(resultats)} résultat : {resultats}")
